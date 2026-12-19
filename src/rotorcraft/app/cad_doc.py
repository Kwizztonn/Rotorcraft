"""CAD hand-over document: drawings, dimensions and coordinates as DOCX plus CSV files.

Only geometry: every length is written in whole millimetres with no thousands
separator (``figures_cad.mm``), converted from SI metres only here, at the output
boundary. Every number comes from ``geometry_dict`` (the same data the renders
use) and ``review.json``, so the document follows the design when it changes.
"""

import csv
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocumentType
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from rotorcraft.app import cad_tables, figures_cad
from rotorcraft.app.figures_cad import mm as _mm
from rotorcraft.app.figures_cad_cabin import fig_cad_cabin
from rotorcraft.app.figures_cad_sponson import fig_cad_sponson
from rotorcraft.app.geometry_export import geometry_dict
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    MAIN_GEAR_TRUNNION_Z_M,
    SEAT_BACK_HEIGHT_M,
    SEAT_CUSHION_HEIGHT_M,
    SECTION_CORNER_RATIO,
)

__all__ = ["build_cad_doc"]

_Rows = Sequence[Sequence[str]]
_FIGURES: tuple[Callable[[dict[str, Any], Path], Path], ...] = (
    figures_cad.fig_cad_side,
    figures_cad.fig_cad_plan,
    figures_cad.fig_cad_body_plan,
    fig_cad_cabin,
    fig_cad_sponson,
    figures_cad.fig_cad_tail,
    figures_cad.fig_cad_blade,
)
_STATION_HEAD = ("x (mm)", "W (mm)", "z_b (mm)", "z_t (mm)", "corner r (mm)")
_BOX_HEAD = ("Part", "x0 (mm)", "x1 (mm)", "y (mm)", "z0 (mm)", "z1 (mm)")
_BLADE_HEAD = ("r/R (-)", "r (mm)", "chord (mm)", "pitch (deg)", "aft sweep (mm)", "droop (mm)")
_OUTLINE_HEAD = ("Surface", "Vertex", "x (mm)", "z (mm)")
_READING = (
    ("6850", "6850 mm = 685 cm = 6.85 m (six thousand eight hundred fifty millimetres)"),
    ("17300", "17300 mm = 17.3 m: no thousands separator is ever used"),
    ("520", "520 mm = 52 cm = 0.52 m"),
    ("±480", "480 mm to each side of the centreline: y = +480 (starboard) and y = −480 (port)"),
    ("4.5°", "angles are in degrees; a point is the decimal mark (4.5 = four and a half)"),
    ("0.930 (r/R)", "a ratio with no unit, here 93.0 % of the rotor radius"),
)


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
    for row in table.rows:
        for cell in row.cells:
            for par in cell.paragraphs:
                par.runs[0].font.size = Pt(9)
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
    _table(doc, ["Written", "Means"], _READING)


def _principal(doc: DocumentType, data: dict[str, Any], out: Path) -> None:
    dims = data["dimensions"]
    doc.add_heading("2  Principal dimensions", 1)
    names = {
        "length_rotors_turning_m": "Length, rotors turning (D-value)",
        "fuselage_length_m": "Fuselage length",
        "main_rotor_diameter_m": "Main rotor diameter",
        "tail_rotor_diameter_m": "Tail rotor diameter",
        "fuselage_width_m": "Fuselage width",
        "sponson_span_m": "Width over sponsons",
        "hub_height_m": "Main rotor hub height",
        "tail_rotor_top_m": "Height to tail rotor tip",
        "wheelbase_m": "Wheelbase",
        "track_m": "Main gear track",
        "tail_arm_m": "Main to tail rotor hub",
    }
    _table(
        doc, ["Dimension", "Value (mm)"], [[label, _mm(dims[key])] for key, label in names.items()]
    )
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


def _cabin(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    cab, seats, crew = geo["cabin"], geo["seats"], geo["crew"]
    floor, rows, cols = cab["floor_z"], seats["rows"], seats["columns"]
    inner = min(abs(y) for y in cols) - 0.5 * seats["width"]
    doc.add_heading("4  Cabin interior", 1)
    doc.add_paragraph(
        "Sixteen passenger seats in four rows of four, facing forward, with a central aisle; "
        "two crew seats side by side in the cockpit (Figure 4, next page). Seat x and y are the "
        "centre of the seat "
        "footprint; the backrest is at the aft edge. Heights are given from the cabin floor and, "
        "in brackets, as z from the datum."
    )
    items = [
        [
            "Cabin inside length",
            f"{_mm(cab['x'][1] - cab['x'][0])}",
            f"x {_mm(cab['x'][0])} to {_mm(cab['x'][1])}",
        ],
        ["Cabin inside width", f"{_mm(cab['width'])}", f"y ±{_mm(0.5 * cab['width'])}"],
        [
            "Cabin inside height",
            f"{_mm(cab['height'])}",
            f"floor z {_mm(floor)}, ceiling z {_mm(floor + cab['height'])}",
        ],
        [
            "Sliding door, each side",
            f"{_mm(CABIN_DOOR_M[1] - CABIN_DOOR_M[0])} wide, {_mm(CABIN_DOOR_M[2])} high",
            f"x {_mm(CABIN_DOOR_M[0])} to {_mm(CABIN_DOOR_M[1])}, from the floor",
        ],
        ["Passenger seat rows", "4", "x " + ", ".join(_mm(x) for x in rows)],
        ["Seat pitch", _mm(rows[1] - rows[0]), "row to row"],
        ["Seat columns", "4", "y " + ", ".join(_mm(y) for y in cols)],
        [
            "Seat footprint",
            f"{_mm(seats['width'])} wide × {_mm(seats['depth'])} deep",
            "every passenger and crew seat",
        ],
        [
            "Seat cushion top",
            f"floor + {_mm(SEAT_CUSHION_HEIGHT_M)}",
            f"z {_mm(floor + SEAT_CUSHION_HEIGHT_M)}",
        ],
        [
            "Headrest top",
            f"floor + {_mm(SEAT_BACK_HEIGHT_M)}",
            f"z {_mm(floor + SEAT_BACK_HEIGHT_M)}",
        ],
        ["Aisle (clear)", _mm(2 * inner), f"y −{_mm(inner)} to +{_mm(inner)}"],
        [
            "Crew seats",
            "2",
            f"x {_mm(crew['x'])}, y ±{_mm(crew['y'])}, seat reference z {_mm(crew['z'])}",
        ],
        ["Instrument panel", "-", f"x {_mm(geo['panel_x'])}"],
    ]
    _table(doc, ["Item", "Size (mm)", "Position (mm)"], items)
    _page(doc, landscape=True)
    _figure(
        doc,
        out / "cad_cabin.png",
        "Figure 4. Cabin interior: plan and section at a seat row, in mm.",
        25.0,
    )
    _page(doc, landscape=False)


def _gear_sponsons(doc: DocumentType, geo: dict[str, Any], data: dict[str, Any], out: Path) -> None:
    g, pack, dit = geo["gear"], data["packaging"], data["ditching"]
    doc.add_heading("5  Landing gear, sponsons, fuel cells and floats", 1)
    doc.add_paragraph(
        f"Retractable tricycle gear. Nose wheel at x = {_u(g['nose_x'])}, main wheels at "
        f"x = {_u(g['main_x'])}, track {_u(g['track'])}, wheel radius {_u(g['wheel_r'])} (axle at "
        f"z = {_u(g['wheel_r'])}). Each main leg pivots at the trunnion z = "
        f"{_u(MAIN_GEAR_TRUNNION_Z_M)} and retracts aft into the sponson. Tail bumper heel at "
        f"x = {_u(geo['bumper'][0])}, z = {_u(geo['bumper'][1])}. The fuel sits in one crash-"
        "resistant cell per sponson, ahead of the stowed wheel (Figure 5)."
    )
    _table(doc, ["Part", "x (mm)", "y (mm)", "z (mm)"], cad_tables.sponson_rows(geo, data))
    doc.add_paragraph(
        f"Usable cell volume {pack['fuel_cell_usable_l'] / 2:.0f} L per side "
        f"({pack['fuel_cell_usable_l']:.0f} L total; the missions need {data['tank_l']:.0f} L)."
    )
    doc.add_heading("Emergency floats (deployed)", 2)
    _table(doc, ["Float", "x (mm)", "Ø (mm)", "Volume (m³)"], cad_tables.float_rows(data))
    doc.add_paragraph(
        f"Total {dit['total_m3']:.1f} m³, sized for MGW plus 25 % reserve buoyancy. Model each "
        "float as a cylinder with hemispherical ends packed in the nose fairing or the sponson "
        "bottom; the deployed attachment line is not fixed yet."
    )
    _page(doc, landscape=True)
    _figure(
        doc, out / "cad_sponson.png", "Figure 5. Sponson: fuel cell and main wheel, in mm.", 25.0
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
        f"{_u(mr['hinge_offset'])}. Section SC1095, t/c {100 * mr['thickness']:.1f} %. Pitch axis at "
        "25 % chord; pitch shown at the hover collective (blade in the plane of the hub); sweep is "
        "the aft offset of the quarter-chord line, droop the downward tip offset."
    )
    _table(doc, _BLADE_HEAD, cad_tables.blade_rows(geo))
    _figure(doc, out / "cad_blade.png", "Figure 6. Blade planform, pitch axis and tip.")
    doc.add_heading("7  Tail rotor and empennage", 1)
    doc.add_paragraph(
        f"Tail rotor: {tr['blades']} blades, diameter {_u(2 * tr['radius'])}, chord {_u(tr['chord'])}; "
        f"hub at x = {_u(tr['hub'][0])}, y = {_u(tr['hub'][1])} (port), z = {_u(tr['hub'][2])}. "
        f"Stabiliser: leading edge x = {_u(st['x'])}, z = {_u(st['z'])}, chord {_u(st['chord'])}, "
        f"span {_u(st['span'])} (rectangular, symmetric). Fin and ventral fin outlines below "
        "(vertices in order, plane y = 0)."
    )
    _table(doc, _OUTLINE_HEAD, cad_tables.outline_rows(geo))
    _figure(doc, out / "cad_tail.png", "Figure 7. Tail surfaces with vertex coordinates.")


def _renders(doc: DocumentType, renders: Path) -> None:
    doc.add_heading("9  Reference renders", 1)
    for i, (name, caption) in enumerate(
        (
            ("team3_exterior", "exterior"),
            ("team3_cutaway", "cutaway with systems"),
            ("team3_blade", "blade and tip"),
        ),
        start=8,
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
            ["r_R", "r_mm", "chord_mm", "pitch_deg", "aft_sweep_mm", "droop_mm"],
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
    _cabin(doc, geo, out)
    _gear_sponsons(doc, geo, data, out)
    _rotors(doc, geo, out)
    _checks(doc, data)
    _renders(doc, renders)
    path = out / "Team3_CAD_Dimensions.docx"
    doc.save(str(path))
    return path
