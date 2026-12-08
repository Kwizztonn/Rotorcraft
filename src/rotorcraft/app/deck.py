"""Assemble the design-review deck from the results, figures and assets."""

from pathlib import Path
from typing import Any

from rotorcraft.app import deck_slides_a as a
from rotorcraft.app import deck_slides_b as b
from rotorcraft.app import deck_slides_c as c
from rotorcraft.app import deck_slides_d as n
from rotorcraft.app import deck_slides_e as e
from rotorcraft.app import deck_slides_f as g
from rotorcraft.app import deck_slides_g as h
from rotorcraft.app.deck_content import equation_registry
from rotorcraft.app.deck_kit import DeckKit
from rotorcraft.app.equations import EquationRenderer

__all__ = ["ORDER", "build_deck"]

ORDER = (
    a.s01_title,
    a.s02_response,
    a.s03_compliance,
    a.s04_configuration,
    a.s05_benchmarks,
    n.f01_helicopters,
    a.s06_conditions,
    a.s07_closure,
    n.f04_waterfall,
    a.s08_weights,
    e.e01_afdd_inputs,
    n.f11_group_weights,
    n.f12_cg_table,
    a.s09_propulsion,
    a.s10_drivetrain,
    a.s11_mission,
    b.s12_fuel_model,
    n.f02_fuel_laws,
    n.f03_fuel_ledger_audit,
    b.s13_cruise,
    b.s14_rotor,
    b.s15_hover,
    n.f05_sweep,
    b.s16_blade,
    n.f06_lit_planform,
    e.e02_blade_inputs,
    e.e03_blade_compare,
    b.s17_forward,
    b.s18_stall,
    n.f07_lit_limits,
    b.s19_yaw,
    b.s20_tail,
    b.s21_cg_flapping,
    n.f08_mast,
    g.g01_clearance,
    b.s22_powerplant,
    n.f09_engines,
    c.s23_oei,
    g.g02_point,
    c.s26_cabin,
    n.f10_layout,
    n.f13_gear_systems,
    h.h01_hydraulics,
    h.h02_ditching,
    c.s27_fleet,
    c.s28_table_xx,
    c.s29_scenarios,
    c.s30_limits,
    c.s31_summary,
    e.e04_tip_sources,
    e.e05_blade_trace,
    e.e06_prouty_cards,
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
