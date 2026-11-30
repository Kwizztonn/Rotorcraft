"""Build every review figure from the results dictionary."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from rotorcraft.app import figures_mission as fm
from rotorcraft.app import figures_rotor as fr
from rotorcraft.app.plotstyle import setup

__all__ = ["FIGURES", "build_figures"]

FIGURES: dict[str, Callable[[dict[str, Any], Path], Path]] = {
    "benchmark": fm.fig_benchmark,
    "closure": fm.fig_closure,
    "mission": fm.fig_mission,
    "mass_groups": fm.fig_mass_groups,
    "propulsion": fm.fig_propulsion,
    "psfc": fm.fig_psfc,
    "fuel_scenarios": fm.fig_fuel_scenarios,
    "specific_range": fm.fig_specific_range,
    "cg": fm.fig_cg,
    "radius": fr.fig_radius,
    "hover": fr.fig_hover,
    "blade": fr.fig_blade,
    "power_curve": fr.fig_power_curve,
    "stall": fr.fig_stall,
    "yaw_wind": fr.fig_yaw_wind,
    "yaw_polar": fr.fig_yaw_polar,
    "tilt": fr.fig_tilt,
    "oei_static": fr.fig_oei_static,
    "landing": fr.fig_landing,
    "droop": fr.fig_droop,
    "fan": fr.fig_fan,
}


def build_figures(data: dict[str, Any], folder: Path) -> dict[str, Path]:
    """Render all figures as PNG into ``folder``; return name -> path."""
    setup()
    return {name: fn(data, folder / f"{name}.png") for name, fn in FIGURES.items()}
