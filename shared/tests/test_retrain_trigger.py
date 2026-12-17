import json
from datetime import UTC, datetime, timedelta

from mlops_core.monitoring.retrain_trigger import (
    PerformanceThresholds,
    RetrainReason,
    evaluate_retraining,
    save_decision,
)

HEALTHY = {"current_mae": 3.0, "current_bias": 0.5, "n_drifted_features": 0, "coverage": 0.9}


def test_healthy_model_does_not_retrain():
    decision = evaluate_retraining(**HEALTHY)

    assert not decision.should_retrain
    assert decision.reason is None


def test_high_mae_triggers_performance_degradation():
    decision = evaluate_retraining(**{**HEALTHY, "current_mae": 12.0})

    assert decision.should_retrain
    assert decision.reason is RetrainReason.PERFORMANCE_DEGRADATION
    assert decision.details["trigger"] == "mae_exceeded"


def test_negative_bias_and_low_coverage_trigger():
    bias = evaluate_retraining(**{**HEALTHY, "current_bias": -9.0})
    coverage = evaluate_retraining(**{**HEALTHY, "coverage": 0.3})

    assert bias.details["trigger"] == "bias_exceeded"
    assert coverage.details["trigger"] == "low_coverage"


def test_drift_triggers_when_performance_is_fine():
    decision = evaluate_retraining(**{**HEALTHY, "n_drifted_features": 3})

    assert decision.reason is RetrainReason.DATA_DRIFT


def test_cooldown_blocks_retraining_with_naive_and_aware_datetimes():
    bad = {**HEALTHY, "current_mae": 50.0}
    recent_aware = datetime.now(UTC) - timedelta(hours=2)
    recent_naive = recent_aware.replace(tzinfo=None)

    for last in (recent_aware, recent_naive):
        decision = evaluate_retraining(**bad, last_retrain_time=last)
        assert not decision.should_retrain
        assert decision.details["blocked_by"] == "cooldown"


def test_cooldown_expired_allows_retraining():
    old = datetime.now(UTC) - timedelta(hours=48)

    decision = evaluate_retraining(**{**HEALTHY, "current_mae": 50.0}, last_retrain_time=old)

    assert decision.should_retrain


def test_custom_thresholds_and_save_decision(tmp_path):
    decision = evaluate_retraining(
        **{**HEALTHY, "current_mae": 5.0}, thresholds=PerformanceThresholds(max_mae=4.0)
    )
    out = tmp_path / "nested" / "decision.json"

    save_decision(decision, out)

    saved = json.loads(out.read_text())
    assert saved["should_retrain"] is True
    assert saved["reason"] == "performance_degradation"
