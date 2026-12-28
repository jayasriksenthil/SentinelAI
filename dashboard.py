"""SentinelAI dashboard: login, alerts, investigations and activity."""
import os

import pandas as pd
import requests
import streamlit as st

from monitor import demo_events, find_suspicious
from summary import summarize

API = os.getenv("API_URL", "http://127.0.0.1:8000")
STATUSES = ["New", "Under Investigation", "Resolved", "False Positive"]

st.set_page_config(page_title="SentinelAI", layout="wide")


def call(method, path, auth=None, **kwargs):
    try:
        response = requests.request(method, API + path, timeout=kwargs.pop("timeout", 15),
                                    auth=auth or st.session_state.get("auth"), **kwargs)
    except requests.RequestException:
        st.error("Cannot reach the API.")
        st.stop()
    if not response.ok:
        st.error(response.json().get("detail", "Request failed"))
        st.stop()
    return response.json()


st.title("SentinelAI")

if "user" not in st.session_state:
    with st.form("login"):
        name = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            st.session_state.user = call("POST", "/login", auth=(name, password))
            st.session_state.auth = (name, password)
            st.rerun()
    st.stop()

user = st.session_state.user
st.sidebar.write(f"Signed in as **{user['username']}** ({user['role']})")
if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.rerun()

alerts = pd.DataFrame(call("GET", "/alerts", params={"limit": 500}))
if user["role"] in ("admin", "analyst"):
    with st.sidebar:
        st.subheader("Upload a log")
        file = st.file_uploader("HDFS log, up to 5 MB", type=["log", "txt"])
        if file and st.button("Analyze"):
            st.session_state.results = call("POST", "/upload", data=file.getvalue())
            st.rerun()

if "results" in st.session_state:
    found = pd.DataFrame(st.session_state.results)
    st.success(f"Upload analysed: {len(found)} blocks shown, "
               f"{int((found['risk'] >= 50).sum())} added as alerts")
    st.dataframe(found[["block_id", "risk"]], hide_index=True)

names = ["Overview", "Investigate", "Model performance"]
if user["role"] == "admin":
    names += ["Activity", "Login monitoring"]
tabs = st.tabs(names)

with tabs[0]:
    a, b, c, d = st.columns(4)
    for column, label, status in zip((a, b, c, d), STATUSES, STATUSES):
        column.metric(label, int((alerts["status"] == status).sum()))
    show = st.selectbox("Show", ["All"] + STATUSES)
    table = alerts if show == "All" else alerts[alerts["status"] == show]
    st.dataframe(table[["block_id", "risk", "status", "note"]].fillna(""),
                 hide_index=True, width="stretch")

with tabs[1]:
    block = st.selectbox("Block ID", alerts["block_id"])
    alert = alerts[alerts["block_id"] == block].iloc[0]
    a, b, c = st.columns(3)
    a.metric("Risk (0-100)", alert["risk"])
    b.metric("Random Forest score", alert["model_score"])
    c.metric("Isolation Forest score", alert["anomaly_score"])
    st.write("**What pushed the model towards anomaly:**")
    for reason in str(alert["reasons"]).split(" | "):
        st.text(reason)
    with st.expander("Incident summary (template)"):
        st.text(summarize(alert))
    can_edit = user["role"] in ("admin", "analyst")
    status = st.selectbox("Status", STATUSES, index=STATUSES.index(alert["status"]),
                          key=f"status_{block}", disabled=not can_edit)
    note = st.text_area("Note", value="" if pd.isna(alert["note"]) else alert["note"], max_chars=1000,
                        key=f"note_{block}", disabled=not can_edit)
    if st.button("Save", disabled=not can_edit):
        call("PUT", f"/alerts/{block}", json={"status": status, "note": note})
        st.toast("Saved")
        st.rerun()

with tabs[2]:
    st.table(pd.DataFrame(
        [["Isolation Forest", 0.632, 0.617, 0.625, 0.68],
         ["Random Forest", 0.998, 0.999, 0.999, 1.0]],
        columns=["Model", "Precision", "Recall", "F1", "PR-AUC"]))
    st.caption("Measured on 20% of HDFS blocks held out from training. Many blocks have "
               "identical counts, so Random Forest scores are optimistic.")

if user["role"] == "admin":
    with tabs[3]:
        activity = call("GET", "/activity")
        st.subheader("Investigation changes (UTC)")
        st.dataframe(pd.DataFrame(activity["changes"]), hide_index=True, width="stretch")
        st.subheader("Login attempts (UTC)")
        st.dataframe(pd.DataFrame(activity["logins"]), hide_index=True, width="stretch")
    with tabs[4]:
        source = st.radio("Data", ["App logins", "Demo data (generated)"], horizontal=True)
        if source == "App logins":
            events = pd.DataFrame(activity["logins"])
        else:
            events = demo_events()
            st.warning("Generated demonstration data, not real logins.")
        found = find_suspicious(events)
        a, b = st.columns(2)
        a.metric("Login attempts checked", len(events))
        b.metric("Findings", len(found))
        st.dataframe(found, hide_index=True, width="stretch")
        st.caption("Rule-based flags to review. A flag does not prove an attack.")
