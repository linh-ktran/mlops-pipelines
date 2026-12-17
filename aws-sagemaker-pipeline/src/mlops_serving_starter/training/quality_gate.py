"""Quality gate: fail (exit 1) when the latest training run is worse than the allowed thresholds.

Usage:
    python -m mlops_serving_starter.training.quality_gate --max-mae 8 --max-rmse 12
    python -m mlops_serving_starter.training.quality_gate --max-mae 8 --dry-run

Reads the metrics that `train.py` logs to MLflow (`mae`, `rmse`) for the most recent run of an experiment.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass

import mlflow
from mlflow.tracking import MlflowClient

logger = logging.getLogger(__name__)

DEFAULT_EXPERIMENT = "capacity-price-forecast"


@dataclass(frozen=True)
class GateResult:
    run_id: str
    metrics: dict[str, float]
    failures: list[str]

    @property
    def passed(self) -> bool:
        return not self.failures


def evaluate_run(
    metrics: dict[str, float],
    *,
    max_mae: float | None = None,
    max_rmse: float | None = None,
) -> list[str]:
    """Return one message per violated threshold (empty list = gate passed)."""
    failures: list[str] = []
    for name, limit in (("mae", max_mae), ("rmse", max_rmse)):
        if limit is None:
            continue
        value = metrics.get(name)
        if value is None:
            failures.append(f"metric '{name}' was not logged by the run")
        elif value > limit:
            failures.append(f"{name}={value:.4f} exceeds the maximum of {limit}")
    return failures


def latest_run_metrics(client: MlflowClient, experiment_name: str) -> tuple[str, dict[str, float]]:
    experiment = client.get_experiment_by_name(experiment_name)
    if experiment is None:
        raise LookupError(f"Experiment '{experiment_name}' not found. Train a model first (make train).")
    runs = client.search_runs(
        [experiment.experiment_id], max_results=1, order_by=["attributes.start_time DESC"]
    )
    if not runs:
        raise LookupError(f"Experiment '{experiment_name}' has no runs.")
    return runs[0].info.run_id, dict(runs[0].data.metrics)


def check_latest_run(
    experiment_name: str,
    tracking_uri: str,
    *,
    max_mae: float | None = None,
    max_rmse: float | None = None,
) -> GateResult:
    mlflow.set_tracking_uri(tracking_uri)
    run_id, metrics = latest_run_metrics(MlflowClient(tracking_uri=tracking_uri), experiment_name)
    return GateResult(run_id, metrics, evaluate_run(metrics, max_mae=max_mae, max_rmse=max_rmse))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gate a model on MAE/RMSE of the latest training run")
    parser.add_argument("--experiment", default=DEFAULT_EXPERIMENT)
    parser.add_argument(
        "--tracking-uri", default=os.getenv("MLFLOW_TRACKING_URI", f"file://{os.getcwd()}/mlruns")
    )
    parser.add_argument("--max-mae", type=float, help="Maximum allowed MAE (EUR/MW)")
    parser.add_argument("--max-rmse", type=float, help="Maximum allowed RMSE (EUR/MW)")
    parser.add_argument("--dry-run", action="store_true", help="Report the result but always exit 0")
    args = parser.parse_args(argv)

    if args.max_mae is None and args.max_rmse is None:
        parser.error("set at least one of --max-mae / --max-rmse")

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        result = check_latest_run(
            args.experiment, args.tracking_uri, max_mae=args.max_mae, max_rmse=args.max_rmse
        )
    except LookupError as exc:
        logger.error(str(exc))
        return 0 if args.dry_run else 1

    logger.info(f"Run {result.run_id}: {result.metrics}")
    if result.passed:
        logger.info("Quality gate PASSED")
        return 0
    for failure in result.failures:
        logger.error(f"Quality gate FAILED: {failure}")
    return 0 if args.dry_run else 1


if __name__ == "__main__":
    sys.exit(main())
