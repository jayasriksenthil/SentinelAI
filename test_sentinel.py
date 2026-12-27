"""Run with: pytest"""
import importlib

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import users
from build_common import event_type
from monitor import demo_events, find_suspicious
from summary import summarize


def test_password_is_hashed_and_checked():
    stored = users.hash_password("password123", b"salt")
    assert users.check_password("password123", b"salt", stored)
    assert not users.check_password("wrong", b"salt", stored)


def test_event_type_removes_changing_parts():
    a = event_type("c", "Received block blk_1 of size 5 from /10.0.0.1")
    b = event_type("c", "Received block blk_-2 of size 9 from /10.0.0.2")
    assert a == b


def test_monitor_flags_the_demo_attack():
    found = find_suspicious(demo_events())
    assert set(found["username"]) == {"demo_ravi"}


def test_summary_does_not_claim_an_attack():
    text = summarize({"block_id": "blk_1", "risk": 90, "reasons": "x = 1"})
    assert "High priority" in text and "not proof" in text


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # a temporary folder, so real data is untouched
    (tmp_path / "data").mkdir()
    pd.DataFrame([{"block_id": "blk_1", "anomaly_score": 0.5, "model_score": 0.9,
                   "rule_score": 0.5, "risk": 70.0, "reasons": "x"}]
                 ).to_csv("data/alerts.csv", index=False)
    import api
    importlib.reload(api)
    users.add_user("viewer1", "password123", "viewer")
    return TestClient(api.app)


def test_login_is_required(client):
    assert client.get("/alerts").status_code == 401


def test_viewer_can_read_but_not_edit(client):
    auth = ("viewer1", "password123")
    assert client.get("/alerts", auth=auth).status_code == 200
    change = {"status": "Resolved", "note": ""}
    assert client.put("/alerts/blk_1", json=change, auth=auth).status_code == 403
