import json
import logging
import os
import time

from flask import Flask, jsonify, request, g
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

STUDENT_ID = os.getenv("STUDENT_ID", "YOUR_ID")  # shown in every log line


class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "student_id": STUDENT_ID,
        }
        data.update(getattr(record, "extra_fields", {}))
        return json.dumps(data)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("todo")
logger.setLevel(logging.INFO)
logger.addHandler(handler)

app = Flask(__name__)

REQUESTS = Counter("http_requests_total", "Total HTTP requests",
                   ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency",
                    ["endpoint"])

todos = {}
next_id = 1


@app.before_request
def start_timer():
    g.start = time.time()


@app.after_request
def record_metrics(resp):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    if endpoint != "/metrics":
        REQUESTS.labels(request.method, endpoint, resp.status_code).inc()
        LATENCY.labels(endpoint).observe(time.time() - g.start)
    return resp


@app.get("/health")
def health():
    return jsonify(status="ok", student_id=STUDENT_ID)


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/todos")
def list_todos():
    logger.info("listing todos", extra={"extra_fields": {"count": len(todos)}})
    return jsonify(list(todos.values()))


@app.post("/todos")
def add_todo():
    global next_id
    body = request.get_json(silent=True) or {}
    title = body.get("title", "").strip()
    if not title:
        logger.warning("rejected todo: empty title")
        return jsonify(error="title is required"), 400
    todo = {"id": next_id, "title": title}
    todos[next_id] = todo
    next_id += 1
    logger.info("todo created", extra={"extra_fields": {"id": todo["id"]}})
    return jsonify(todo), 201


@app.delete("/todos/<int:todo_id>")
def delete_todo(todo_id):
    if todo_id not in todos:
        logger.warning("todo not found", extra={"extra_fields": {"id": todo_id}})
        return jsonify(error="not found"), 404
    del todos[todo_id]
    logger.info("todo deleted", extra={"extra_fields": {"id": todo_id}})
    return "", 204


@app.get("/boom")
def boom():
    """Demo endpoint: generates an ERROR log + HTTP 500 for the dashboards."""
    logger.error("simulated failure on /boom")
    return jsonify(error="internal error"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
