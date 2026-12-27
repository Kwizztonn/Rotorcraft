"""Airframe sections of the CAD hand-over document: fuselage, cabin, door, gear and sponsons."""

from pathlib import Path
from typing import Any

from docx.document import Document as DocumentType

from rotorcraft.app import cad_tables, cad_tables_parts, cad_tables_skin, figures_cad
from rotorcraft.app.cad_doc_layout import (
    add_figure,
    add_table,
    bullets,
    drawing_page,
    lead,
    start_page,
)
from rotorcraft.app.cad_doc_refs import (
    at,
    drawing,
    fig,
    tab,
    tabs,
    u,
)
from rotorcraft.app.figures_cad_cabin import (
    CABIN_SCALE,
    SEAT_SCALE,
)
from rotorcraft.app.figures_cad_sheet import (
    mm,
)
from rotorcraft.app.figures_cad_sponson import (
    SPONSON_SCALE,
)
from rotorcraft.app.figures_door import (
    DOOR_SCALE,
)
from rotorcraft.common.constants import (
    BODY_BLEND_M,
    CABIN_FLOOR_DEPTH_M,
    CABIN_FLOOR_Z_M,
    COWLING_SECTION_POWER,
    COWLING_SKIN_X_M,
    ENGINE_Z_M,
    FUEL_CELL_CORNER_RADIUS_M,
    FUEL_CELL_NOSE_TAPER,
    FUSELAGE_STATIONS_M,
    SECTION_CORNER_RATIO,
    SPONSON_BOX_M,
    SPONSON_SKIN_X_M,
)

__all__ = ["cabin", "fuselage", "gear_sponsons", "principal"]


def principal(doc: DocumentType, data: dict[str, Any]) -> None:
    """Section 2: principal dimensions."""
    doc.add_heading("2  Principal dimensions", 1)
    add_table(
        doc,
        f"{tab('principal')}. Principal dimensions",
        (("Dimension", 80, "l"), ("Value (mm)", 30, "r")),
        cad_tables.principal_rows(data),
    )


def _constant_part() -> str:
    """Range of x with the full body section, mm: the widest stations less the blended bends."""
    widest = max(s[1] for s in FUSELAGE_STATIONS_M)
    xs = [s[0] for s in FUSELAGE_STATIONS_M if s[1] == widest]
    return f"{mm(xs[0] + BODY_BLEND_M)} to {mm(xs[-1] - BODY_BLEND_M)}"


def fuselage(doc: DocumentType, geo: dict[str, Any], out: Path) -> None:
    """Section 3: stations, general drawings, equipment envelopes and frames."""
    doc.add_heading("3  Fuselage and equipment", 1)
    lead(
        doc,
        f"The body is one loft; {fig('cad_body_plan')} shows its sections. The cowling and the "
        "sponsons are separate bodies.",
    )
    add_figure(
        doc,
        *drawing(
            out,
            "cad_body_plan",
            f"Body sections at the main stations x, {at(figures_cad.BODY_SCALE)}.",
        ),
    )
    lead(
        doc,
        f"Loft the body through the sections of {tab('stations')}. Each section is a rounded "
        "rectangle about y = 0: full width W, bottom z_b, top z_t, corner radius r = "
        f"{SECTION_CORNER_RATIO:.2f} × the smaller of W/2 and (z_t − z_b)/2. The nose is blunt: "
        "start it tangent to the small front face, so that no edge remains. "
        f"Behind x {mm(FUSELAGE_STATIONS_M[2][0])} the lines are straight between the bends, and "
        f"each bend is rounded over ±{u(BODY_BLEND_M)}; the table gives the section before, at "
        f"and after each bend. From x {_constant_part()} the section does not change, so extrude "
        "it there.",
    )
    add_table(
        doc,
        f"{tab('stations')}. Fuselage sections",
        tuple((h, 28, "r") for h in ("x (mm)", "W (mm)", "z_b (mm)", "z_t (mm)", "r (mm)")),
        cad_tables_skin.loft_rows(),
    )
    drawing_page(doc, *drawing(out, "cad_side", f"Side view, {at(figures_cad.SIDE_SCALE)}."))
    drawing_page(
        doc,
        *drawing(
            out,
            "cad_plan",
            f"Plan view, {at(figures_cad.PLAN_SCALE)}, and body and tail seen from aft at "
            f"1:{figures_cad.SECTION_SCALE}.",
        ),
    )
    start_page(doc, landscape=False)
    doc.add_heading("Equipment envelopes", 2)
    add_table(
        doc,
        f"{tab('boxes')}. Equipment envelopes and fixed parts",
        (
            ("Part", 54, "l"),
            ("x0 (mm)", 19, "r"),
            ("x1 (mm)", 19, "r"),
            ("y (mm)", 40, "l"),
            ("z0 (mm)", 19, "r"),
            ("z1 (mm)", 19, "r"),
        ),
        [[cell.replace("skin", "in the skin") for cell in r] for r in cad_tables.box_rows(geo)],
    )
    bullets(
        doc,
        (
            "x0 and x1 are the front and rear faces, z0 and z1 the bottom and the top. "
            "'±a to ±b' is one part on each side, between y = a and y = b.",
            "Cowling and sponsons: the row gives the largest size, but the cowling base follows "
            "the body roof down to z 3018 at the rear. Take the shape from "
            f"{tabs('cowling', 'and', 'sponson_skin')}.",
            f"Engine axis at z {mm(ENGINE_Z_M)}. Engines and gearbox fit under the cowling.",
            "Cabin: the upper corners of the box lie outside the rounded roof. Let the lining "
            "follow the skin.",
            "Nose float: its stowed position is known in x only.",
        ),
    )
    doc.add_heading("Cowling", 2)
    lead(
        doc,
        "Each section stands on the body roof: full width W at z_b, top at z_t. It is fuller than "
        "half an ellipse. The front is blunt and starts in a point on the roof. The section does "
        f"not change from x {mm(COWLING_SKIN_X_M[1])} to {mm(COWLING_SKIN_X_M[2])}. The rear runs "
        "down to a point on the roof. Draw the starboard half as this curve, t = 0° to 90°, and "
        "mirror it:",
    )
    lead(
        doc,
        f"y = W/2 × (cos t)^(2/{COWLING_SECTION_POWER}),   "
        f"z = z_b + (z_t − z_b) × (sin t)^(2/{COWLING_SECTION_POWER})",
    )
    add_table(
        doc,
        f"{tab('cowling')}. Cowling sections",
        tuple((h, 28, "r") for h in ("x (mm)", "W (mm)", "z_b (mm)", "z_t (mm)")),
        cad_tables_skin.cowling_rows(),
    )
    doc.add_heading("Main frames", 2)
    add_table(
        doc,
        f"{tab('frames')}. Ten main frames and the door edge frame F4A",
        (("Frame", 18, "l"), ("x (mm)", 20, "r"), ("Purpose", 105, "l")),
        cad_tables_parts.frame_rows(),
    )


def cabin(doc: DocumentType, geo: dict[str, Any], data: dict[str, Any], out: Path) -> None:
    """Section 4: cabin interior and door surround."""
    doc.add_heading("4  Cabin interior", 1)
    lead(
        doc,
        "Sixteen passenger seats stand in four rows of four, facing forward, with an aisle in the "
        "middle. Two crew seats stand side by side in the cockpit. The x and y of a seat are the "
        "centre of its footprint; the backrest is at the aft edge. The cabin floor with its beams "
        f"is {u(CABIN_FLOOR_DEPTH_M)} deep, from z {mm(CABIN_FLOOR_Z_M - CABIN_FLOOR_DEPTH_M)} "
        f"to {mm(CABIN_FLOOR_Z_M)}. {fig('cad_cabin')} shows the cabin.",
    )
    add_table(
        doc,
        f"{tab('cabin')}. Cabin interior",
        (("Item", 48, "l"), ("Size (mm)", 52, "l"), ("Position (mm)", 70, "l")),
        cad_tables.cabin_rows(geo),
    )
    drawing_page(
        doc,
        *drawing(
            out,
            "cad_cabin",
            f"Cabin interior: plan, side view and seat row, {at(CABIN_SCALE)}, and seat at "
            f"1:{SEAT_SCALE}.",
        ),
    )
    start_page(doc, landscape=False)
    _door(doc, data, out)


def _door(doc: DocumentType, data: dict[str, Any], out: Path) -> None:
    doc.add_heading("Door surround at frame F4", 2)
    lead(
        doc,
        "The aft door cuts both side legs of main frame F4. A header over each door carries the "
        "load of F4 to the door edge frame F4A ahead of the door and to F5 behind it. A sill "
        "closes the opening at the floor. All members are I-sections in 7050-T7451; the legs of "
        "F4A and F5 have their depth along x. The sizes are preliminary. They do not cover "
        "lateral buckling, joints, fatigue, crash loads or the rotor torque in the roof deck.",
    )
    add_table(
        doc,
        f"{tab('door')}. Members of the door surround (I-sections)",
        (
            ("Member", 34, "l"),
            ("No.", 10, "r"),
            ("Depth (mm)", 17, "r"),
            ("Cap (mm)", 20, "l"),
            ("Web (mm)", 15, "r"),
            ("Position (mm)", 74, "l"),
        ),
        cad_tables.door_rows(data),
    )
    doc.add_paragraph(
        "The opening is fixed, the door type is not. The sponson top "
        f"(z {mm(SPONSON_BOX_M[5])}) stands {u(SPONSON_BOX_M[5] - CABIN_FLOOR_Z_M)} above the "
        "door sill, so a door panel that moves along the outside cannot pass the sponson. "
        f"The arrows in {fig('door_surround')} are ultimate loads; they only show the load path."
    )
    add_figure(
        doc,
        *drawing(out, "door_surround", f"Door surround at frame F4, {at(DOOR_SCALE)}."),
    )


def gear_sponsons(doc: DocumentType, geo: dict[str, Any], data: dict[str, Any], out: Path) -> None:
    """Section 5: landing gear, sponsons, fuel cells and floats."""
    doc.add_heading("5  Landing gear, sponsons, fuel cells and floats", 1)
    lead(
        doc,
        "The gear is a retractable tricycle gear. All three legs turn 90° aft about their "
        "trunnions: the main legs into the sponsons, the nose leg into a bay under the cockpit "
        "floor.",
    )
    add_table(
        doc,
        f"{tab('gear')}. Landing gear and tail bumper",
        (
            ("Part", 60, "l"),
            ("x (mm)", 18, "r"),
            ("y (mm)", 18, "r"),
            ("z (mm)", 18, "r"),
            ("Size (mm)", 56, "l"),
        ),
        cad_tables_parts.gear_rows(geo),
    )
    doc.add_heading("Sponsons", 2)
    z0, z1 = geo["sponson"][4:]
    lead(
        doc,
        f"{tab('sponson_skin')} gives the outer shape of the starboard sponson; mirror it for "
        "port. Each section is a rounded rectangle. Its inner edge lies inside the body: trim the "
        "sponson at the body skin. The outer edge does not change from "
        f"x {mm(SPONSON_SKIN_X_M[1])} to {mm(SPONSON_SKIN_X_M[2])}. The front is blunt, and both "
        f"ends close in a horizontal edge at z {mm(0.5 * (z0 + z1))}, the middle of the height, "
        "so the sponson has no camber.",
    )
    add_table(
        doc,
        f"{tab('sponson_skin')}. Starboard sponson sections",
        tuple(
            (h, 27, "r")
            for h in ("x (mm)", "Inner y (mm)", "Outer y (mm)", "z_b (mm)", "z_t (mm)", "r (mm)")
        ),
        cad_tables_skin.sponson_skin_rows(),
    )
    doc.add_paragraph(
        "From front to rear, a sponson holds the fuel cell, the stowed float pack, the gas bottle "
        f"and the stowed wheel ({fig('cad_sponson')})."
    )
    add_table(
        doc,
        f"{tab('sponson')}. Inside the sponsons, and the bay of the nose wheel",
        (("Part", 52, "l"), ("x (mm)", 36, "l"), ("y (mm)", 42, "l"), ("z (mm)", 36, "l")),
        [r for r in cad_tables.sponson_rows(geo) if "trunnion" not in r[0]],
    )
    pack, dit = data["packaging"], data["ditching"]
    width, height = cad_tables_skin.cell_front_m()
    doc.add_paragraph(
        f"The long edges of the fuel cell have a radius of {u(FUEL_CELL_CORNER_RADIUS_M)}. Its "
        f"front end tapers: the front face is {mm(width)} wide and {u(height)} high, and the full "
        f"section starts at x {mm(SPONSON_BOX_M[0] + FUEL_CELL_NOSE_TAPER[0])}. One cell holds "
        f"{pack['fuel_cell_usable_l'] / 2:.0f} L of usable fuel."
    )
    doc.add_heading("Emergency floats (deployed)", 2)
    add_table(
        doc,
        f"{tab('floats')}. Deployed floats",
        (("Float", 52, "l"), ("x (mm)", 36, "l"), ("Ø (mm)", 20, "r"), ("Volume (m³)", 26, "r")),
        cad_tables.float_rows(data),
    )
    doc.add_paragraph(
        f"The four floats hold {dit['total_m3']:.1f} m³. Model each one as a cylinder with flat "
        "ends and its axis along x. Stowed, the nose floats sit in the nose fairing and the "
        "sponson floats between the fuel cell and the leg of the main gear."
    )
    drawing_page(
        doc,
        *drawing(
            out,
            "cad_sponson",
            f"Sponson with fuel cell, float pack, gas bottle and main wheel, {at(SPONSON_SCALE)}.",
        ),
    )
    start_page(doc, landscape=False)
