"""JSON writer/reader for the review data set."""

import json
from pathlib import Path
from typing import Any

import numpy as np

__all__ = ["read_json", "write_json"]


def _default(obj: object) -> object:
    """Convert NumPy scalars and arrays for JSON."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.generic):
        return obj.item()
    raise TypeError(f"not JSON serialisable: {type(obj).__name__}")


def write_json(data: dict[str, Any], path: Path) -> None:
    """Write a results dictionary as indented UTF-8 JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, default=_default, indent=1, ensure_ascii=False), encoding="utf-8"
    )


def read_json(path: Path) -> dict[str, Any]:
    """Read a results dictionary written by :func:`write_json`."""
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data
