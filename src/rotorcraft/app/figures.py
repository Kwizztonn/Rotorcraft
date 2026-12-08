"""Build every review figure from the results dictionary."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from rotorcraft.app import figures_blade as fb
from rotorcraft.app import figures_clearance as fc
from rotorcraft.app import figures_exploded as fx
from rotorcraft.app import figures_layout as fl
from rotorcraft.app import figures_mission as fm
from rotorcraft.app import figures_rev3 as f3
from rotorcraft.app import figures_rotor as fr
from rotorcraft.app import figures_systems as fs
from rotorcraft.app.plotstyle import setup

__all__ = ["FIGURES", "build_figures"]

FIGURES: dict[str, Callable[[dict[str, Any], Path], Path]] = {
    "benchmark": fm.fig_benchmark,
    "closure": fm.fig_closure,
    "mission": fm.fig_mission,
    "propulsion": fm.fig_propulsion,
    "psfc": fm.fig_psfc,
    "fuel_scenarios": fm.fig_fuel_scenarios,
    "specific_range": fm.fig_specific_range,
    "cg": fm.fig_cg,
    "radius": fr.fig_radius,
    "hover": fr.fig_hover,
    "power_curve": fr.fig_power_curve,
    "stall": fr.fig_stall,
    "yaw_wind": fr.fig_yaw_wind,
    "yaw_polar": fr.fig_yaw_polar,
    "oei_static": fr.fig_oei_static,
    "landing": fr.fig_landing,
    "point": fr.fig_point,
    "fuel_laws": f3.fig_fuel_laws,
    "waterfall": f3.fig_waterfall,
    "sweep": f3.fig_sweep,
    "planform_pitch": f3.fig_planform_pitch,
    "yaw_candidates": f3.fig_yaw_candidates,
    "mast": f3.fig_mast,
    "engines": f3.fig_engines,
    "helicopters": f3.fig_helicopters,
    "layout": fl.fig_layout,
    "cabin_section": fl.fig_cabin_section,
    "clearance": fc.fig_clearance,
    "exploded": fx.fig_exploded,
    "tip_shapes": fb.fig_tip_shapes,
    "airfoil_data": fb.fig_airfoil_data,
    "blade_trace": fb.fig_blade_trace,
    "prouty_inertia": fb.fig_prouty_inertia,
    "hydraulics": fs.fig_hydraulics,
    "ditching": fs.fig_ditching,
}


def build_figures(data: dict[str, Any], folder: Path) -> dict[str, Path]:
    """Render all figures as PNG into ``folder``; return name -> path."""
    setup()
    return {name: fn(data, folder / f"{name}.png") for name, fn in FIGURES.items()}
