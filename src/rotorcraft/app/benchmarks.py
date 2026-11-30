"""Offshore reference helicopters (OEM brochures and EASA TCDS, Rev2 table).

Sources: AW189 Leonardo Energy brochure; H175 Airbus / EASA EC175B OSD;
Bell 525 OEM offshore mission sheet; H225 Airbus technical data; S-92A EASA
TCDS IM.R.001 issue 9 and S-92A+ offshore technical information.
"""

from typing import NamedTuple

__all__ = ["BENCHMARKS", "Benchmark"]


class Benchmark(NamedTuple):
    """Geometry and mass of one reference aircraft."""

    name: str
    mgw_kg: float
    blades: int
    main_d_m: float
    tail_d_m: float
    d_value_m: float


BENCHMARKS = (
    Benchmark("AW189", 8600.0, 5, 14.60, 2.90, 17.57),
    Benchmark("H175", 7800.0, 5, 14.80, 3.20, 18.06),
    Benchmark("Bell 525", 9299.0, 5, 16.61, 3.05, 19.75),
    Benchmark("H225", 11160.0, 5, 16.20, 3.15, 19.50),
    Benchmark("S-92A", 12020.0, 4, 17.17, 3.35, 20.88),
)
