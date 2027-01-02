"""Build every review figure from the results dictionary.

Data charts come from the Plotly ``charts_*`` modules, schematics from the Matplotlib
``figures_*`` modules (ADR 0013).
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from rotorcraft.app import charts_blade as cb
from rotorcraft.app import charts_mach as ch
from rotorcraft.app import charts_mission as cm
from rotorcraft.app import charts_ops as co
from rotorcraft.app import charts_perf as cp
from rotorcraft.app import charts_rev3 as c3
from rotorcraft.app import charts_rotor as cr
from rotorcraft.app import charts_stability as cs
from rotorcraft.app import figures_blade as fb
from rotorcraft.app import figures_clearance as fc
from rotorcraft.app import figures_dimensions as fd
from rotorcraft.app import figures_door as fdr
from rotorcraft.app import figures_exploded as fx
from rotorcraft.app import figures_flow as ff
from rotorcraft.app import figures_layout as fl
from rotorcraft.app import figures_mass_cad as fm
from rotorcraft.app import figures_packaging as fpk
from rotorcraft.app import figures_seating as fseat
from rotorcraft.app import figures_systems as fs
from rotorcraft.app.plotstyle import setup

__all__ = ["FIGURES", "build_figures"]

FIGURES: dict[str, Callable[[dict[str, Any], Path], Path]] = {
    "closure": cm.fig_closure,
    "mission": cm.fig_mission,
    "propulsion": cm.fig_propulsion,
    "psfc": cm.fig_psfc,
    "fuel_scenarios": cm.fig_fuel_scenarios,
    "group_weights": cm.fig_group_weights,
    "specific_range": cm.fig_specific_range,
    "cg": cm.fig_cg,
    "radius": cr.fig_radius,
    "hover": cr.fig_hover,
    "power_curve": cr.fig_power_curve,
    "radius_payload": cp.fig_radius_payload,
    "wat": cp.fig_wat,
    "speed_altitude": cp.fig_speed_altitude,
    "lift_drag": cp.fig_lift_drag,
    "power_speeds": cp.fig_power_speeds,
    "span_loading": cp.fig_span_loading,
    "dimensions": fd.fig_dimensions,
    "stall": cr.fig_stall,
    "rbs": cr.fig_rbs,
    "yaw_wind": cr.fig_yaw_wind,
    "yaw_polar": cr.fig_yaw_polar,
    "oei_static": co.fig_oei_static,
    "landing": co.fig_landing,
    "takeoff": co.fig_takeoff,
    "point": co.fig_point,
    "fuel_laws": c3.fig_fuel_laws,
    "hover_validation": c3.fig_hover_validation,
    "waterfall": c3.fig_waterfall,
    "sweep": cb.fig_sweep,
    "planform_pitch": cb.fig_planform_pitch,
    "yaw_candidates": c3.fig_yaw_candidates,
    "mast": c3.fig_mast,
    "engines": co.fig_engines,
    "break_even": co.fig_break_even,
    "helicopters": c3.fig_helicopters,
    "layout": fl.fig_layout,
    "cabin_section": fl.fig_cabin_section,
    "upsweep": fpk.fig_upsweep,
    "clearance": fc.fig_clearance,
    "body_flow": ff.fig_body_flow,
    "exploded": fx.fig_exploded,
    "tip_shapes": fb.fig_tip_shapes,
    "airfoil_data": cb.fig_airfoil_data,
    "blade_trace": cb.fig_blade_trace,
    "prouty_inertia": cb.fig_prouty_inertia,
    "hydraulics": fs.fig_hydraulics,
    "ditching": fs.fig_ditching,
    "seating_m2": fseat.fig_seating_m2,
    "mass_allocation": fm.fig_mass_allocation,
    "mass_zones": fm.fig_mass_zones,
    "structure": fm.fig_structure,
    "door_surround": fdr.fig_door_surround,
    "mu_sweep": ch.fig_mu_sweep,
    "disc_mach": ch.fig_disc_mach,
    "tip_speed_space": ch.fig_tip_speed_space,
    "engine_options": ch.fig_engine_options,
    "pitch_stability": cs.fig_pitch_stability,
}


def build_figures(data: dict[str, Any], folder: Path) -> dict[str, Path]:
    """Render all figures as PNG into ``folder``; return name -> path."""
    setup()
    return {name: fn(data, folder / f"{name}.png") for name, fn in FIGURES.items()}
