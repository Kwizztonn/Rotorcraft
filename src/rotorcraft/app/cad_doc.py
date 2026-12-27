"""CAD hand-over document: drawings, dimensions and coordinates as DOCX plus CSV files.

Only geometry: every length is written in whole millimetres with no thousands
separator (``figures_cad.mm``), converted from SI metres only here, at the output
boundary. Every number comes from ``geometry_dict`` (the same data the renders
use) and ``review.json``, so the document follows the design when it changes.
"""

import csv
import shutil
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocumentType
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from rotorcraft.app import cad_tables, figures_cad
from rotorcraft.app.figures_cad import mm as _mm
from rotorcraft.app.figures_cad_cabin import fig_cad_cabin
from rotorcraft.app.figures_cad_sponson import fig_cad_sponson
from rotorcraft.app.figures_door import fig_door_surround
from rotorcraft.app.geometry_export import geometry_dict
from rotorcraft.common.constants import (
    CABIN_FLOOR_Z_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    TAIL_SHAFT_DEPTH_M,
    TAIL_SHAFT_MIN_GAP_M,
)
from rotorcraft.io.airfoils import AIRFOIL_DIR

__all__ = ["build_cad_doc"]

_Rows = Sequence[Sequence[str]]
_FIGURES: tuple[Callable[[dict[str, Any], Path], Path], ...] = (
    figures_cad.fig_cad_side,
    figures_cad.fig_cad_plan,
    figures_cad.fig_cad_body_plan,
    fig_cad_cabin,
    fig_door_surround,
    fig_cad_sponson,
    figures_cad.fig_cad_tail,
    figures_cad.fig_cad_blade,
)
_STATION_HEAD = ("x (mm)", "W (mm)", "z_b (mm)", "z_t (mm)", "corner r (mm)")
_BOX_HEAD = ("Part", "x0 (mm)", "x1 (mm)", "y (mm)", "z0 (mm)", "z1 (mm)")
_BLADE_HEAD = (
    "r/R (-)",
    "r (mm)",
    "section",
    "chord (mm)",
    "pitch (deg)",
    "aft sweep (mm)",
    "droop (mm)",
)
_SHAFT_HEAD = ("Node", "x (mm)", "z (mm)")
_OUTLINE_HEAD = ("Surface", "Vertex", "x (mm)", "z (mm)")


def _u(length_m: float) -> str:
    """Length for running text: whole millimetres with the unit, '6850 mm'."""
    return f"{_mm(length_m)} mm"


def _table(doc: DocumentType, header: Sequence[str], rows: _Rows) -> None:
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Light Grid Accent 1"
    for cell, text in zip(table.rows[0].cells, header, strict=True):
        cell.text = text
    for row in rows:
        for cell, text in zip(table.add_row().cells, row, strict=True):
            cell.text = text
    for i, row in enumerate(table.rows, start=1):
        for cell in row.cells:
            for par in cell.paragraphs:
                par.runs[0].font.size = Pt(9)
                par.paragraph_format.keep_with_next = i < len(table.rows)  # no split over a page
    doc.add_paragraph()


def _figure(doc: DocumentType, path: Path, caption: str, width_cm: float = 16.5) -> None:
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.runs[0].font.size = Pt(9)
    cap.runs[0].italic = True


def _page(doc: DocumentType, landscape: bool) -> None:
    """Start a new page section, landscape for the wide drawings."""
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    short, long = sorted((sec.page_width, sec.page_height))
    sec.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = (long, short) if landscape else (short, long)
    sec.left_margin = sec.right_margin = Cm(2.0)


def _write_csv(path: Path, header: Sequence[str], rows: _Rows) -> Path:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def _intro(doc: DocumentType) -> None:
    doc.add_heading("Team 3 offshore helicopter: CAD dimensions", 0)
    doc.add_paragraph(
        "Rev3.8 design. This document holds only what is needed to draw the aircraft in CAD: "
        "the datum, every dimension and coordinate, and dimensioned drawings. The CSV files next "
        "to it hold the same tables for import, and the full-resolution PNG drawings sit in the "
        "same folder for zooming in."
    )
    doc.add_heading("1  Datum, units and how to read the numbers", 1)
    for text in (
        "Origin at the nose tip on the static ground line (aircraft on its wheels, level).",
        "x positive aft, y positive to starboard (right), z positive up.",
        "Every length is in millimetres (mm), written as a whole number with no thousands "
        "separator. Angles are in degrees. Table headers repeat the unit in brackets.",
        "The aircraft is symmetric about y = 0 except the tail rotor, which sits to port (y < 0).",
        "Concept geometry: model to the values given; fillets and fairings are free where not "
        "stated.",
    ):
        doc.add_paragraph(text, style="List Bullet")
    _table(doc, ["Written", "Means"], cad_tables.READING)


def _principal(doc: DocumentType, data: dict[str, Any], out: Path) -> None:
    doc.add_heading("2  Principal dimensions", 1)
    _table(doc, ["Dimension", "Value (mm)"], cad_tables.principal_rows(data))
    _page(doc, landscape=True)
    _figure(doc, out / "cad_side.png", "Figure 1. Side view, ordinates in mm from the datum.", 24.0)
    _page(doc, landscape=True)
    _figure(doc, out / "cad_plan.png", "Figure 2. Plan and front views, in mm.", 24.0)
    _page(doc, landscape=False)


def _fuselage(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    doc.add_heading("3  Fuselage", 1)
    doc.add_paragraph(
        "Loft the body through the stations below. Each section is a rounded rectangle: full "
        "width W, bottom z_b, top z_t, corner radius r = "
        f"{SECTION_CORNER_RATIO:.2f} × min(W/2, (z_t − z_b)/2). Between stations interpolate "
        "linearly. The cowling, sponsons and floats are separate bodies (equipment table below)."
    )
    _table(doc, _STATION_HEAD, cad_tables.station_rows(geo))
    _figure(
        doc,
        out / "cad_body_plan.png",
        "Figure 3. Body plan: all stations overlaid (front view).",
        8.0,
    )
    doc.add_heading("Equipment envelopes and fixed parts", 2)
    _table(doc, _BOX_HEAD, cad_tables.box_rows(geo))
    doc.add_paragraph(
        "y: '±a to ±b' is a part on each side between |y| = a and |y| = b. The engine row gives "
        "the cylinder axis; its x0 and x1 are the front and rear faces."
    )


def _cabin(doc: DocumentType, geo: dict[str, Any], data: dict[str, Any], out: Path) -> None:
    doc.add_heading("4  Cabin interior", 1)
    doc.add_paragraph(
        "Sixteen passenger seats in four rows of four, facing forward, with a central aisle; "
        "two crew seats side by side in the cockpit (Figure 4, next page). Seat x and y are the "
        "centre of the seat "
        "footprint; the backrest is at the aft edge. Heights are given from the cabin floor and, "
        "in brackets, as z from the datum."
    )
    _table(doc, ["Item", "Size (mm)", "Position (mm)"], cad_tables.cabin_rows(geo))
    _page(doc, landscape=True)
    _figure(
        doc,
        out / "cad_cabin.png",
        "Figure 4. Cabin interior: plan and section at a seat row, in mm.",
        25.0,
    )
    _page(doc, landscape=False)
    _door(doc, data, out)


def _door(doc: DocumentType, data: dict[str, Any], out: Path) -> None:
    doc.add_heading("Door surround at frame F4", 2)
    doc.add_paragraph(
        "The aft door cuts both side legs of main frame F4. A header over each door carries the F4 "
        "load to a new frame F4A ahead of the door and to F5 behind it; a sill closes the opening "
        "at the floor. All members are I-sections in 7050-T7451. The sizes are preliminary: they "
        "do not cover lateral buckling, joints, fatigue, crash loads or the rotor torque in the "
        "roof deck. The legs of F4A and F5 have their depth along x. Open item: the sponson top "
        f"(z = {_u(SPONSON_BOX_M[5])}) stands {_u(SPONSON_BOX_M[5] - CABIN_FLOOR_Z_M)} above the "
        "door sill, so an outside sliding panel cannot run past the sponson; the door type "
        "(plug or inside sliding, above the sponson) is not chosen yet."
    )
    _table(
        doc,
        ["Member", "No.", "Depth (mm)", "Cap (mm)", "Web (mm)", "Position (mm)"],
        cad_tables.door_rows(data),
    )
    _figure(doc, out / "door_surround.png", "Figure 5. Door surround at frame F4.")


def _gear_sponsons(doc: DocumentType, geo: dict[str, Any], data: dict[str, Any], out: Path) -> None:
    g, pack, dit = geo["gear"], data["packaging"], data["ditching"]
    doc.add_heading("5  Landing gear, sponsons, fuel cells and floats", 1)
    doc.add_paragraph(
        f"Retractable tricycle gear. Nose wheel at x = {_u(g['nose_x'])}, main wheels at "
        f"x = {_u(g['main_x'])}, track {_u(g['track'])}, wheel radius {_u(g['wheel_r'])} (axle at "
        f"z = {_u(g['wheel_r'])}). All three legs swing 90° aft about their trunnions: the main legs "
        f"(trunnion z = {_u(g['main_trunnion_z'])}) into the sponsons, the nose leg (trunnion "
        f"z = {_u(g['nose_trunnion_z'])}) into a bay under the cockpit floor. Tail bumper heel at "
        f"x = {_u(geo['bumper'][0])}, z = {_u(geo['bumper'][1])}. From front to rear each sponson "
        "holds one crash-resistant fuel cell, the stowed float pack, one gas bottle across the "
        "sponson above the gear strut and the stowed wheel (Figure 6)."
    )
    _table(doc, ["Part", "x (mm)", "y (mm)", "z (mm)"], cad_tables.sponson_rows(geo))
    (nose_l, nose_w, nose_h), (tail_l, tail_w, tail_h) = geo["sponson_taper"].values()
    doc.add_paragraph(
        "Sponson shape: a rounded rectangle, symmetric about its mid-height (no camber, so no "
        "'upside-down aerofoil' section). The section is constant except for the end tapers: over "
        f"the first {_u(nose_l)} it grows from {100 * nose_w:.0f} % width and {100 * nose_h:.0f} % "
        f"height, over the last {_u(tail_l)} it shrinks to {100 * tail_w:.0f} % width and "
        f"{100 * tail_h:.0f} % height. Do not lengthen the nose taper: it would cut into the fuel "
        "cell, which follows the taper at a constant gap."
    )
    doc.add_paragraph(
        f"Usable cell volume {pack['fuel_cell_usable_l'] / 2:.0f} L per side "
        f"({pack['fuel_cell_usable_l']:.0f} L total; the missions need {data['tank_l']:.0f} L)."
    )
    doc.add_heading("Emergency floats (deployed)", 2)
    _table(doc, ["Float", "x (mm)", "Ø (mm)", "Volume (m³)"], cad_tables.float_rows(data))
    doc.add_paragraph(
        f"Total {dit['total_m3']:.1f} m³, sized for MGW plus 25 % reserve buoyancy. Model each "
        "deployed float as a cylinder with flat ends (its length is the bay). Stowed, the nose floats sit in the "
        "nose fairing and the sponson floats between the fuel cell and the gear strut. The pack "
        "size uses the pod envelope of the CH-46 emergency flotation system (34:1, "
        "NADC-79169-60). The deployed attachment line is not fixed yet."
    )
    _page(doc, landscape=True)
    _figure(
        doc,
        out / "cad_sponson.png",
        "Figure 6. Sponson: fuel cell, float pack, gas bottle, main wheel, in mm.",
        25.0,
    )
    _page(doc, landscape=False)


def _checks(doc: DocumentType, data: dict[str, Any]) -> None:
    doc.add_heading("8  Fit and clearance checks", 1)
    doc.add_paragraph(
        "What the CAD model must keep. Each row compares the space needed with the space the "
        f"layout gives. Belly upsweep of the aft-body fairing: "
        f"{data['packaging']['belly_upsweep_deg']:.1f}° (at most 20° to avoid separation)."
    )
    _table(doc, ["Check", "Need", "Have", "Unit", "Fits"], cad_tables.check_rows(data))


def _rotors(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    mr, tr, st = geo["main_rotor"], geo["tail_rotor"], geo["stabiliser"]
    doc.add_heading("6  Main rotor", 1)
    doc.add_paragraph(
        f"{mr['blades']} blades, radius {_u(mr['radius'])}. Hub centre at x = {_u(mr['hub'][0])}, "
        f"z = {_u(mr['hub'][1])}; shaft tilted {mr['tilt_deg']:.1f}° forward. Flap/lag hinge offset "
        f"{_u(mr['hinge_offset'])}. Sections SC1095 and SC1094 R8 as in the table; between two "
        "stations with different sections loft linearly. The section coordinates (x/c, y/c) are in "
        "SC1095.csv and SC1094_R8.csv, copied from NASA/TP-2003-212265, Tables 1 and 2. Pitch axis at "
        "25 % chord; pitch shown at the hover collective (blade in the plane of the hub); sweep is "
        "the aft offset of the quarter-chord line, droop the downward tip offset."
    )
    _table(doc, _BLADE_HEAD, cad_tables.blade_rows(geo))
    _figure(doc, out / "cad_blade.png", "Figure 7. Blade planform, pitch axis and tip.")
    doc.add_heading("7  Tail rotor and empennage", 1)
    doc.add_paragraph(
        f"Tail rotor: {tr['blades']} blades, diameter {_u(2 * tr['radius'])}, chord {_u(tr['chord'])}; "
        f"hub at x = {_u(tr['hub'][0])}, y = {_u(tr['hub'][1])} (port), z = {_u(tr['hub'][2])}. "
        f"Stabiliser: leading edge x = {_u(st['x'])}, z = {_u(st['z'])}, chord {_u(st['chord'])}, "
        f"span {_u(st['span'])} (rectangular, symmetric). Fin and ventral fin outlines below "
        "(vertices in order, plane y = 0)."
    )
    _table(doc, _OUTLINE_HEAD, cad_tables.outline_rows(geo))
    _figure(doc, out / "cad_tail.png", "Figure 8. Tail surfaces and shaft with coordinates.")
    doc.add_heading("Tail drive shaft", 2)
    doc.add_paragraph(
        f"Tube Ø {_u(2 * geo['tail_shaft']['radius'])} on straight lines between the nodes below, all "
        "inside the skin. Between the cowling and the fin the centreline stays "
        f"{_u(TAIL_SHAFT_DEPTH_M)} under the boom top line; the smallest gap to the skin must be at "
        f"least {_u(TAIL_SHAFT_MIN_GAP_M)}."
    )
    _table(doc, _SHAFT_HEAD, cad_tables.shaft_rows(geo))


def _renders(doc: DocumentType, renders: Path) -> None:
    doc.add_heading("9  Reference renders", 1)
    for i, (name, caption) in enumerate(
        (
            ("team3_exterior", "exterior"),
            ("team3_cutaway", "cutaway with systems"),
            ("team3_blade", "blade and tip"),
        ),
        start=9,
    ):
        _figure(
            doc,
            renders / f"{name}.png",
            f"Figure {i}. 3D render, {caption} (labels in m, for orientation only).",
            14.0,
        )


def _csv_files(geo: dict[str, Any], out: Path) -> list[Path]:
    return [
        _write_csv(
            out / "fuselage_stations_mm.csv",
            ["x_mm", "W_mm", "z_b_mm", "z_t_mm", "corner_r_mm"],
            cad_tables.station_rows(geo),
        ),
        _write_csv(
            out / "blade_stations_mm.csv",
            ["r_R", "r_mm", "section", "chord_mm", "pitch_deg", "aft_sweep_mm", "droop_mm"],
            cad_tables.blade_rows(geo),
        ),
        _write_csv(
            out / "tail_outlines_mm.csv",
            ["surface", "vertex", "x_mm", "z_mm"],
            cad_tables.outline_rows(geo),
        ),
        _write_csv(
            out / "equipment_boxes_mm.csv",
            ["part", "x0_mm", "x1_mm", "y_mm", "z0_mm", "z1_mm"],
            cad_tables.box_rows(geo),
        ),
        _write_csv(out / "tail_shaft_mm.csv", ["node", "x_mm", "z_mm"], cad_tables.shaft_rows(geo)),
        *(Path(shutil.copy(table, out)) for table in sorted(AIRFOIL_DIR.glob("*.csv"))),
    ]


def build_cad_doc(data: dict[str, Any], renders: Path, out: Path) -> Path:
    """Render the CAD figures, write the CSV tables and the DOCX into ``out``; return the DOCX."""
    out.mkdir(parents=True, exist_ok=True)
    for fig in _FIGURES:
        fig(data, out / f"{fig.__name__.removeprefix('fig_')}.png")
    geo = geometry_dict(data)
    _csv_files(geo, out)
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    for section in doc.sections:
        section.left_margin = section.right_margin = Cm(2.0)
    _intro(doc)
    _principal(doc, data, out)
    _fuselage(doc, geo, out)
    _cabin(doc, geo, data, out)
    _gear_sponsons(doc, geo, data, out)
    _rotors(doc, geo, out)
    _checks(doc, data)
    _renders(doc, renders)
    # python-docx template omits the zoom percentage that the OOXML schema requires
    doc.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")
    path = out / "Team3_CAD_Dimensions.docx"
    doc.save(str(path))
    return path
