"""Benchmark adapter: IBM Code Engine pipeline (feature + training steps, without COS I/O)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import TARGET, load_dataset, write_result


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
        print("[dry-run] code-engine: generate_features_pipeline + trainer.train (no COS)")
        return

    sys.path.insert(0, str(args.project_dir))
    from mlops_core.features import generate_features_pipeline
    from src.orchestrator.config import PipelineConfig
    from src.training.trainer import train

    config = PipelineConfig()
    config.target_variable = TARGET
    df = load_dataset(args.data)

    start = time.perf_counter()
    features = generate_features_pipeline(df, TARGET)
    features_done = time.perf_counter()
    trained = train(features, config)
    end = time.perf_counter()

    write_result(
        args.out,
        {
            "pipeline": "ibm-code-engine",
            "wall_seconds": end - start,
            "steps": {"features": features_done - start, "train": end - features_done},
            "metrics": {"mae": trained.metrics["mae"], "rmse": trained.metrics["rmse"]},
            "scope": "shared features + shared trainer; COS reads/writes are not exercised (needs credentials)",
        },
    )


if __name__ == "__main__":
    main()
