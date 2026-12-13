"""JSON-safe conversion helpers for pandas objects."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd


def records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a DataFrame to JSON-safe records (NaN -> null, numpy -> python)."""
    if df.empty:
        return []
    return json.loads(df.to_json(orient="records", date_format="iso"))


def scalar(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if np.isnan(value) else round(float(value), 4)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    return value


def clean_dict(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: scalar(value) for key, value in payload.items()}
