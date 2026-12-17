from fastapi.testclient import TestClient

from mlops_serving_starter.api.app import create_app


class _FakeService:
    def predict(self, records):
        return [1.0 for _ in records]


def test_predict_endpoint(monkeypatch):
    monkeypatch.setattr(
        "mlops_serving_starter.api.app.get_model_service",
        lambda: _FakeService(),
    )
    monkeypatch.setenv("TARGET_NAME", "afrr_capacity_price_up")
    monkeypatch.setenv("FORECAST_HORIZON", "1")
    client = TestClient(create_app())

    response = client.post(
        "/predict",
        json={
            "records": [
                {
                    "afrr_capacity_price_up_lag_1_h1": 25.0,
                    "rolling_mean_7": 23.0,
                    "holiday_status": 0,
                    "weekend_status": 0,
                }
            ]
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["predictions"] == [1.0]
    assert data["target"] == "afrr_capacity_price_up"
    assert data["horizon"] == 1
    assert data["unit"] == "EUR/MW"


def test_prediction_logging_headers_and_redaction(monkeypatch, caplog):
    monkeypatch.setattr("mlops_serving_starter.api.app.get_model_service", lambda: _FakeService())
    monkeypatch.setenv("LOG_PREDICTION_INPUTS", "false")
    client = TestClient(create_app())

    with caplog.at_level("INFO", logger="prediction_logger"):
        response = client.post(
            "/predict",
            json={"records": [{"rolling_mean_7": 23.0}]},
            headers={"X-Correlation-ID": "abc-123"},
        )

    assert response.status_code == 200
    assert response.json()["predictions"] == [1.0]
    assert response.headers["X-Correlation-ID"] == "abc-123"
    assert float(response.headers["X-Latency-Ms"]) >= 0
    assert any("abc-123" in r.message and "input_preview" not in r.message for r in caplog.records)


def test_health_is_not_logged(monkeypatch, caplog):
    client = TestClient(create_app())

    with caplog.at_level("INFO", logger="prediction_logger"):
        response = client.get("/health")

    assert response.status_code == 200
    assert "X-Correlation-ID" not in response.headers
    assert not caplog.records
