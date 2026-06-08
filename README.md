# DevOps Observability Lab

## Objective

This project implements a complete observability system for a containerized application using Docker Compose, Prometheus, Grafana, Loki, and Promtail.

The system includes:

* A small Flask application exposing a `/metrics` endpoint
* Custom Prometheus counters:

  * `app_requests_total`
  * `app_errors_total`
* JSON-structured application logs
* Prometheus metrics collection
* Grafana dashboards for visualization
* Loki + Promtail log collection
* A critical alert rule when the application error rate exceeds 5 errors per minute

---

## Architecture Diagram

```mermaid
flowchart LR
    User[User / curl / Browser] --> App[Flask Application]

    App -->|/metrics endpoint| Prometheus[Prometheus]
    Prometheus -->|metrics datasource| Grafana[Grafana Dashboard]
    Prometheus -->|alert query| GrafanaAlerting[Grafana Alerting]

    App -->|JSON logs to stdout| DockerLogs[Docker Container Logs]
    DockerLogs --> Promtail[Promtail]
    Promtail --> Loki[Loki]
    Loki -->|logs datasource| GrafanaExplore[Grafana Explore]
```

---

## Technology Stack

| Component         | Purpose                                               |
| ----------------- | ----------------------------------------------------- |
| Docker Compose    | Runs the full observability stack with one command    |
| Flask             | Demo application                                      |
| prometheus-client | Exposes application metrics                           |
| Prometheus        | Scrapes and stores application metrics                |
| Grafana           | Visualizes metrics and logs, and manages alerting     |
| Loki              | Stores application logs                               |
| Promtail          | Collects Docker container logs and sends them to Loki |

---

## Project Structure

```text
devops-observability-lab/
├── app/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── prometheus/
│   ├── prometheus.yml
│   └── alert_rules.yml
├── loki/
│   └── loki-config.yml
├── promtail/
│   └── promtail-config.yml
├── grafana/
│   ├── dashboards/
│   │   └── app-dashboard.json
│   └── provisioning/
│       ├── alerting/
│       │   └── app-alert-rule.yml
│       ├── dashboards/
│       │   └── dashboards.yml
│       └── datasources/
│           └── datasources.yml
├── docs/
│   └── screenshots/
├── docker-compose.yml
└── README.md
```

---

## How to Run

Start the full system with one command:

```bash
docker compose up --build
```

After startup, open:

| Service    | URL                   |
| ---------- | --------------------- |
| Flask App  | http://localhost:5000 |
| Prometheus | http://localhost:9090 |
| Grafana    | http://localhost:3000 |
| Loki       | http://localhost:3100 |

Grafana login:

```text
Username: admin
Password: admin
```

---

## Application Endpoints

| Endpoint   | Description                                                                  |
| ---------- | ---------------------------------------------------------------------------- |
| `/`        | Normal request, increments `app_requests_total`                              |
| `/error`   | Simulated error, increments both `app_requests_total` and `app_errors_total` |
| `/metrics` | Prometheus metrics endpoint                                                  |

Example:

```bash
curl http://localhost:5000/
curl http://localhost:5000/error
curl http://localhost:5000/metrics
```

---

## Monitoring Strategy

The Flask application exposes Prometheus metrics at `/metrics`.

Prometheus scrapes the application every 5 seconds using this target:

```yaml
targets: ["app:5000"]
```

The application defines two custom counters:

```text
app_requests_total
app_errors_total
```

These counters are visualized in Grafana using a provisioned dashboard.

---

## Logging Strategy

The application writes logs to standard output in JSON format.

Example JSON log:

```json
{
  "asctime": "2026-06-08 14:51:28,041",
  "levelname": "ERROR",
  "name": "observability-app",
  "message": "Simulated application error",
  "path": "/error",
  "status_code": 500
}
```

Docker stores the container logs. Promtail reads the Docker logs, parses the inner JSON fields, attaches labels such as `container`, `level`, `path`, and `status_code`, and sends the logs to Loki.

Logs are viewed and filtered in Grafana Explore using Loki queries.

Example LogQL query:

```logql
{container="observability-app", level="ERROR"}
```

---

## Alerting

The system includes a critical alert rule named:

```text
CriticalHighErrorRate
```

The alert fires when the application produces more than 5 errors in 1 minute.

Prometheus expression:

```promql
sum(increase(app_errors_total[1m])) > 5
```

Grafana-managed alert expression:

```promql
sum(increase(app_errors_total[1m]))
```

Threshold:

```text
above 5
```

---

## How to Trigger the Critical Alert

Run the stack:

```bash
docker compose up --build
```

Then generate errors:

```bash
for i in {1..10}; do curl http://localhost:5000/error; done
```

Wait around 10–20 seconds for Grafana to evaluate the alert rule.

Then open:

```text
Grafana -> Alerting -> Alert rules -> CriticalHighErrorRate
```

The alert should change to:

```text
Firing / Alerting
```

---

## Evidence Screenshots

### 1. Grafana Dashboard Showing Custom Application Metrics

This dashboard shows:

* Total application requests
* Total application errors
* Errors in the last 1 minute

![Grafana dashboard showing application metrics](docs/screenshots/grafana-chart.png)

---

### 2. Grafana Explore Showing Filtered JSON Logs

This screenshot shows filtered JSON logs from the Flask application using Loki.

Query:

```logql
{container="observability-app", level="ERROR"}
```

![Grafana Explore showing filtered JSON logs](docs/screenshots/loki1.png)

Additional JSON log view:

![Grafana Explore JSON log details](docs/screenshots/loki2.png)

---

### 3. Grafana Alerting Tab Showing Active Critical Alert

This screenshot shows the `CriticalHighErrorRate` alert in the Grafana Alerting tab.

![Grafana Alerting tab showing active alert](docs/screenshots/alert-instances-grafana.png)

---

### Extra Evidence: Prometheus Alert Firing

Prometheus also shows the same critical alert firing.

![Prometheus critical alert firing](docs/screenshots/prometheus-critical.png)

---

## Analysis

### Why is JSON-structured logging more efficient than plain text logs?

JSON-structured logging is more efficient because every log message has a predictable structure. Fields such as `levelname`, `message`, `path`, and `status_code` can be parsed automatically by logging systems.

With plain text logs, the system has to search through raw text and guess the meaning of each part of the log line. With JSON logs, filtering is easier and more reliable. For example, instead of searching for the word `error` inside unstructured text, Loki can filter logs by a parsed label such as:

```logql
{level="ERROR"}
```

This makes log analysis faster, cleaner, and more useful for debugging.

---

### What is the fundamental technical difference between Prometheus and Loki?

Prometheus is a metrics system. It stores numeric time-series data such as request counts, error counts, CPU usage, memory usage, and request duration.

Example metric:

```text
app_errors_total 10
```

Prometheus is best used for dashboards, trends, thresholds, and alerting.

Loki is a logging system. It stores log events, which are detailed records of what happened inside the application.

Example log:

```json
{
  "levelname": "ERROR",
  "message": "Simulated application error",
  "path": "/error",
  "status_code": 500
}
```

The key difference is that Prometheus tells us that something is wrong using numeric metrics, while Loki helps explain why it is wrong using detailed logs.

---

### How would you handle long-term log retention for 6 months without depleting disk resources?

For long-term log retention, I would avoid keeping all logs on the local server disk. Instead, I would use a retention and archival strategy:

1. Store old logs in object storage such as Amazon S3, Google Cloud Storage, Azure Blob Storage, or MinIO.
2. Compress logs to reduce storage usage.
3. Apply retention policies so unnecessary logs are deleted automatically after the required period.
4. Reduce noisy debug logs in production.
5. Keep only useful labels indexed to avoid unnecessary index growth.
6. Separate hot and cold storage: recent logs stay quickly searchable, while older logs are archived in cheaper storage.

This approach keeps logs available for audits and debugging while preventing the server disk from filling up.

---

## Cleanup

Stop and remove the containers:

```bash
docker compose down
```

To remove volumes as well:

```bash
docker compose down -v
```
