"""Reader for the tabulated blade airfoil sections (coordinates over chord, dimensionless).

``assets/airfoils/*.csv`` holds the coordinate tables of [Bousman2003, Tables 1-2]:
upper and lower surface points (xu/c, yu/c, xl/c, yl/c) from the leading edge aft.
"""

import csv
from pathlib import Path

import numpy as np

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray

__all__ = ["AIRFOIL_DIR", "airfoil_loop", "read_airfoil"]

AIRFOIL_DIR = Path(__file__).resolve().parents[3] / "assets" / "airfoils"


def read_airfoil(name: str) -> FloatArray:
    """Coordinate table of one airfoil ("SC1095", "SC1094 R8"): columns xu, yu, xl, yl over c."""
    path = AIRFOIL_DIR / f"{name.replace(' ', '_')}.csv"
    if not path.is_file():
        raise ModelInputError(f"no coordinate table for airfoil {name!r}")
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))[1:]
    return np.asarray(rows, dtype=np.float64)


def airfoil_loop(name: str, panels: int) -> list[tuple[float, float]]:
    """Section outline as 2 panels - 1 points (x/c, y/c): upper TE -> LE -> lower TE.

    Linear interpolation of the table at cosine-spaced x/c, so every section has the same
    point count and can be lofted along the blade.
    """
    if panels < 2:
        raise ModelInputError(f"need at least 2 points per surface, got {panels}")
    xu, yu, xl, yl = read_airfoil(name).T
    x = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, panels)))
    upper, lower = np.interp(x, xu, yu), np.interp(x, xl, yl)
    loop = np.r_[np.c_[x, upper][::-1], np.c_[x, lower][1:]]
    return [(float(a), float(b)) for a, b in loop]
