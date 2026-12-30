"""Rotor, tail, fit-check and open-item sections of the CAD hand-over document."""

from pathlib import Path
from typing import Any

from docx.document import Document as DocumentType

from rotorcraft.app import cad_tables, cad_tables_parts, figures_cad_tail
from rotorcraft.app.cad_doc_layout import (
    add_figure,
    add_table,
    lead,
)
from rotorcraft.app.cad_doc_refs import (
    at,
    drawing,
    fig,
    tab,
    u,
)
from rotorcraft.common.constants import (
    TAIL_GEARBOX_FORWARD_M,
    TAIL_SHAFT_MIN_GAP_M,
)

__all__ = ["checks", "main_rotor", "missing", "tail"]


def main_rotor(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    """Section 6: mast, hub and main-rotor blade."""
    three = (("Item", 40, "l"), ("Size (mm)", 52, "l"), ("Position (mm)", 78, "l"))
    doc.add_heading("6  Mast, hub and main rotor", 1)
    add_table(doc, f"{tab('mast')}. Mast and hub", three, cad_tables_parts.mast_rows(geo))
    lead(
        doc,
        f"{tab('blade')} gives the blade stations; loft linearly between them. The section "
        "coordinates (x/c and y/c, with c the chord) are in SC1095.csv and SC1094_R8.csv, copied "
        "from NASA/TP-2003-212265, Tables 1 and 2. The pitch axis is at 25 % of the chord. The "
        "pitch is measured from the plane of the hub and holds for hover; positive is nose up. "
        f"The twist in {fig('cad_blade')} is the pitch minus the pitch at r/R 0.750. "
        "Aft sweep is the offset of the 25 % chord line behind the pitch axis. Droop is the "
        "offset of the tip below the blade.",
    )
    add_table(
        doc,
        f"{tab('blade')}. Main-rotor blade stations",
        (
            ("r/R (-)", 18, "r"),
            ("r (mm)", 20, "r"),
            ("Section", 28, "l"),
            ("Chord (mm)", 24, "r"),
            ("Pitch (deg)", 24, "r"),
            ("Aft sweep (mm)", 30, "r"),
            ("Droop (mm)", 24, "r"),
        ),
        cad_tables.blade_rows(geo),
    )
    add_figure(
        doc,
        *drawing(
            out,
            "cad_blade",
            f"Main-rotor blade: planform, {at(figures_cad_tail.BLADE_SCALE)}, twist, and tip "
            f"at 1:{figures_cad_tail.TIP_SCALE}.",
        ),
    )


def tail(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    """Section 7: tail rotor, tail surfaces and tail drive shaft."""
    doc.add_heading("7  Tail rotor, tail surfaces and tail drive shaft", 1)
    add_table(
        doc,
        f"{tab('tail')}. Tail rotor and stabiliser",
        (("Item", 40, "l"), ("Size (mm)", 52, "l"), ("Position (mm)", 78, "l")),
        cad_tables_parts.tail_rows(geo),
    )
    add_table(
        doc,
        f"{tab('outline')}. Corner points of the fins in the plane y = 0, in order",
        (("Surface", 34, "l"), ("Point", 16, "r"), ("x (mm)", 22, "r"), ("z (mm)", 22, "r")),
        cad_tables.outline_rows(geo),
    )
    add_figure(
        doc,
        *drawing(
            out,
            "cad_tail",
            f"Tail surfaces, {at(figures_cad_tail.TAIL_SCALE)}, and tail drive shaft at "
            f"1:{figures_cad_tail.SHAFT_SCALE}.",
        ),
    )
    roof = cad_tables_parts.shaft_roof_mm(geo)
    (least, most), front, aft = roof["depth"], roof["cowling"], roof["fin"]
    lead(
        doc,
        f"Tail drive shaft: a tube of Ø {u(2 * geo['tail_shaft']['radius'])}, straight between "
        f"the points of {tab('shaft')}, in the plane y = 0. Between the cowling and the fin its "
        f"axis stays {least:.0f} to {most:.0f} mm under the top line of the boom. Along the boom "
        f"the gap between the tube and the skin must be at least {u(TAIL_SHAFT_MIN_GAP_M)}. Under "
        f"the cowling (x {front[0]:.0f} to {front[1]:.0f}) and in the fin root (x {aft[0]:.0f} to "
        f"{aft[1]:.0f}) the tube passes through the body roof; leave an opening there. The "
        f"shaft ends at the input flange of the tail gearbox, {u(TAIL_GEARBOX_FORWARD_M)} ahead "
        "of the tail-rotor hub.",
    )
    add_table(
        doc,
        f"{tab('shaft')}. Axis of the tail drive shaft",
        (("Point", 52, "l"), ("x (mm)", 22, "r"), ("z (mm)", 22, "r")),
        cad_tables.shaft_rows(geo),
    )


def checks(doc: DocumentType, data: dict[str, Any]) -> None:
    """Section 8: fit and clearance checks."""
    doc.add_heading("8  Fit and clearance checks", 1)
    lead(
        doc,
        "The CAD model must keep these fits. 'Need' is the space or position that a part "
        "requires, 'Have' is what the layout gives. The belly of the aft body rises at "
        f"{data['packaging']['belly_upsweep_deg']:.1f}°; keep it at 20° or less to avoid "
        "flow separation.",
    )
    add_table(
        doc,
        f"{tab('checks')}. Fits and clearances",
        (
            ("Check", 88, "l"),
            ("Need", 20, "r"),
            ("Have", 20, "r"),
            ("Unit", 16, "l"),
            ("Fits", 16, "l"),
        ),
        cad_tables.check_rows(data),
    )


def missing(doc: DocumentType, geo: dict[str, Any]) -> None:
    """Section 9: open items with a starting value where one exists."""
    doc.add_heading("9  Not defined yet: choose freely or ask", 1)
    lead(
        doc,
        "The design does not fix these shapes. A starting value is what the 3-D render model "
        "uses. It is a drawing choice, not a calculated size. 'Ask' means that no value exists; "
        "agree it with the team before you model the part.",
    )
    add_table(
        doc,
        f"{tab('missing')}. Open items",
        (("Item", 42, "l"), ("Open", 42, "l"), ("Starting value (mm)", 86, "l")),
        cad_tables_parts.missing_rows(geo),
    )
