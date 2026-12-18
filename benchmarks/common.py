"""Helpers shared by the benchmark adapters (pandas + stdlib only)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

TARGET = "afrr_capacity_price_up"
EXOGENOUS = [
    "fcr_price_symmetric",
    "consumption_forecast",
    "gas_price_forecast",
    "spot_price_forecast",
    "solar_forecast",
    "wind_onshore_forecast",
    "wind_offshore_forecast",
]
TIMESTAMP = "timestamp_utc"


def load_dataset(path: Path) -> pd.DataFrame:
    """Load the benchmark CSV keeping only the target and the exogenous columns.

    Every pipeline sees the same columns (notably *not* `afrr_capacity_price_down`, which would be
    a near-perfect same-hour proxy for the target). The timestamp is returned as a regular column.
    """
    df = pd.read_csv(path, parse_dates=[TIMESTAMP])
    return df[[TIMESTAMP, TARGET, *EXOGENOUS]].sort_values(TIMESTAMP).reset_index(drop=True)


def write_result(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, default=float))
