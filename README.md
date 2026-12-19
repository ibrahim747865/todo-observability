# Todo App: Deploy and Observe

ESOF401 Software Deployment & Maintenance, final assignment

**Name:** Ibrahim Khaled | **Student ID:** 20222022702 | **Department:** Software Engineering

A small to-do list API (Python, Flask). It is packaged with Docker, built and tested by GitHub Actions, monitored with Prometheus and Grafana, and its logs are searched with Grafana Loki.

## Tools and where the configuration lives

| Phase | Tool | Configuration files |
|-------|------|---------------------|
| Packaging | Docker + Docker Compose | `Dockerfile`, `docker-compose.yml` |
| Deployment (CI/CD) | GitHub Actions | `.github/workflows/ci.yml` |
| Monitoring | Prometheus + Grafana | `prometheus.yml`, `grafana/` |
| Logging (bonus 4th tool) | Grafana Loki, logs collected by Grafana Alloy | `loki-config.yaml`, `alloy-config.alloy` |

## Architecture

![Architecture diagram](docs/architecture.png)

1. **Code:** a `git push` starts the GitHub Actions pipeline: build, test, package.
2. **Metrics:** Prometheus pulls `GET /metrics` from the app every 5 seconds.
3. **Logs:** the app writes one JSON object per line to stdout. Alloy reads the container logs through the Docker socket and pushes them to Loki.
4. **Dashboards:** Grafana queries Prometheus (PromQL) and Loki (LogQL). Its data sources and dashboard are loaded from files, so nothing has to be clicked by hand.

## The application

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check, returns status and the student ID |
| GET | `/metrics` | Prometheus metrics |
| GET | `/todos` | List all todos |
| POST | `/todos` | Create a todo, body `{"title": "..."}`; returns 400 if the title is empty |
| DELETE | `/todos/<id>` | Delete a todo; returns 404 if it does not exist |
| GET | `/boom` | Demo endpoint: logs an ERROR and returns HTTP 500 |

Logs are JSON, with the levels INFO, WARNING and ERROR, and contain the student ID.

## Run everything

Requirements: Docker with the Compose plugin, and free ports 5000, 9090, 3000 and 3100.

    git clone https://github.com/ibrahim747865/todo-observability.git
    cd todo-observability
    echo "STUDENT_ID=20222022702" > .env
    docker compose up -d --build
    docker compose ps

`docker compose ps` should show five containers: `todo-app`, `prometheus`, `loki`, `alloy` and `grafana`. Wait about 20 seconds for Loki to become ready (`curl localhost:3100/ready`).

| Tool | URL | Notes |
|------|-----|-------|
| App | http://localhost:5000/health | also `/metrics` and `/todos` |
| Prometheus | http://localhost:9090 | Status, Targets: `todo-app` should be UP |
| Grafana | http://localhost:3000 | login `admin` / `admin`; dashboard "Todo App - Student 20222022702" is loaded automatically |
| Loki | http://localhost:3100/ready | query it in Grafana, Explore, data source Loki |

Stop everything with `docker compose down` (add `-v` to delete the stored logs too).

## Generate traffic

Normal requests, 404 errors and 500 errors:

    for i in $(seq 1 120); do
      curl -s localhost:5000/health > /dev/null
      curl -s localhost:5000/todos > /dev/null
      [ $((i % 10)) -eq 0 ] && curl -s localhost:5000/boom > /dev/null
      [ $((i % 7)) -eq 0 ] && curl -s -X DELETE localhost:5000/todos/99 > /dev/null
      sleep 1
    done

## Useful queries

PromQL (Prometheus or Grafana):

    sum by (endpoint) (rate(http_requests_total[1m]))
    histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[1m])))
    sum(rate(http_requests_total{status=~"5.."}[1m]))

LogQL (Grafana, Explore, data source Loki):

    {container="todo-app"}                           # all logs of the app
    {container="todo-app"} |= "boom"                 # text search
    {container="todo-app"} | json | level="ERROR"    # filter by log level
    {container="todo-app"} | json | level="WARNING"

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push and pull request to `main`.

| Stage | What it does |
|-------|--------------|
| build | Installs the dependencies and checks that `app.py` compiles |
| test | Runs the automated tests with `pytest -v` |
| package | Builds the Docker image, tagged with the commit hash |

## Run the tests locally

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    pytest -v

## Repository layout

    app.py, test_app.py, requirements.txt     application and tests
    Dockerfile, docker-compose.yml            packaging and the local stack
    .github/workflows/ci.yml                  CI/CD pipeline
    prometheus.yml                            Prometheus scrape configuration
    loki-config.yaml                          Loki configuration
    alloy-config.alloy                        Alloy: Docker logs to Loki
    grafana/provisioning/                     data sources and dashboard provider
    grafana/dashboards/todo.json              dashboard with 3 panels
    docs/architecture.png                     architecture diagram

No passwords or tokens are stored in the repository. The student ID is read from `.env`, which Git ignores.
