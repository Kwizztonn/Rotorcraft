"""CAD dimension deck: one dimensioned drawing and its millimetre table per slide.

Same drawings (``output/cad/*.png`` from ``build_cad_doc``) and the same row builders
(``cad_tables``) as the DOCX, on the ITU template, so the two never disagree.
Lengths are whole millimetres from the datum (x aft from the nose, y to starboard,
z up from the ground line).
"""

from pathlib import Path
from typing import Any

from pptx.enum.text import PP_ALIGN
from pptx.util import Inches

from rotorcraft.app import cad_tables
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.app.equations import EquationRenderer
from rotorcraft.app.geometry_export import geometry_dict

__all__ = ["build_cad_deck"]

_SOURCE = "Team 3 Rev3.9 frozen geometry (ADR 0021) · rotorcraft.app.cad_tables · all lengths in mm"
_NOTE = 12  # caption size, pt


def _drawing(k: DeckKit, slide: object, path: Path) -> None:
    """Centre a drawing in the 11.9 x 4.95 inch area under the headline."""
    pic: Any = k.picture(slide, path, 0.83, 1.95, w=11.9, h=4.95)
    pic.left += (Inches(11.9) - pic.width) // 2


def _title(k: DeckKit, figs: Path) -> None:
    s = k.title_slide()
    k.text(s, 1.0, 2.2, 11.33, 0.7, ["CAD Dimensions · Rev3.9"], size=32, align=PP_ALIGN.CENTER)
    k.text(
        s,
        1.0,
        2.95,
        11.33,
        0.45,
        ["Team 3 offshore helicopter · frozen geometry for the Creo model · lengths in mm"],
        size=18,
        bold=False,
        color=GREY,
        align=PP_ALIGN.CENTER,
    )
    k.picture(s, figs / "cad_side.png", 3.2, 3.6, h=2.8)


def _reading(k: DeckKit, data: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Reading the Numbers",
        "Every length is whole millimetres from the datum; no thousands separator is used",
        _SOURCE,
    )
    k.table(
        s, 0.83, 1.95, [2.2, 9.6], [["Written", "Means"], *cad_tables.READING], size=14, row_h=0.5
    )
    k.text(
        s,
        0.83,
        5.75,
        11.8,
        0.9,
        [
            "Datum: x aft from the nose tip, y to starboard from the centre line, z up from the "
            "ground "
            "line with the gear down. A point is the decimal mark."
        ],
        size=14,
        bold=False,
    )


def _side(k: DeckKit, data: dict[str, Any], figs: Path) -> None:
    s = k.slide("CAD · Side View", "Side view and principal dimensions", _SOURCE)
    k.picture(s, figs / "cad_side.png", 0.83, 1.95, w=7.9)
    k.table(
        s,
        8.95,
        1.95,
        [2.65, 1.15],
        [["Dimension", "mm"], *cad_tables.principal_rows(data)],
        size=11,
        row_h=0.38,
    )


def _plan(k: DeckKit, data: dict[str, Any], figs: Path) -> None:
    s = k.slide("CAD · Plan and Front Views", "Plan and front views: main widths", _SOURCE)
    _drawing(k, s, figs / "cad_plan.png")


def _stations(k: DeckKit, geo: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Fuselage Stations",
        "Loft the body through eleven rounded-rectangle stations",
        f"{_SOURCE} · corner r = ratio × min(W/2, (z_t − z_b)/2); linear between stations",
    )
    k.picture(s, figs / "cad_body_plan.png", 0.83, 1.95, w=4.6)
    head = ["x", "W", "z_b", "z_t", "corner r"]
    k.table(s, 5.75, 1.95, [1.4] * 5, [head, *cad_tables.station_rows(geo)], size=12, row_h=0.38)


def _boxes(k: DeckKit, geo: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Equipment Envelopes",
        "Fixed parts and equipment as boxes and cylinders from the datum",
        f"{_SOURCE} · '±a to ±b' is one part on each side between |y| = a and |y| = b",
    )
    head = ["Part", "x0", "x1", "y", "z0", "z1"]
    k.table(
        s,
        0.83,
        1.95,
        [4.4, 1.3, 1.3, 2.2, 1.3, 1.3],
        [head, *cad_tables.box_rows(geo)],
        size=13,
        row_h=0.45,
    )


def _cabin(k: DeckKit, geo: dict[str, Any], figs: Path) -> None:
    s = k.slide("CAD · Cabin Drawing", "Cabin interior: plan and section at a seat row", _SOURCE)
    _drawing(k, s, figs / "cad_cabin.png")
    s = k.slide(
        "CAD · Cabin Table",
        "Sixteen seats in four rows, a central aisle and two crew seats",
        f"{_SOURCE} · seat x, y = centre of the footprint; heights from the cabin floor",
    )
    head = ["Item", "Size (mm)", "Position (mm)"]
    k.table(
        s,
        0.83,
        1.95,
        [3.1, 3.4, 5.3],
        [head, *cad_tables.cabin_rows(geo)],
        size=12,
        row_h=0.31,
        right_cols=(),
    )


def _door(k: DeckKit, data: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Door Surround at F4",
        "A header, a sill and two edge frames carry the F4 load around the aft door",
        f"{_SOURCE} · preliminary I-sections, 7050-T7451 (ADR 0025)",
    )
    k.picture(s, figs / "door_surround.png", 3.6, 1.8, h=3.0)
    head = ["Member", "No.", "Depth", "Cap", "Web", "Position"]
    k.table(
        s,
        0.83,
        4.9,
        [2.6, 0.6, 0.9, 1.2, 0.8, 5.7],
        [head, *cad_tables.door_rows(data)],
        size=11,
        row_h=0.3,
        right_cols=(),
    )


def _sponson(k: DeckKit, geo: dict[str, Any], data: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Sponson, Fuel and Gear",
        "Each sponson holds the fuel cell, float pack, gas bottle and aft-retracting wheel",
        _SOURCE,
    )
    _drawing(k, s, figs / "cad_sponson.png")
    s = k.slide(
        "CAD · Gear, Fuel and Float Table",
        "All three legs swing 90° aft; floats stow between the fuel cell and the strut",
        f"{_SOURCE} · floats: deployed cylinders",
    )
    k.table(
        s,
        0.83,
        1.95,
        [4.0, 2.6, 2.8, 2.4],
        [["Part", "x", "y", "z"], *cad_tables.sponson_rows(geo)],
        size=12,
        row_h=0.33,
        right_cols=(),
    )
    k.table(
        s,
        0.83,
        5.2,
        [4.0, 2.6, 2.8, 2.4],
        [["Deployed float", "x", "Ø", "Volume (m³)"], *cad_tables.float_rows(data)],
        size=13,
        row_h=0.36,
        right_cols=(),
    )


def _tail(k: DeckKit, geo: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Tail Surfaces",
        "Fin and tailplane outlines, tail rotor and the drive shaft inside the boom",
        _SOURCE,
    )
    k.picture(s, figs / "cad_tail.png", 1.6, 1.95, w=6.3, h=4.95)
    k.table(
        s,
        7.45,
        1.95,
        [2.0, 1.0, 1.1, 1.1],
        [["Surface", "Vertex", "x", "z"], *cad_tables.outline_rows(geo)],
        size=11,
        row_h=0.29,
    )
    k.table(
        s,
        7.45,
        4.7,
        [3.0, 1.1, 1.1],
        [["Tail shaft node", "x", "z"], *cad_tables.shaft_rows(geo)],
        size=11,
        row_h=0.29,
    )


def _blade(k: DeckKit, geo: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Main-Rotor Blade",
        "Blade planform, airfoil sections, twist and the swept anhedral tip",
        f"{_SOURCE} · pitch axis at the quarter chord",
    )
    k.picture(s, figs / "cad_blade.png", 1.2, 1.95, w=6.2, h=4.95)
    head = ["r/R", "r", "section", "chord", "pitch °", "sweep", "droop"]
    k.table(
        s,
        7.25,
        1.95,
        [0.7, 0.7, 1.1, 0.75, 0.8, 0.7, 0.7],
        [head, *cad_tables.blade_rows(geo)],
        size=11,
        row_h=0.29,
    )


def _checks(k: DeckKit, data: dict[str, Any], figs: Path) -> None:
    s = k.slide(
        "CAD · Fit Checks", "Everything drawn fits: need against have for each check", _SOURCE
    )
    head = ["Check", "Need", "Have", "Unit", "Fits"]
    k.table(
        s,
        0.83,
        1.95,
        [5.6, 1.6, 1.6, 1.4, 1.6],
        [head, *cad_tables.check_rows(data)],
        size=10,
        row_h=0.255,
    )


def build_cad_deck(data: dict[str, Any], figs: Path, template: Path, out: Path) -> Path:
    """Write the CAD dimension deck from the drawings in ``figs``; return its path."""
    kit = DeckKit(template, EquationRenderer([], out.parent / "equations"), {})
    geo = geometry_dict(data)
    _title(kit, figs)
    _reading(kit, data, figs)
    _side(kit, data, figs)
    _plan(kit, data, figs)
    _stations(kit, geo, figs)
    _boxes(kit, geo, figs)
    _cabin(kit, geo, figs)
    _door(kit, data, figs)
    _sponson(kit, geo, data, figs)
    _tail(kit, geo, figs)
    _blade(kit, geo, figs)
    _checks(kit, data, figs)
    return kit.save(out)
