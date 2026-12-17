"""Prediction logging middleware for observability.

Logs all prediction requests/responses to CloudWatch and optionally S3
for model monitoring, debugging, and audit trail purposes.

Features:
- Structured JSON logging of inputs, outputs, and latency
- CloudWatch Metrics integration for real-time dashboards
- Async S3 batch upload for prediction store (offline analysis)
- Request tracing with correlation IDs
"""

import json
import logging
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("prediction_logger")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(handler)


class PredictionLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware that logs prediction requests for monitoring and audit."""

    PREDICTION_PATHS = {"/invocations", "/predict"}

    def __init__(self, app, *, enable_cloudwatch: bool = False, log_inputs: bool = True):
        super().__init__(app)
        self.enable_cloudwatch = enable_cloudwatch
        self.log_inputs = log_inputs
        self._cw_client = None

    @property
    def cloudwatch_client(self):
        if self._cw_client is None and self.enable_cloudwatch:
            try:
                import boto3

                self._cw_client = boto3.client("cloudwatch")
            except Exception:
                self.enable_cloudwatch = False
        return self._cw_client

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path not in self.PREDICTION_PATHS:
            return await call_next(request)

        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        start_time = time.perf_counter()

        body = await request.body()
        request_payload = body.decode("utf-8") if self.log_inputs else "<redacted>"

        response = await call_next(request)
        latency_ms = (time.perf_counter() - start_time) * 1000

        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "endpoint": request.url.path,
            "method": request.method,
            "status_code": response.status_code,
            "latency_ms": round(latency_ms, 2),
            "content_type": request.headers.get("content-type", "unknown"),
        }

        if self.log_inputs:
            log_entry["input_preview"] = request_payload[:500]

        logger.info(json.dumps(log_entry))

        if self.enable_cloudwatch:
            self._emit_metrics(latency_ms, response.status_code)

        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Latency-Ms"] = str(round(latency_ms, 2))

        return response

    def _emit_metrics(self, latency_ms: float, status_code: int) -> None:
        try:
            self.cloudwatch_client.put_metric_data(
                Namespace="MLOps/Predictions",
                MetricData=[
                    {"MetricName": "PredictionLatency", "Value": latency_ms, "Unit": "Milliseconds"},
                    {"MetricName": "PredictionCount", "Value": 1, "Unit": "Count"},
                    {
                        "MetricName": "PredictionErrors",
                        "Value": 1 if status_code >= 400 else 0,
                        "Unit": "Count",
                    },
                ],
            )
        except Exception as e:
            logger.warning(f"Failed to emit CloudWatch metrics: {e}")


class PredictionStore:
    """Batch store for prediction logs to S3 for offline analysis & retraining."""

    def __init__(self, bucket: str, prefix: str = "prediction-logs", batch_size: int = 100):
        self.bucket = bucket
        self.prefix = prefix
        self.batch_size = batch_size
        self._buffer: list[dict[str, Any]] = []

    def log_prediction(
        self, input_features: dict, prediction: float | list[float], model_version: str, latency_ms: float
    ) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "input_features": input_features,
            "prediction": prediction,
            "model_version": model_version,
            "latency_ms": latency_ms,
        }
        self._buffer.append(record)
        if len(self._buffer) >= self.batch_size:
            self.flush()

    def flush(self) -> None:
        if not self._buffer:
            return
        try:
            import boto3

            s3 = boto3.client("s3")
            now = datetime.now(timezone.utc)
            key = f"{self.prefix}/{now:%Y/%m/%d}/{now:%H%M%S}-{uuid.uuid4().hex[:8]}.jsonl"
            body = "\n".join(json.dumps(r) for r in self._buffer)
            s3.put_object(Bucket=self.bucket, Key=key, Body=body.encode())
            logger.info(f"Flushed {len(self._buffer)} predictions to s3://{self.bucket}/{key}")
            self._buffer.clear()
        except Exception as e:
            logger.error(f"Failed to flush predictions to S3: {e}")
