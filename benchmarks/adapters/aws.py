"""Benchmark adapter: AWS SageMaker pipeline (training step + MLflow tracking, local file store)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import TARGET, TIMESTAMP, load_dataset, write_result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--project-dir", type=Path, required=True)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Describe what would run without training",
    )
    args = parser.parse_args()

    if args.dry_run:
        print("[dry-run] aws: train_and_log_model(horizon=1) on a temporary MLflow file store")
        return

    from mlops_serving_starter.training.train import train_and_log_model

    config = json.loads((args.project_dir / "configs" / "train_config.json").read_text())
    config["registered_model_name"] = None
    config["target"] = TARGET

    with tempfile.TemporaryDirectory() as tmp:
        data_path = Path(tmp) / "data.csv"
        load_dataset(args.data).set_index(TIMESTAMP).to_csv(data_path)

        start = time.perf_counter()
        result = train_and_log_model(
            config=config,
            data_path=data_path,
            tracking_uri=f"file://{tmp}/mlruns",
            horizon=1,
        )
        wall = time.perf_counter() - start

    write_result(
        args.out,
        {
            "pipeline": "aws-sagemaker",
            "wall_seconds": wall,
            "metrics": {
                "mae": result["metrics"]["mae"],
                "rmse": result["metrics"]["rmse"],
            },
            "scope": "feature engineering + XGBoost + MLflow tracking and model logging",
        },
    )


if __name__ == "__main__":
    main()
