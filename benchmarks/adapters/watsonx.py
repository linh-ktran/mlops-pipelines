"""Benchmark adapter: IBM watsonx pipeline run through its real DAG executor in local mode."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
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
        print("[dry-run] watsonx: PipelineExecutor(local=True) training DAG in a temporary directory")
        return

    project_dir = args.project_dir.resolve()
    data_path = args.data.resolve()
    out_path = args.out.resolve()
    sys.path.insert(0, str(project_dir))
    from src.pipeline.config import PipelineConfig
    from src.pipeline.dag import build_training_dag
    from src.pipeline.orchestrator import PipelineExecutor

    config = PipelineConfig()
    config.target_variable = TARGET

    # LocalStorageClient writes to ./local_storage, so run from a throwaway directory
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        raw_dir = Path("local_storage") / config.cos_bucket / config.raw_data_prefix
        raw_dir.mkdir(parents=True)
        load_dataset(data_path).to_parquet(raw_dir / "benchmark.parquet", index=False)

        executor = PipelineExecutor(config, local=True)
        dag = build_training_dag(config.pipeline_name)
        start = time.perf_counter()
        result = executor.execute(dag)
        wall = time.perf_counter() - start
        os.chdir(project_dir)

    if not result["success"]:
        raise SystemExit(f"watsonx pipeline failed: {result['statuses']}")

    trained = executor._ctx["trained_model"]
    write_result(
        out_path,
        {
            "pipeline": "ibm-watsonx",
            "wall_seconds": wall,
            "steps": {name: node.duration_seconds for name, node in dag.nodes.items()},
            "metrics": {"mae": trained.metrics["mae"], "rmse": trained.metrics["rmse"]},
            "scope": "full training DAG (load, features, train, evaluate, save, register) on local storage "
            "and the mock watsonx client",
        },
    )


if __name__ == "__main__":
    main()
