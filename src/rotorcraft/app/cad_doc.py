"""CAD hand-over document: dimensions, coordinates and mass pictures as DOCX plus CSV files.

Lengths are converted from SI metres to millimetres only here, at the output
boundary (``common.units.m_to_mm``). Every number comes from ``geometry_dict``
(the same data the renders use) and ``review.json``, so the document stays in
step with the weight model when the design changes.
"""

import csv
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocumentType
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from rotorcraft.app import figures_cad, figures_mass_cad
from rotorcraft.app.cad_mass import zone_masses
from rotorcraft.app.geometry_export import geometry_dict
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    MASS_ZONES_M,
    SECTION_CORNER_RATIO,
    STRUCTURE_FRAMES_M,
)
from rotorcraft.common.units import m_to_mm

__all__ = ["build_cad_doc"]

_Rows = Sequence[Sequence[str]]
_FIGURES: tuple[Callable[[dict[str, Any], Path], Path], ...] = (
    figures_cad.fig_cad_side,
    figures_cad.fig_cad_plan,
    figures_cad.fig_cad_body_plan,
    figures_cad.fig_cad_tail,
    figures_cad.fig_cad_blade,
    figures_mass_cad.fig_mass_allocation,
    figures_mass_cad.fig_structure,
    figures_mass_cad.fig_mass_zones,
)


def _mm(length_m: float) -> str:
    return f"{m_to_mm(length_m):,.0f}"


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


def _write_csv(path: Path, header: Sequence[str], rows: _Rows) -> Path:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def _station_rows(geo: dict[str, Any]) -> list[list[str]]:
    rows = []
    for s in geo["fuselage"]:
        a, b = s["hw"], 0.5 * (s["zt"] - s["zb"])
        rows.append(
            [
                _mm(s["x"]),
                _mm(2 * a),
                _mm(s["zb"]),
                _mm(s["zt"]),
                _mm(SECTION_CORNER_RATIO * min(a, b)),
            ]
        )
    return rows


def _box_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Equipment envelopes: name, x0, x1, y range, z0, z1 (mm)."""
    sx0, sx1, syi, syo, sz0, sz1 = geo["sponson"]
    cx0, cx1, chw, czr, czt = geo["cowling"]
    bx0, bx1, bhw, bz0, bz1 = geo["baggage"]
    tx0, tx1, tyi, tyo, tz0, tz1 = geo["fuel_tank"]
    mx0, mx1, mz0, mz1 = geo["mgb"]
    e, cab = geo["engine"], geo["cabin"]
    er = 0.5 * e["d"]
    return [
        [
            "Sponson (each side)",
            _mm(sx0),
            _mm(sx1),
            f"±{_mm(syi)} to ±{_mm(syo)}",
            _mm(sz0),
            _mm(sz1),
        ],
        ["Engine/MGB cowling", _mm(cx0), _mm(cx1), f"±{_mm(chw)}", _mm(czr), _mm(czt)],
        [
            "Cabin (inside)",
            _mm(cab["x"][0]),
            _mm(cab["x"][1]),
            f"±{_mm(0.5 * cab['width'])}",
            _mm(cab["floor_z"]),
            _mm(cab["floor_z"] + cab["height"]),
        ],
        [
            "Cabin door (each side)",
            _mm(CABIN_DOOR_M[0]),
            _mm(CABIN_DOOR_M[1]),
            "skin",
            _mm(cab["floor_z"]),
            _mm(cab["floor_z"] + CABIN_DOOR_M[2]),
        ],
        ["Baggage bay", _mm(bx0), _mm(bx1), f"±{_mm(bhw)}", _mm(bz0), _mm(bz1)],
        [
            "Fuel tank (each side)",
            _mm(tx0),
            _mm(tx1),
            f"±{_mm(tyi)} to ±{_mm(tyo)}",
            _mm(tz0),
            _mm(tz1),
        ],
        [
            "Engine (each, Ø " + _mm(e["d"]) + ")",
            _mm(e["x"][0]),
            _mm(e["x"][1]),
            f"axis ±{_mm(e['y'])}",
            _mm(e["z"] - er),
            _mm(e["z"] + er),
        ],
        ["Main gearbox", _mm(mx0), _mm(mx1), "centred", _mm(mz0), _mm(mz1)],
        [
            "Nose float (stowed, each side)",
            _mm(geo["nose_float_x"][0]),
            _mm(geo["nose_float_x"][1]),
            "nose fairing",
            "-",
            "-",
        ],
    ]


def _blade_rows(geo: dict[str, Any]) -> list[list[str]]:
    return [
        [
            f"{s['r'] / geo['main_rotor']['radius']:.3f}",
            _mm(s["r"]),
            _mm(s["chord"]),
            f"{s['pitch_deg']:.2f}",
            _mm(s["sweep_m"]),
            _mm(s["droop_m"]),
        ]
        for s in geo["main_rotor"]["stations"]
    ]


def _outline_rows(geo: dict[str, Any]) -> list[list[str]]:
    rows = [["fin", str(i), _mm(x), _mm(z)] for i, (x, z) in enumerate(geo["fin"], 1)]
    rows += [
        ["ventral fin", str(i), _mm(x), _mm(z)] for i, (x, z) in enumerate(geo["ventral_fin"], 1)
    ]
    return rows


def _intro(doc: DocumentType, data: dict[str, Any]) -> None:
    doc.add_heading("Team 3 offshore helicopter: CAD dimensions", 0)
    doc.add_paragraph(
        f"Rev3.4 design, MGW {data['mgw_kg']:,.0f} kg. This document gives every dimension needed "
        "to model the aircraft in CAD, with the mass and structure pictures that go with it. "
        "The same numbers drive the weight model and the 3D renders; the CSV files next to this "
        "document hold the coordinate tables for import, and the full-resolution PNG drawings sit "
        "in the same folder for zooming in."
    )
    doc.add_heading("1  Datum and conventions", 1)
    for text in (
        "Origin at the nose tip on the static ground line (aircraft on its wheels, level).",
        "x positive aft, y positive to starboard (right), z positive up. All lengths in mm, "
        "angles in degrees.",
        "The aircraft is symmetric about y = 0 except the tail rotor, which sits to port.",
        "Concept geometry: model to the values given; fillets and fairings are free where not stated.",
    ):
        doc.add_paragraph(text, style="List Bullet")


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
    _table(doc, ["Dimension", "mm"], [[label, _mm(dims[key])] for key, label in names.items()])
    _figure(
        doc, out / "cad_side.png", "Figure 1. Side view with ordinate dimensions from the datum."
    )
    _figure(doc, out / "cad_plan.png", "Figure 2. Plan and front views.")


def _fuselage(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    doc.add_heading("3  Fuselage", 1)
    doc.add_paragraph(
        "Loft the body through the stations below. Each section is a rounded rectangle: full "
        "width W, bottom z_b, top z_t, corner radius r = "
        f"{SECTION_CORNER_RATIO:.2f} × min(W/2, (z_t − z_b)/2). Between stations interpolate "
        "linearly. The cowling, sponsons and floats are separate bodies (equipment table below)."
    )
    _table(doc, ["x", "W", "z_b", "z_t", "corner r"], _station_rows(geo))
    _figure(
        doc,
        out / "cad_body_plan.png",
        "Figure 3. Body plan: all stations overlaid (front view).",
        8.0,
    )
    doc.add_heading("Equipment envelopes and fixed parts", 2)
    _table(doc, ["Part", "x0", "x1", "y", "z0", "z1"], _box_rows(geo))
    seats, crew = geo["seats"], geo["crew"]
    doc.add_paragraph(
        f"Passenger seats: rows at x = {', '.join(_mm(x) for x in seats['rows'])}; columns at "
        f"y = {', '.join(_mm(y) for y in seats['columns'])}; seat {_mm(seats['width'])} wide, "
        f"{_mm(seats['depth'])} deep. Pilot and copilot at x = {_mm(crew['x'])}, "
        f"y = ±{_mm(crew['y'])}, z = {_mm(crew['z'])}; instrument panel at x = {_mm(geo['panel_x'])}."
    )


def _gear_and_rotors(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    g, mr, tr, st = geo["gear"], geo["main_rotor"], geo["tail_rotor"], geo["stabiliser"]
    doc.add_heading("4  Landing gear and tail bumper", 1)
    doc.add_paragraph(
        f"Tricycle gear. Nose wheel at x = {_mm(g['nose_x'])}, main wheels at x = {_mm(g['main_x'])}, "
        f"track {_mm(g['track'])}, wheel radius {_mm(g['wheel_r'])} (wheel axle at z = "
        f"{_mm(g['wheel_r'])}). Tail bumper heel at x = {_mm(geo['bumper'][0])}, z = {_mm(geo['bumper'][1])}."
    )
    doc.add_heading("5  Main rotor", 1)
    doc.add_paragraph(
        f"{mr['blades']} blades, radius {_mm(mr['radius'])}. Hub centre at x = {_mm(mr['hub'][0])}, "
        f"z = {_mm(mr['hub'][1])}; shaft tilted {mr['tilt_deg']:.1f}° forward. Flap/lag hinge offset "
        f"{_mm(mr['hinge_offset'])}. Section SC1095, t/c {100 * mr['thickness']:.1f} %. Pitch axis at "
        "25 % chord; pitch shown at the hover collective (blade in the plane of the hub); sweep is "
        "the aft offset of the quarter-chord line, droop the downward tip offset."
    )
    _table(doc, ["r/R", "r", "chord", "pitch (°)", "aft sweep", "droop"], _blade_rows(geo))
    _figure(doc, out / "cad_blade.png", "Figure 4. Blade planform, pitch axis and tip.")
    doc.add_heading("6  Tail rotor and empennage", 1)
    doc.add_paragraph(
        f"Tail rotor: {tr['blades']} blades, diameter {_mm(2 * tr['radius'])}, chord {_mm(tr['chord'])}; "
        f"hub at x = {_mm(tr['hub'][0])}, y = {_mm(tr['hub'][1])} (port), z = {_mm(tr['hub'][2])}. "
        f"Stabiliser: leading edge x = {_mm(st['x'])}, z = {_mm(st['z'])}, chord {_mm(st['chord'])}, "
        f"span {_mm(st['span'])} (rectangular, symmetric). Fin and ventral fin outlines below "
        "(vertices in order, plane y = 0)."
    )
    _table(doc, ["Surface", "Vertex", "x", "z"], _outline_rows(geo))
    _figure(doc, out / "cad_tail.png", "Figure 5. Tail surfaces with vertex coordinates.")


def _renders(doc: DocumentType, renders: Path) -> None:
    doc.add_heading("7  Reference renders", 1)
    for i, (name, caption) in enumerate(
        (
            ("team3_exterior", "exterior"),
            ("team3_cutaway", "cutaway with systems"),
            ("team3_blade", "blade and tip"),
        ),
        start=6,
    ):
        _figure(doc, renders / f"{name}.png", f"Figure {i}. 3D render, {caption}.", 14.0)


def _mass_pages(doc: DocumentType, data: dict[str, Any], out: Path) -> None:
    doc.add_heading("8  Mass allocation", 1)
    cats = figures_mass_cad.mgw_categories(data)
    total = sum(kg for *_, kg in cats)
    _figure(doc, out / "mass_allocation.png", "Figure 9. M1 take-off mass by subsystem.")
    _table(
        doc,
        ["Subsystem", "kg", "%"],
        [[label, f"{kg:,.1f}", f"{100 * kg / total:.1f}"] for label, _, kg in cats],
    )
    doc.add_heading("9  Structural concept", 1)
    doc.add_paragraph(
        "Frames sit where a concentrated load enters the shell. This is a layout concept for the "
        "CAD model; member sizes are not computed."
    )
    _figure(doc, out / "structure.png", "Figure 10. Concept primary structure.")
    _table(
        doc,
        ["Frame", "x", "Load introduced"],
        [[f"F{i}", _mm(x), what] for i, (x, what) in enumerate(STRUCTURE_FRAMES_M, 1)],
    )
    items = data["mass"]["items"]
    parts = (
        ("Body shell and frames", "body"),
        ("Crashworthiness allowance", "body_crash"),
        ("Horizontal stabiliser", "horizontal_tail"),
        ("Fin", "vertical_tail"),
        ("Engine cowling", "cowling"),
    )
    _table(doc, ["Structural item", "kg"], [[n, f"{items[k]:,.1f}"] for n, k in parts])
    doc.add_heading("10  Mass by zone", 1)
    zones, cg_zone, cg_model = zone_masses(data)
    _figure(
        doc, out / "mass_zones.png", "Figure 11. The aircraft cut into zones with their masses."
    )
    rows = [
        [
            z.name,
            f"{_mm(z.x_range_m[0])}-{_mm(z.x_range_m[1])}"
            if z.name != zones[-1].name
            else "above the cabin",
            f"{z.empty_kg:,.0f}",
            f"{z.useful_kg:,.0f}",
        ]
        for z in zones
    ]
    _table(doc, ["Zone", "x range", "Empty kg", "Useful load kg"], rows)
    doc.add_paragraph(
        f"The body shell mass is spread over the zones by skin area, so the zone picture puts the "
        f"aircraft CG at x = {_mm(cg_zone)} mm against {_mm(cg_model)} mm in the weight model; the "
        "difference comes only from that spread. Zone boundaries: "
        + ", ".join(f"{n} {_mm(a)}-{_mm(b)}" for n, a, b in MASS_ZONES_M)
        + "."
    )


def _csv_files(geo: dict[str, Any], out: Path) -> list[Path]:
    return [
        _write_csv(
            out / "fuselage_stations_mm.csv",
            ["x", "W", "z_b", "z_t", "corner_r"],
            _station_rows(geo),
        ),
        _write_csv(
            out / "blade_stations_mm.csv",
            ["r_R", "r", "chord", "pitch_deg", "aft_sweep", "droop"],
            _blade_rows(geo),
        ),
        _write_csv(
            out / "tail_outlines_mm.csv", ["surface", "vertex", "x", "z"], _outline_rows(geo)
        ),
        _write_csv(
            out / "equipment_boxes_mm.csv", ["part", "x0", "x1", "y", "z0", "z1"], _box_rows(geo)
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
    _intro(doc, data)
    _principal(doc, data, out)
    _fuselage(doc, geo, out)
    _gear_and_rotors(doc, geo, out)
    _renders(doc, renders)
    _mass_pages(doc, data, out)
    path = out / "Team3_CAD_Dimensions.docx"
    doc.save(str(path))
    return path
