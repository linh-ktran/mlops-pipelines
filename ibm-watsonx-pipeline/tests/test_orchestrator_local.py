"""Run the training DAG end to end in local mode (no COS, no watsonx)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.pipeline.config import PipelineConfig
from src.pipeline.dag import build_training_dag
from src.pipeline.orchestrator import PipelineExecutor


@pytest.fixture
def raw_parquet(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rng = np.random.default_rng(0)
    n = 24 * 60
    ts = pd.date_range("2025-01-01", periods=n, freq="h", tz="UTC")
    df = pd.DataFrame(
        {
            "timestamp_utc": ts,
            "electricity_spot_price": 50 + 10 * np.sin(np.arange(n) * 2 * np.pi / 24) + rng.normal(0, 2, n),
            "gas_price_forecast": rng.normal(30, 1, n),
        }
    )
    raw_dir = tmp_path / "local_storage" / PipelineConfig().cos_bucket / "raw"
    raw_dir.mkdir(parents=True)
    df.to_parquet(raw_dir / "raw.parquet", index=False)


def test_training_dag_runs_locally(raw_parquet):
    config = PipelineConfig()
    config.target_variable = "electricity_spot_price"
    executor = PipelineExecutor(config, local=True)
    dag = build_training_dag()
    executor.execute(dag)

    failed = {n: node.metadata.get("error") for n, node in dag.nodes.items() if node.status.value == "failed"}
    assert not failed
    assert executor._ctx["trained_model"].metrics["mae"] > 0
