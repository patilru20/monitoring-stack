# Monitoring Stack — Prometheus + Grafana + Flask App

> **What this demonstrates:** End-to-end application monitoring with custom metrics,
> dashboards, and alerting — the same stack I used at Marquardt India for monitoring
> sync pipelines serving BMW, Porsche, and Audi.

---

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Flask App   │────▶│  Prometheus  │────▶│   Grafana    │
│  (metrics)   │     │  (scrape)    │     │ (dashboards) │
└──────────────┘     └──────┬───────┘     └──────────────┘
                           │
┌──────────────┐           │         ┌──────────────┐
│ Node Exporter│───────────┘    ┌───▶│ Alertmanager │
│ (host metrics)│               │    │ (notify)     │
└──────────────┘               │    └──────────────┘
                    (alert rules)
```

## Components

| Service | Port | Purpose |
|---------|------|---------|
| flask-app | 5050 | Python app exposing custom Prometheus metrics |
| prometheus | 9090 | Metrics collection, storage, alerting rules |
| grafana | 3000 | Visualization dashboards (admin/admin) |
| node-exporter | 9100 | Host-level CPU/memory/disk metrics |
| alertmanager | 9093 | Alert routing and notification |

---

## Quick Start

```bash
# Start everything
docker-compose up -d

# Verify all services are healthy
docker-compose ps

# Generate some traffic to see metrics
for i in $(seq 1 50); do
  curl -s http://localhost:5050/api/orders > /dev/null
  curl -s http://localhost:5050/api/orders -X POST -H "Content-Type: application/json" \
    -d '{"item":"widget","quantity":2}' > /dev/null
  curl -s http://localhost:5050/metrics > /dev/null
done

# Open dashboards
open http://localhost:3000   # Grafana (admin/admin)
open http://localhost:9090   # Prometheus
open http://localhost:9093   # Alertmanager
```

---

## Custom Metrics Exposed

| Metric | Type | Description |
|--------|------|-------------|
| `app_requests_total` | Counter | Total HTTP requests by method/endpoint/status |
| `app_request_latency_seconds` | Histogram | Request duration distribution |
| `app_errors_total` | Counter | Application errors by type |
| `app_orders_total` | Counter | Business metric — orders processed |
| `app_active_requests` | Gauge | Currently in-flight requests |

---

## Alert Rules

| Alert | Condition | Severity |
|-------|-----------|----------|
| AppDown | Instance unreachable for 1m | critical |
| HighErrorRate | >5% error rate over 5m | warning |
| HighLatency | p95 latency >1s over 5m | warning |
| HighCPUUsage | CPU >80% for 5m | warning |
| HighMemoryUsage | Memory >85% for 5m | warning |
| DiskSpaceLow | Disk >85% full | critical |

---

## Grafana Dashboard

Pre-provisioned dashboard includes 7 panels:
1. **Request Rate** — requests/second by endpoint
2. **Latency Percentiles** — p50, p90, p99 response times
3. **Error Rate** — percentage of 5xx responses
4. **Active Requests** — current in-flight gauge
5. **Orders Processed** — business metric counter
6. **CPU Usage** — host CPU from node-exporter
7. **Memory Usage** — host memory from node-exporter

---

## Interview Talking Points

- "I built this monitoring stack to formalize the Prometheus/Grafana patterns I used at Marquardt"
- "At Marquardt, our monitoring dashboards improved incident detection by 40%"
- "The alert rules here mirror what we used for sync pipeline health monitoring"
- "I chose histogram metrics for latency because percentiles (p95, p99) are more actionable than averages"
- "The multi-stage Dockerfile keeps the image small (~60MB) and runs as non-root for security"

---

## Cleanup

```bash
docker-compose down -v   # Stop and remove volumes
```

---

## Decisions & Challenges

### Why Flask (not FastAPI)?
Flask is simpler and more widely recognized. For a monitoring demo, the framework matters
less than the metrics instrumentation. Flask + prometheus_client is the most common
Python monitoring pattern.

### Why docker-compose (not Kubernetes)?
This is meant to run on a laptop in 30 seconds. K8s would add complexity without
demonstrating monitoring concepts better. A separate project covers K8s.

### Why gunicorn?
Production Python apps use WSGI servers, not Flask's dev server. This shows
production-readiness awareness.

### Alert thresholds
Thresholds (5% error rate, 1s p95 latency, 80% CPU) are industry-standard starting
points. In production, you'd tune these based on baseline measurements.
