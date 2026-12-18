"""Small helpers the benchmark adapters share."""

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
    # Every pipeline gets the same columns. afrr_capacity_price_down is dropped on purpose,
    # it tracks the target so closely that it would make the problem trivial.
    df = pd.read_csv(path, parse_dates=[TIMESTAMP])
    return df[[TIMESTAMP, TARGET, *EXOGENOUS]].sort_values(TIMESTAMP).reset_index(drop=True)


def write_result(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, default=float))
