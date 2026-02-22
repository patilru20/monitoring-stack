"""
Flask application with Prometheus metrics instrumentation.

Exposes custom business and performance metrics for monitoring:
- Request counts by endpoint/method/status
- Latency histograms (p50, p90, p95, p99)
- Error counters by type
- Business metrics (orders processed)
- Active request gauge

Metrics endpoint: GET /metrics (Prometheus scrape target)
"""

import time
import random
from flask import Flask, request, jsonify
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

app = Flask(__name__)

# --------------- Prometheus Metrics ---------------

# Request counter — tracks total requests by method, endpoint, and HTTP status
REQUEST_COUNT = Counter(
    "app_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

# Latency histogram — measures request duration distribution
# Buckets chosen for typical web app latencies (5ms to 10s)
REQUEST_LATENCY = Histogram(
    "app_request_latency_seconds",
    "Request latency in seconds",
    ["method", "endpoint"],
    buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Error counter — tracks application errors by type
ERROR_COUNT = Counter(
    "app_errors_total",
    "Total application errors",
    ["type"],
)

# Business metric — tracks orders processed
ORDER_COUNT = Counter(
    "app_orders_total",
    "Total orders processed",
    ["status"],
)

# Gauge — tracks currently active (in-flight) requests
ACTIVE_REQUESTS = Gauge(
    "app_active_requests",
    "Number of active requests being processed",
)


# --------------- Middleware ---------------

@app.before_request
def before_request():
    """Record request start time and increment active requests gauge."""
    request._start_time = time.time()
    ACTIVE_REQUESTS.inc()


@app.after_request
def after_request(response):
    """Record request metrics after each response."""
    # Skip metrics endpoint to avoid self-referential counting
    if request.path == "/metrics":
        ACTIVE_REQUESTS.dec()
        return response

    latency = time.time() - getattr(request, "_start_time", time.time())
    endpoint = request.path

    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=endpoint,
        status=response.status_code,
    ).inc()

    REQUEST_LATENCY.labels(
        method=request.method,
        endpoint=endpoint,
    ).observe(latency)

    ACTIVE_REQUESTS.dec()
    return response


# --------------- Routes ---------------

@app.route("/health")
def health():
    """Health check endpoint for Docker and load balancers."""
    return jsonify({"status": "healthy", "timestamp": time.time()})


@app.route("/api/orders", methods=["GET"])
def list_orders():
    """List orders — simulates variable latency."""
    # Simulate database query time (10-100ms)
    time.sleep(random.uniform(0.01, 0.1))
    orders = [
        {"id": 1, "item": "widget", "quantity": 5, "status": "shipped"},
        {"id": 2, "item": "gadget", "quantity": 2, "status": "processing"},
        {"id": 3, "item": "doohickey", "quantity": 1, "status": "delivered"},
    ]
    return jsonify({"orders": orders, "count": len(orders)})


@app.route("/api/orders", methods=["POST"])
def create_order():
    """Create an order — demonstrates business metric tracking."""
    data = request.get_json(silent=True)

    if not data or "item" not in data:
        ERROR_COUNT.labels(type="validation_error").inc()
        ORDER_COUNT.labels(status="failed").inc()
        return jsonify({"error": "Missing 'item' field"}), 400

    # Simulate processing time (50-200ms)
    time.sleep(random.uniform(0.05, 0.2))

    # Simulate occasional failures (5% rate) for realistic error metrics
    if random.random() < 0.05:
        ERROR_COUNT.labels(type="processing_error").inc()
        ORDER_COUNT.labels(status="failed").inc()
        return jsonify({"error": "Order processing failed"}), 500

    ORDER_COUNT.labels(status="success").inc()
    return jsonify({
        "message": "Order created",
        "order": {
            "id": random.randint(100, 9999),
            "item": data["item"],
            "quantity": data.get("quantity", 1),
            "status": "processing",
        },
    }), 201


@app.route("/api/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """Get a specific order — demonstrates 404 error tracking."""
    # Simulate lookup time
    time.sleep(random.uniform(0.005, 0.05))

    if order_id > 100:
        ERROR_COUNT.labels(type="not_found").inc()
        return jsonify({"error": f"Order {order_id} not found"}), 404

    return jsonify({
        "id": order_id,
        "item": "widget",
        "quantity": 3,
        "status": "delivered",
    })


@app.route("/metrics")
def metrics():
    """Prometheus metrics scrape endpoint."""
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


# --------------- Entry Point ---------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
