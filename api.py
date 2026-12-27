"""SentinelAI API: serve alerts and record investigations."""
import sqlite3
from contextlib import closing
from typing import Literal

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

from analyze import analyze
from users import TABLE as USERS_TABLE, check_password

DB = "data/sentinelai.db"


def query(sql, params=()):
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def setup():
    with closing(sqlite3.connect(DB)) as conn, conn:
        pd.read_csv("data/alerts.csv").to_sql("alerts", conn, if_exists="replace", index=False)
    query("""CREATE TABLE IF NOT EXISTS investigations (
             block_id TEXT PRIMARY KEY, status TEXT, note TEXT, updated TEXT)""")
    query("""CREATE TABLE IF NOT EXISTS audit_logs (
             time TEXT, action TEXT, block_id TEXT)""")
    if "username" not in [c["name"] for c in query("PRAGMA table_info(audit_logs)")]:
        query("ALTER TABLE audit_logs ADD COLUMN username TEXT")
    query(USERS_TABLE)
    query("""CREATE TABLE IF NOT EXISTS uploaded_alerts (
             block_id TEXT PRIMARY KEY, anomaly_score REAL, model_score REAL,
             rule_score REAL, risk REAL, reasons TEXT)""")
    query("""CREATE TABLE IF NOT EXISTS login_events (
             time TEXT, username TEXT, success INTEGER)""")


setup()
app = FastAPI(title="SentinelAI")

SELECT = """SELECT a.*, COALESCE(i.status, 'New') AS status, i.note
            FROM (SELECT block_id, anomaly_score, model_score, rule_score, risk, reasons
                  FROM alerts UNION ALL
                  SELECT * FROM uploaded_alerts
                  WHERE block_id NOT IN (SELECT block_id FROM alerts)) a
            LEFT JOIN investigations i ON a.block_id = i.block_id"""


security = HTTPBasic()


def current_user(credentials: HTTPBasicCredentials = Depends(security)):
    name = credentials.username[:50]
    failures = query("""SELECT COUNT(*) AS n FROM login_events WHERE username = ?
                        AND success = 0 AND time > datetime('now', '-5 minutes')""", (name,))
    if failures[0]["n"] >= 5:
        raise HTTPException(429, "Too many failed attempts. Wait 5 minutes.")
    rows = query("SELECT * FROM users WHERE username = ?", (name,))
    if not rows or not check_password(credentials.password, rows[0]["salt"],
                                      rows[0]["password_hash"]):
        query("INSERT INTO login_events VALUES (datetime('now'), ?, 0)", (name,))
        raise HTTPException(401, "Wrong username or password")
    return {"username": name, "role": rows[0]["role"]}


def require(*roles):
    def check(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "Your role does not allow this")
        return user
    return check


@app.post("/login")
def login(user=Depends(current_user)):
    query("INSERT INTO login_events VALUES (datetime('now'), ?, 1)", (user["username"],))
    return user


@app.get("/activity")
def activity(user=Depends(require("admin"))):
    return {
        "changes": query("SELECT * FROM audit_logs ORDER BY time DESC LIMIT 100"),
        "logins": query("SELECT * FROM login_events ORDER BY time DESC LIMIT 100"),
    }


class Update(BaseModel):
    status: Literal["New", "Under Investigation", "Resolved", "False Positive"]
    note: str = Field(default="", max_length=1000)


@app.get("/alerts")
def list_alerts(limit: int = 50, user=Depends(current_user)):
    limit = max(1, min(limit, 500))
    return query(SELECT + " ORDER BY a.risk DESC LIMIT ?", (limit,))


@app.get("/alerts/{block_id}")
def get_alert(block_id: str, user=Depends(current_user)):
    rows = query(SELECT + " WHERE a.block_id = ?", (block_id,))
    if not rows:
        raise HTTPException(404, "Alert not found")
    return rows[0]


@app.put("/alerts/{block_id}")
def update_alert(block_id: str, update: Update,
                 user=Depends(require("admin", "analyst"))):
    get_alert(block_id)  # stops with 404 if the block is unknown
    query("""INSERT OR REPLACE INTO investigations
             VALUES (?, ?, ?, datetime('now'))""", (block_id, update.status, update.note))
    query("""INSERT INTO audit_logs (time, action, block_id, username)
             VALUES (datetime('now'), ?, ?, ?)""",
          (f"status set to {update.status}", block_id, user["username"]))
    return get_alert(block_id)


MAX_UPLOAD = 5 * 1024 * 1024  # 5 MB


@app.post("/upload")
async def upload(request: Request, user=Depends(require("admin", "analyst"))):
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_UPLOAD:
            raise HTTPException(413, "File is larger than 5 MB")
    results = analyze(body.decode("utf-8", errors="replace"))
    if not results:
        raise HTTPException(400, "No HDFS log lines with block IDs found")
    for r in results:
        if r["risk"] >= 50:
            query("INSERT OR REPLACE INTO uploaded_alerts VALUES (?, ?, ?, ?, ?, ?)",
                  (r["block_id"], r["anomaly_score"], r["model_score"],
                   r["rule_score"], r["risk"], r["reasons"]))
    query("""INSERT INTO audit_logs (time, action, block_id, username)
             VALUES (datetime('now'), 'log uploaded', '', ?)""", (user["username"],))
    return results
