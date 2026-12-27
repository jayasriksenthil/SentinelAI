import pandas as pd
import requests
import streamlit as st
import os
API = os.getenv("API_URL", "http://127.0.0.1:8000")
STATUSES = ["New", "Under Investigation", "Resolved", "False Positive"]

st.title("SentinelAI")

try:
    response = requests.get(f"{API}/alerts", params={"limit": 200}, timeout=10)
    response.raise_for_status()
except requests.RequestException:
    st.error("Cannot reach the API. Start it with: uvicorn api:app --reload")
    st.stop()

alerts = pd.DataFrame(response.json())

# Overview
left, middle, right = st.columns(3)
left.metric("Alerts", len(alerts))
middle.metric("High risk (80+)", int((alerts["risk"] >= 80).sum()))
right.metric("Still new", int((alerts["status"] == "New").sum()))

st.subheader("Alerts, highest risk first")
show = st.selectbox("Show", ["All"] + STATUSES)
table = alerts if show == "All" else alerts[alerts["status"] == show]
st.dataframe(table[["block_id", "risk", "status", "note"]].fillna(""),
             hide_index=True, width="stretch")
# Investigation
st.subheader("Investigate an alert")
block = st.selectbox("Block ID", alerts["block_id"])
alert = alerts[alerts["block_id"] == block].iloc[0]

st.write(f"**Risk:** {alert['risk']}")
st.write("**What pushed the model towards anomaly:**")
for reason in str(alert["reasons"]).split(" | "):
    st.text(reason)

status = st.selectbox("Status", STATUSES, index=STATUSES.index(alert["status"]),
                      key=f"status_{block}")
note = st.text_area("Note", value=alert["note"] or "", max_chars=1000,
                    key=f"note_{block}")

if st.button("Save"):
    saved = requests.put(f"{API}/alerts/{block}",
                         json={"status": status, "note": note}, timeout=10)
    if saved.ok:
        st.toast("Saved")
    else:
        st.error("Could not save.")
