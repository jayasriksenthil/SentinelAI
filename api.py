import sqlite3
from contextlib import closing
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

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


setup()
app = FastAPI(title="SentinelAI")

SELECT = """SELECT a.*, COALESCE(i.status, 'New') AS status, i.note
            FROM alerts a LEFT JOIN investigations i ON a.block_id = i.block_id"""


class Update(BaseModel):
    status: Literal["New", "Under Investigation", "Resolved", "False Positive"]
    note: str = Field(default="", max_length=1000)


@app.get("/alerts")
def list_alerts(limit: int = 50):
    limit = max(1, min(limit, 200))
    return query(SELECT + " ORDER BY a.risk DESC LIMIT ?", (limit,))


@app.get("/alerts/{block_id}")
def get_alert(block_id: str):
    rows = query(SELECT + " WHERE a.block_id = ?", (block_id,))
    if not rows:
        raise HTTPException(404, "Alert not found")
    return rows[0]


@app.put("/alerts/{block_id}")
def update_alert(block_id: str, update: Update):
    get_alert(block_id)
    query("""INSERT OR REPLACE INTO investigations
             VALUES (?, ?, ?, datetime('now'))""", (block_id, update.status, update.note))
    query("INSERT INTO audit_logs VALUES (datetime('now'), ?, ?)",
          (f"status set to {update.status}", block_id))
    return get_alert(block_id)