"""TaskPulse - a small task-tracking web app instrumented for Prometheus."""
import os
import time
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template, request, g, Response
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Gauge, Histogram,
                               generate_latest)

app = Flask(__name__)
VERSION = os.getenv("APP_VERSION", "1.0.0")
HOSTNAME = os.getenv("HOSTNAME", "local")  # pod name when running in Kubernetes

# ---------- Prometheus metrics ----------
REQUESTS = Counter("taskpulse_http_requests_total", "Total HTTP requests",
                   ["method", "endpoint", "status"])
LATENCY = Histogram("taskpulse_request_duration_seconds",
                    "Request latency in seconds", ["endpoint"])
TASKS_BY_STATUS = Gauge("taskpulse_tasks", "Number of tasks by status", ["status"])

# ---------- In-memory data store (kept simple for the lab) ----------
tasks = [
    {"id": 1, "title": "Set up GitHub repository", "priority": "High", "status": "done"},
    {"id": 2, "title": "Containerize the application", "priority": "High", "status": "done"},
    {"id": 3, "title": "Deploy to Kubernetes", "priority": "Medium", "status": "open"},
    {"id": 4, "title": "Configure Grafana dashboard", "priority": "Low", "status": "open"},
]
next_id = 5


def refresh_gauges():
    for status in ("open", "done"):
        TASKS_BY_STATUS.labels(status=status).set(
            sum(1 for t in tasks if t["status"] == status))


refresh_gauges()


@app.before_request
def start_timer():
    g.start = time.time()


@app.after_request
def record_metrics(resp):
    if request.path != "/metrics":
        endpoint = request.url_rule.rule if request.url_rule else "unknown"
        REQUESTS.labels(request.method, endpoint, resp.status_code).inc()
        LATENCY.labels(endpoint).observe(time.time() - g.start)
    return resp


# ---------- Routes ----------
@app.route("/")
def index():
    return render_template("index.html", version=VERSION, pod=HOSTNAME)


@app.route("/health")
def health():
    return jsonify(status="healthy", version=VERSION, pod=HOSTNAME,
                   time=datetime.now(timezone.utc).isoformat())


@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    return jsonify(tasks)


@app.route("/api/tasks", methods=["POST"])
def add_task():
    global next_id
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    task = {"id": next_id, "title": title,
            "priority": data.get("priority", "Medium"), "status": "open"}
    next_id += 1
    tasks.append(task)
    refresh_gauges()
    return jsonify(task), 201


@app.route("/api/tasks/<int:task_id>/toggle", methods=["PUT"])
def toggle_task(task_id):
    for t in tasks:
        if t["id"] == task_id:
            t["status"] = "open" if t["status"] == "done" else "done"
            refresh_gauges()
            return jsonify(t)
    return jsonify(error="not found"), 404


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    global tasks
    before = len(tasks)
    tasks = [t for t in tasks if t["id"] != task_id]
    refresh_gauges()
    return ("", 204) if len(tasks) < before else (jsonify(error="not found"), 404)


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
