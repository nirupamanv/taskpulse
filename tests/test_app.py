import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from app import app  # noqa: E402


def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_health():
    r = client().get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "healthy"


def test_home_page():
    r = client().get("/")
    assert r.status_code == 200
    assert b"TaskPulse" in r.data


def test_add_and_list_task():
    c = client()
    r = c.post("/api/tasks", json={"title": "Write report", "priority": "High"})
    assert r.status_code == 201
    titles = [t["title"] for t in c.get("/api/tasks").get_json()]
    assert "Write report" in titles


def test_add_task_validation():
    assert client().post("/api/tasks", json={"title": " "}).status_code == 400


def test_metrics_endpoint():
    c = client()
    c.get("/health")
    r = c.get("/metrics")
    assert r.status_code == 200
    assert b"taskpulse_http_requests_total" in r.data
