"""Assemble the design-review deck from the results, figures and assets."""

from pathlib import Path
from typing import Any

from rotorcraft.app import deck_slides_a as a
from rotorcraft.app import deck_slides_b as b
from rotorcraft.app import deck_slides_c as c
from rotorcraft.app import deck_slides_d as n
from rotorcraft.app import deck_slides_e as e
from rotorcraft.app import deck_slides_f as g
from rotorcraft.app import deck_slides_flow as flow
from rotorcraft.app import deck_slides_g as h
from rotorcraft.app import deck_slides_k as bk
from rotorcraft.app import deck_slides_l as ln
from rotorcraft.app import deck_slides_m as m
from rotorcraft.app import deck_slides_p as pf
from rotorcraft.app import deck_slides_r as r
from rotorcraft.app import deck_slides_s as sy
from rotorcraft.app import deck_slides_u as u
from rotorcraft.app import deck_slides_v as v
from rotorcraft.app import deck_slides_z as z
from rotorcraft.app.deck_content import equation_registry
from rotorcraft.app.deck_kit import DeckKit
from rotorcraft.app.deck_slides_flow import dividers
from rotorcraft.app.equations import EquationRenderer

__all__ = ["ORDER", "build_deck"]

_D = dividers()

ORDER = (
    a.s01_title,
    flow.agenda,
    _D[1],
    a.s02_response,
    ln.l01_compliance,
    a.s04_configuration,
    ln.l02_helicopters,
    pf.p01_dimensions,
    z.z01_model,
    _D[2],
    a.s07_closure,
    ln.l03_waterfall,
    ln.l04_weights,
    n.f11_group_weights,
    m.m01_mass_allocation,
    m.m02_mass_zones,
    a.s11_mission,
    n.f02_fuel_laws,
    b.s13_cruise,
    _D[3],
    b.s14_rotor,
    b.s15_hover,
    ln.l05_sweep,
    b.s16_blade,
    b.s18_stall,
    b.s18_rbs,
    pf.p02_span_loading,
    pf.p03_lift_drag,
    u.u01_mach,
    u.u02_advance_ratio,
    u.u03_tip_speed,
    _D[4],
    b.s19_yaw,
    ln.l06_tail,
    b.s21_cg_flapping,
    n.f08_mast,
    v.v01_stability,
    v.v02_stabiliser_size,
    g.g01_clearance,
    z.z03_tail_wheel,
    _D[5],
    ln.l07_powerplant,
    n.f09_engines,
    u.u04_engines,
    a.s10_drivetrain,
    c.s23_oei,
    c.s24_takeoff,
    g.g02_point,
    pf.p04_radius_payload,
    pf.p05_wat,
    pf.p06_speed_altitude,
    _D[6],
    c.s26_cabin,
    n.f10_layout,
    r.r01_fuel_location,
    r.r02_fit,
    r.r03_upsweep,
    sy.s1_systems,
    z.z02_cutaway,
    m.m03_structure,
    u.u06_door,
    sy.s2_cockpit,
    sy.s3_controls_power,
    sy.s4_installation,
    n.f13_gear_systems,
    ln.l08_hydraulics,
    h.h02_ditching,
    _D[7],
    c.s27_fleet,
    c.s28_table_xx,
    c.s29_scenarios,
    c.s30_limits,
    z.z04_final_table,
    c.s31_summary,
    _D[0],
    a.s03_compliance,
    n.f01_helicopters,
    n.f04_waterfall,
    a.s08_weights,
    n.f05_sweep,
    b.s20_tail,
    b.s22_powerplant,
    b.s22_rating_basis,
    u.u05_engine_table,
    h.h01_hydraulics,
    a.s06_conditions,
    e.e01_afdd_inputs,
    n.f12_cg_table,
    a.s09_propulsion,
    b.s12_fuel_model,
    n.f03_fuel_ledger_audit,
    n.f06_lit_planform,
    e.e02_blade_inputs,
    e.e03_blade_compare,
    b.s17_forward,
    n.f07_lit_limits,
    e.e04_tip_sources,
    e.e05_blade_trace,
    e.e06_prouty_cards,
    v.v03_dollars,
    v.v04_inputs,
    bk.k01_book_check,
    bk.k02_ops_limits,
    c.s32_references,
)


def build_deck(
    data: dict[str, Any], figures: dict[str, Path], assets: Path, template: Path, out: Path
) -> Path:
    """Write the review deck with native equations; return its path."""
    registry = equation_registry(data)
    renderer = EquationRenderer(list(registry.values()), out.parent / "equations")
    kit = DeckKit(template, renderer, registry)
    data = {**data, "_pages": {f.__name__: i + 1 for i, f in enumerate(ORDER)}}
    for build in ORDER:
        build(kit, data, figures, assets)
    return kit.save(out)
