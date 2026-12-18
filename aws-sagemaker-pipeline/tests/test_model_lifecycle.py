import mlflow
import pytest
from mlflow.tracking import MlflowClient

from mlops_serving_starter.training.promote import promote_version, rollback_version
from mlops_serving_starter.training.quality_gate import check_latest_run, evaluate_run, main

MODEL = "test-model"


@pytest.fixture
def client(tmp_path):
    uri = f"file://{tmp_path / 'mlruns'}"
    mlflow.set_tracking_uri(uri)
    client = MlflowClient(tracking_uri=uri)
    client.create_registered_model(MODEL)
    for _ in range(3):
        client.create_model_version(MODEL, source="dummy")
    return client


def test_rollback_restores_previous_version_and_toggles(client):
    promote_version(client, MODEL, 1, "production")
    promote_version(client, MODEL, 2, "production")

    assert rollback_version(client, MODEL, "production") == 1
    assert int(client.get_model_version_by_alias(MODEL, "production").version) == 1
    assert rollback_version(client, MODEL, "production") == 2


def test_rollback_without_history_raises(client):
    promote_version(client, MODEL, 1, "production")

    with pytest.raises(ValueError, match="nothing to roll back"):
        rollback_version(client, MODEL, "production")


def test_repromoting_same_version_keeps_history(client):
    promote_version(client, MODEL, 1, "staging")
    promote_version(client, MODEL, 2, "staging")
    promote_version(client, MODEL, 2, "staging")

    assert rollback_version(client, MODEL, "staging") == 1


def test_evaluate_run_thresholds():
    assert evaluate_run({"mae": 5.0, "rmse": 7.0}, max_mae=8, max_rmse=8) == []
    assert len(evaluate_run({"mae": 9.0, "rmse": 7.0}, max_mae=8, max_rmse=8)) == 1
    assert "not logged" in evaluate_run({"rmse": 1.0}, max_mae=8)[0]
    assert evaluate_run({}, max_mae=None, max_rmse=None) == []


def _log_run(tmp_path, mae, rmse):
    uri = f"file://{tmp_path / 'mlruns'}"
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment("gate-exp")
    with mlflow.start_run():
        mlflow.log_metrics({"mae": mae, "rmse": rmse})
    return uri


def test_gate_uses_latest_run_and_exit_codes(tmp_path):
    _log_run(tmp_path, mae=20.0, rmse=25.0)
    uri = _log_run(tmp_path, mae=5.0, rmse=7.0)

    assert check_latest_run("gate-exp", uri, max_mae=8).passed
    assert main(["--experiment", "gate-exp", "--tracking-uri", uri, "--max-mae", "8"]) == 0
    assert main(["--experiment", "gate-exp", "--tracking-uri", uri, "--max-mae", "1"]) == 1
    assert main(["--experiment", "gate-exp", "--tracking-uri", uri, "--max-mae", "1", "--dry-run"]) == 0


def test_gate_missing_experiment_fails(tmp_path):
    uri = f"file://{tmp_path / 'mlruns'}"

    assert main(["--experiment", "nope", "--tracking-uri", uri, "--max-mae", "8"]) == 1
