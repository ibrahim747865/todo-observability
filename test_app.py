from app import app


def test_health():
    r = app.test_client().get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_create_and_list_todo():
    c = app.test_client()
    r = c.post("/todos", json={"title": "study docker"})
    assert r.status_code == 201
    titles = [t["title"] for t in c.get("/todos").get_json()]
    assert "study docker" in titles


def test_empty_title_rejected():
    r = app.test_client().post("/todos", json={"title": ""})
    assert r.status_code == 400


def test_metrics_endpoint():
    r = app.test_client().get("/metrics")
    assert r.status_code == 200
    assert b"http_requests_total" in r.data or r.data != b""
