from flask import Flask, Response, jsonify, request
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
import logging
import sys
from pythonjsonlogger import jsonlogger


app = Flask(__name__)

logger = logging.getLogger("observability-app")
logger.setLevel(logging.INFO)

log_handler = logging.StreamHandler(sys.stdout)
formatter = jsonlogger.JsonFormatter(
    "%(asctime)s %(levelname)s %(name)s %(message)s %(path)s %(status_code)s"
)
log_handler.setFormatter(formatter)

if not logger.handlers:
    logger.addHandler(log_handler)


app_requests_total = Counter(
    "app_requests_total",
    "Total number of application requests",
    ["method", "endpoint", "status_code"]
)

app_errors_total = Counter(
    "app_errors_total",
    "Total number of application errors",
    ["method", "endpoint", "status_code"]
)


@app.route("/")
def home():
    app_requests_total.labels(
        method=request.method,
        endpoint="/",
        status_code="200"
    ).inc()

    logger.info(
        "Normal request received",
        extra={
            "path": "/",
            "status_code": 200
        }
    )

    return jsonify({
        "message": "DevOps Observability Lab app is running",
        "endpoints": ["/", "/error", "/metrics"]
    })


@app.route("/error")
def error():
    app_requests_total.labels(
        method=request.method,
        endpoint="/error",
        status_code="500"
    ).inc()

    app_errors_total.labels(
        method=request.method,
        endpoint="/error",
        status_code="500"
    ).inc()

    logger.error(
        "Simulated application error",
        extra={
            "path": "/error",
            "status_code": 500
        }
    )

    return jsonify({
        "error": "Simulated application error"
    }), 500


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
