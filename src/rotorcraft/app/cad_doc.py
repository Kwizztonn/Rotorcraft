"""CAD hand-over document: drawings, dimensions and coordinates as DOCX plus CSV files.

Only geometry: every length is written in whole millimetres with no thousands
separator (``figures_cad_sheet.mm``), converted from SI metres only here, at the output
boundary. Every number comes from ``geometry_dict`` (the same data the renders
use) and ``review.json``, so the document follows the design when it changes.
"""

import csv
import shutil
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from docx.document import Document as DocumentType

from rotorcraft.app import (
    cad_doc_airframe,
    cad_doc_rotors,
    cad_tables,
    cad_tables_skin,
    figures_cad,
    figures_cad_tail,
)
from rotorcraft.app.cad_doc_layout import add_figure, add_table, bullets, lead, new_document
from rotorcraft.app.cad_doc_refs import DRAWINGS, RENDERS, fig, figs, tab, tabs
from rotorcraft.app.figures_cad_cabin import fig_cad_cabin
from rotorcraft.app.figures_cad_sponson import fig_cad_sponson
from rotorcraft.app.figures_door import fig_door_surround
from rotorcraft.app.geometry_export import geometry_dict
from rotorcraft.app.plotstyle import setup
from rotorcraft.io.airfoils import AIRFOIL_DIR

__all__ = ["build_cad_doc"]

_Rows = Sequence[Sequence[str]]
# drawing functions in the order of DRAWINGS
_FIGURES: tuple[Callable[[dict[str, Any], Path], Path], ...] = (
    figures_cad.fig_cad_body_plan,
    figures_cad.fig_cad_side,
    figures_cad.fig_cad_plan,
    fig_cad_cabin,
    fig_door_surround,
    fig_cad_sponson,
    figures_cad_tail.fig_cad_blade,
    figures_cad_tail.fig_cad_tail,
)


def _write_csv(path: Path, header: Sequence[str], rows: _Rows) -> Path:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def _steps() -> list[list[str]]:
    """Suggested drawing order: step, parts, where the numbers are, CSV file."""
    return [
        [str(i), part, where, file]
        for i, (part, where, file) in enumerate(
            (
                (
                    "Datum planes, fuselage body",
                    f"{tab('stations')}, {figs('cad_body_plan', 'to', 'cad_plan')}",
                    "fuselage_stations_mm.csv",
                ),
                (
                    "Cowling, sponsons, engines, gearbox, baggage bay",
                    f"{tabs('boxes', 'and', 'cowling')}, {tab('sponson_skin')}, "
                    f"{figs('cad_side', 'and', 'cad_plan')}",
                    "equipment_boxes_mm.csv, cowling_sections_mm.csv, sponson_sections_mm.csv",
                ),
                (
                    "Main frames, door openings, door surround",
                    f"{tabs('frames', 'and', 'door')}, {fig('door_surround')}",
                    "-",
                ),
                (
                    "Cabin floor, seats, instrument panel",
                    f"{tab('cabin')}, {fig('cad_cabin')}",
                    "-",
                ),
                (
                    "Landing gear, fuel cells, float packs, gas bottles",
                    f"{tabs('gear', 'to', 'floats')}, {fig('cad_sponson')}",
                    "-",
                ),
                (
                    "Mast, hub, main-rotor blades",
                    f"{tabs('mast', 'and', 'blade')}, {fig('cad_blade')}",
                    "blade_stations_mm.csv, SC1095.csv, SC1094_R8.csv",
                ),
                (
                    "Fins, stabiliser, tail rotor, tail drive shaft",
                    f"{tabs('tail', 'to', 'shaft')}, {fig('cad_tail')}",
                    "tail_outlines_mm.csv, tail_shaft_mm.csv",
                ),
                ("Check the fits; close the open items", tabs("checks", "and", "missing"), "-"),
            ),
            1,
        )
    ]  # fmt: skip


def _intro(doc: DocumentType, design: str) -> None:
    doc.add_heading(f"Team 3 offshore helicopter: CAD dimensions, {design}", 0)
    doc.add_paragraph(
        "This document gives the dimensions, positions and drawings that you need to model the "
        "aircraft in CAD. It holds geometry only. The CSV files in the same folder hold the "
        "coordinate tables for import. The drawings are in the same folder as PNG and PDF "
        "files."
    )
    doc.add_heading("1  Datum, units and how to read the numbers", 1)
    bullets(
        doc,
        (
            "Origin: the nose tip, on the static ground line. The aircraft stands level on its "
            "wheels.",
            "x is positive aft, y is positive to starboard (right), z is positive up. "
            "Negative y is port (left).",
            "Every length is in whole millimetres (mm) with no thousands separator. "
            "Every angle is in degrees.",
            "The aircraft is symmetric about the plane y = 0. Only the tail rotor is not: it sits "
            "on the port side.",
            "Each caption gives the print scale. Take dimensions from the tables, do not measure "
            "the paper.",
            "LE is a leading edge, TE a trailing edge, MGB the main gearbox.",
            "This is concept geometry. Fillets and fairings are free where no value is given.",
        ),
    )
    add_table(
        doc,
        f"{tab('reading')}. How to read the numbers",
        (("Written", 28, "l"), ("Means", 142, "l")),
        cad_tables.READING,
    )
    add_table(
        doc,
        f"{tab('steps')}. Suggested drawing order and where to find the numbers",
        (("Step", 12, "r"), ("Draw", 58, "l"), ("Numbers", 48, "l"), ("File to import", 52, "l")),
        _steps(),
    )


def _renders(doc: DocumentType, renders: Path) -> None:
    doc.add_heading("10  Reference renders", 1)
    lead(doc, "These pictures only show the arrangement. Their labels are in metres (m).")
    for name, caption in RENDERS.items():
        add_figure(doc, renders / f"{name}.png", f"{fig(name)}. {caption}.", width_mm=150.0)


def _csv_files(geo: dict[str, Any], out: Path) -> list[Path]:
    return [
        _write_csv(
            out / "fuselage_stations_mm.csv",
            ["x_mm", "W_mm", "z_b_mm", "z_t_mm", "corner_r_mm"],
            cad_tables_skin.loft_rows(),
        ),
        _write_csv(
            out / "cowling_sections_mm.csv",
            ["x_mm", "W_mm", "z_b_mm", "z_t_mm"],
            cad_tables_skin.cowling_rows(),
        ),
        _write_csv(
            out / "sponson_sections_mm.csv",
            ["x_mm", "y_in_mm", "y_out_mm", "z_b_mm", "z_t_mm", "corner_r_mm"],
            cad_tables_skin.sponson_skin_rows(),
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


def build_cad_doc(data: dict[str, Any], renders: Path, out: Path, design: str = "Rev. 4.0") -> Path:
    """Render the CAD figures, write the CSV tables and the DOCX into ``out``; return the DOCX.

    ``design`` is the name of the design in the title.
    """
    setup()
    out.mkdir(parents=True, exist_ok=True)
    for draw, name in zip(_FIGURES, DRAWINGS, strict=True):
        draw(data, out / f"{name}.png")
    geo = geometry_dict(data)
    _csv_files(geo, out)
    doc = new_document("Team 3 CAD dimensions", "All lengths in mm unless a unit is given")
    _intro(doc, design)
    cad_doc_airframe.principal(doc, data)
    cad_doc_airframe.fuselage(doc, geo, out)
    cad_doc_airframe.cabin(doc, geo, data, out)
    cad_doc_airframe.gear_sponsons(doc, geo, data, out)
    cad_doc_rotors.main_rotor(doc, geo, out)
    cad_doc_rotors.tail(doc, geo, out)
    cad_doc_rotors.checks(doc, data)
    cad_doc_rotors.missing(doc, geo)
    _renders(doc, renders)
    path = out / "Team3_CAD_Dimensions.docx"
    doc.save(str(path))
    return path
