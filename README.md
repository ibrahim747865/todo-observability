# Todo App: Deploy and Observe

ESOF401 Final Assignment - Software Deployment & Maintenance
Name: Ibrahim Khaled | Student ID: 20222022702

A small Flask to-do API, packaged with Docker, built and tested by GitHub Actions,
and monitored with Prometheus and Grafana.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Application status |
| GET | /metrics | Prometheus metrics |
| GET | /todos | List todos |
| POST | /todos | Create a todo (`{"title": "..."}`) |
| DELETE | /todos/<id> | Delete a todo |
| GET | /boom | Demo endpoint that returns HTTP 500 and logs an ERROR |

Logs are written as JSON and include the student ID.

## Run everything

Requirements: Docker with Docker Compose.

    git clone https://github.com/ibrahim747865/todo-observability.git
    cd todo-observability
    echo "STUDENT_ID=20222022702" > .env
    docker compose up -d --build

| Service | URL |
|---------|-----|
| App | http://localhost:5000/health |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (admin / admin) |

The Grafana dashboard "Todo App - Student 20222022702" is loaded automatically.

## Generate traffic

    for i in $(seq 1 120); do
      curl -s localhost:5000/health > /dev/null
      curl -s localhost:5000/todos > /dev/null
      [ $((i % 10)) -eq 0 ] && curl -s localhost:5000/boom > /dev/null
      [ $((i % 7)) -eq 0 ] && curl -s -X DELETE localhost:5000/todos/99 > /dev/null
      sleep 1
    done

## Run the tests locally

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    pytest

## CI pipeline

`.github/workflows/ci.yml` runs on every push: build, test, package (Docker image).

## Project files

- `app.py`, `test_app.py`, `requirements.txt`: application and tests
- `Dockerfile`, `docker-compose.yml`: packaging and local stack
- `prometheus.yml`: scrape configuration
- `grafana/`: data source and dashboard provisioning

## Logging with Grafana Loki (bonus)

Container logs are collected by Grafana Alloy (it reads the Docker socket) and stored in Loki.
Open Grafana, then Explore, then choose the data source Loki.

Search for a word:

    {container="todo-app"} |= "boom"

Filter by log level:

    {container="todo-app"} | json | level="ERROR"

Loki readiness check: http://localhost:3100/ready

Extra files: `loki-config.yaml`, `alloy-config.alloy`.
