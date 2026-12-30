"""Row builders for the CAD hand-over document: SI metres in, whole-millimetre strings out.

Lengths go through ``figures_cad_sheet.mm`` (no thousands separator), the CAD output boundary.
"""

from typing import Any

from rotorcraft.app.cad_tables_skin import body_rows
from rotorcraft.app.figures_cad_sheet import mm as _mm
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    COWLING_BOX_M,
    COWLING_SKIN_X_M,
    DOOR_EDGE_FRAME_X_M,
    DOOR_FRAME_LEG_Y_M,
    DOOR_HEAD_GAP_M,
    DOOR_HEADER_Y_M,
    DOOR_MEMBERS_MM,
    F4_ROOF_BEAM_Z_M,
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Y_M,
    FLOAT_BOTTLE_Z_M,
    FUEL_LATERAL_ARM_M,
    FUEL_X_M,
    FUEL_Z_M,
    FUSELAGE_STATIONS_M,
    NOSE_FLOAT_X_M,
    SEAT_BACK_HEIGHT_M,
    SEAT_CUSHION_HEIGHT_M,
    SPONSON_FLOAT_X_M,
    SPONSON_SKIN_X_M,
    STRUCTURE_FRAMES_M,
)

__all__ = [
    "READING",
    "blade_rows",
    "box_rows",
    "cabin_rows",
    "check_rows",
    "door_rows",
    "float_rows",
    "outline_rows",
    "principal_rows",
    "shaft_rows",
    "sponson_rows",
    "station_rows",
]


_LENGTH_M = FUSELAGE_STATIONS_M[-1][0]  # fuselage length, the example of a long number
READING = (
    ("6850", "6850 mm = 685 cm = 6.85 m (six thousand eight hundred fifty millimetres)"),
    (
        _mm(_LENGTH_M),
        f"{_mm(_LENGTH_M)} mm = {_LENGTH_M:g} m: no thousands separator is ever used",
    ),
    ("520", "520 mm = 52 cm = 0.52 m"),
    ("±480", "480 mm to each side of the centreline: y = +480 (starboard) and y = −480 (port)"),
    ("4.5°", "angles are in degrees; a point is the decimal mark (4.5 = four and a half)"),
    ("0.930 (r/R)", "a ratio with no unit, here 93.0 % of the rotor radius"),
)

_PRINCIPAL = {
    "length_rotors_turning_m": "Length along x, rotors turning",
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


def principal_rows(data: dict[str, Any]) -> list[list[str]]:
    """Principal dimensions from the review data, whole mm."""
    return [[label, _mm(data["dimensions"][key])] for key, label in _PRINCIPAL.items()]


def cabin_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Cabin interior items: size and position, whole mm."""
    cab, seats, crew = geo["cabin"], geo["seats"], geo["crew"]
    floor, rows, cols = cab["floor_z"], seats["rows"], seats["columns"]
    inner = min(abs(y) for y in cols) - 0.5 * seats["width"]
    cut = [
        f"F{i} (x {_mm(x)})"
        for i, (x, _) in enumerate(STRUCTURE_FRAMES_M, 1)
        if CABIN_DOOR_M[0] < x < CABIN_DOOR_M[1]
    ]
    return [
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
            "Door opening, each side",
            f"{_mm(CABIN_DOOR_M[1] - CABIN_DOOR_M[0])} wide, {_mm(CABIN_DOOR_M[2])} high",
            f"x {_mm(CABIN_DOOR_M[0])} to {_mm(CABIN_DOOR_M[1])}, from the floor",
        ],
        [
            "Frame cut by the door",
            ", ".join(cut),
            "replaced there by the door surround",
        ],
        ["Passenger seat rows", "4", "x " + ", ".join(_mm(x) for x in rows)],
        ["Seat pitch", _mm(rows[1] - rows[0]), "row to row"],
        ["Seat columns", "4", "y " + ", ".join(_mm(y).replace("-", "−") for y in cols)],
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
            f"x {_mm(crew['x'])}, y ±{_mm(crew['y'])}, heights as the passenger seats",
        ],
        ["Instrument panel", "-", f"x {_mm(geo['panel_x'])}"],
    ]


def station_rows(_geo: dict[str, Any]) -> list[list[str]]:
    """Skin at the main fuselage stations: x, full width, bottom, top, corner radius (mm).

    The slides call every row builder with the geometry; the stations come from the constants.
    """
    return body_rows([s[0] for s in FUSELAGE_STATIONS_M])


def box_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Equipment envelopes: name, x0, x1, y range, z0, z1 (mm)."""
    _, _, syi, syo, sz0, sz1 = geo["sponson"]
    _, _, chw, czr, czt = COWLING_BOX_M
    bx0, bx1, bhw, bz0, bz1 = geo["baggage"]
    tx0, tx1, tyi, tyo, tz0, tz1 = geo["fuel_tank"]
    mx0, mx1, mz0, mz1 = geo["mgb"]
    e, cab = geo["engine"], geo["cabin"]
    er = 0.5 * e["d"]
    return [
        [
            "Sponson (each side)",
            _mm(SPONSON_SKIN_X_M[0]),
            _mm(SPONSON_SKIN_X_M[3]),
            f"±{_mm(syi)} to ±{_mm(syo)}",
            _mm(sz0),
            _mm(sz1),
        ],
        [
            "Engine/MGB cowling",
            _mm(COWLING_SKIN_X_M[0]),
            _mm(COWLING_SKIN_X_M[3]),
            f"±{_mm(chw)}",
            _mm(czr),
            _mm(czt),
        ],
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
            "Fuel cell (each side)",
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


def blade_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Blade stations: r/R, r, airfoil section, chord, pitch, aft sweep, droop."""
    return [
        [
            f"{s['r'] / geo['main_rotor']['radius']:.3f}",
            _mm(s["r"]),
            s["section"],
            _mm(s["chord"]),
            f"{s['pitch_deg']:.2f}",
            _mm(s["sweep_m"]),
            _mm(s["droop_m"]),
        ]
        for s in geo["main_rotor"]["stations"]
    ]


def outline_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Fin and ventral-fin outline vertices in the plane y = 0 (mm)."""
    rows = [["fin", str(i), _mm(x), _mm(z)] for i, (x, z) in enumerate(geo["fin"], 1)]
    rows += [
        ["ventral fin", str(i), _mm(x), _mm(z)] for i, (x, z) in enumerate(geo["ventral_fin"], 1)
    ]
    return rows


def shaft_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Tail drive shaft centreline nodes in the plane y = 0: node, x, z (mm)."""
    path = geo["tail_shaft"]["path"]
    names = [
        "MGB aft face",
        *(f"hanger bearing {i}" for i in range(1, len(path) - 2)),
        "intermediate gearbox",
        "tail gearbox",
    ]
    return [[name, _mm(x), _mm(z)] for name, (x, z) in zip(names, path, strict=True)]


def _fit(value: float, unit: str) -> tuple[str, str]:
    """Fit-table value and unit: lengths in whole mm, litres and counts whole, volumes 0.01."""
    if unit == "m":
        return _mm(value), "mm"
    return (f"{value:.0f}" if unit in ("L", "-") else f"{value:.2f}"), unit.replace("^3", "³")


def sponson_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Fuel cell, stowed float pack, stowed wheels and gear trunnions: part, x, y, z (mm)."""
    g = geo["gear"]
    tx0, tx1, tyi, tyo, tz0, tz1 = geo["fuel_tank"]
    fx0, fx1 = geo["float_bay_x"]

    def wheel(box: tuple[float, float, float, float], y: str) -> list[str]:
        return [f"{_mm(box[0])} to {_mm(box[1])}", y, f"{_mm(box[2])} to {_mm(box[3])}"]

    return [
        [
            "Fuel cell (each side)",
            f"{_mm(tx0)} to {_mm(tx1)}",
            f"±{_mm(tyi)} to ±{_mm(tyo)}",
            f"{_mm(tz0)} to {_mm(tz1)}",
        ],
        ["Fuel cell centroid", _mm(FUEL_X_M), f"±{_mm(FUEL_LATERAL_ARM_M)}", _mm(FUEL_Z_M)],
        [
            "Float pack stowed (zone)",
            f"{_mm(fx0)} to {_mm(fx1)}",
            f"±{_mm(tyi)} to ±{_mm(tyo)}",
            f"{_mm(tz0)} to {_mm(tz1)}",
        ],
        [
            f"Gas bottle Ø{_mm(FLOAT_BOTTLE_X_M[1] - FLOAT_BOTTLE_X_M[0])}, axis along y",
            f"{_mm(FLOAT_BOTTLE_X_M[0])} to {_mm(FLOAT_BOTTLE_X_M[1])}",
            f"±{_mm(FLOAT_BOTTLE_Y_M[0])} to ±{_mm(FLOAT_BOTTLE_Y_M[1])}",
            f"{_mm(FLOAT_BOTTLE_Z_M[0])} to {_mm(FLOAT_BOTTLE_Z_M[1])}",
        ],
        ["Main wheel stowed (box)", *wheel(g["main_stowed_box"], f"±{_mm(0.5 * g['track'])}")],
        [
            "Main-gear trunnion",
            _mm(g["main_x"]),
            f"±{_mm(0.5 * g['track'])}",
            _mm(g["main_trunnion_z"]),
        ],
        ["Nose wheel stowed (box)", *wheel(g["nose_stowed_box"], "0")],
        ["Nose-gear trunnion", _mm(g["nose_x"]), "0", _mm(g["nose_trunnion_z"])],
    ]


def door_rows(data: dict[str, Any]) -> list[list[str]]:
    """Members around the aft door: name, count, I-section and position (mm)."""
    f4, f5 = (f"x {_mm(STRUCTURE_FRAMES_M[i][0])}" for i in (3, 4))
    f4a = f"x {_mm(DOOR_EDGE_FRAME_X_M)}"
    head = CABIN_FLOOR_Z_M + CABIN_DOOR_M[2] + DOOR_HEAD_GAP_M
    header_y = f"y ±{_mm(DOOR_HEADER_Y_M)}"
    span = f"{f4a} to {_mm(STRUCTURE_FRAMES_M[4][0])}"
    members = {
        "header": ("Door header", f"{span}, {header_y}, underside z {_mm(head)}"),
        "sill": (
            "Door sill",
            f"{span}, y ±{_mm(DOOR_FRAME_LEG_Y_M)}, top z {_mm(CABIN_FLOOR_Z_M)}",
        ),
        "f4_roof": (
            "F4 roof beam",
            f"{f4}, z {_mm(F4_ROOF_BEAM_Z_M[0])} to {_mm(F4_ROOF_BEAM_Z_M[1])}",
        ),
        "edge_roof": ("F4A and F5 roof beam", f"{f4a} and {f5}, outer cap along the roof skin"),
        "edge_leg": (
            "F4A and F5 side leg",
            f"{f4a} and {f5}, y ±{_mm(DOOR_FRAME_LEG_Y_M)}, depth along x",
        ),
    }
    rows = []
    for key, (name, place) in members.items():
        depth, cap, thick, web = (f"{v:.0f}" for v in DOOR_MEMBERS_MM[key])
        count = str(data["door_surround"]["members"][key]["count"])
        rows.append([name, count, depth, f"{cap} × {thick}", web, place])
    return rows


def float_rows(data: dict[str, Any]) -> list[list[str]]:
    """Deployed floats: name, x span, diameter (mm), volume (m³) of each float."""
    dit = data["ditching"]
    floats = [
        [
            "Nose float (each of 2)",
            f"{_mm(NOSE_FLOAT_X_M[0])} to {_mm(NOSE_FLOAT_X_M[1])}",
            _mm(dit["nose_diameter_m"]),
            f"{dit['nose_m3'] / 2:.2f}",
        ],
        [
            "Sponson float (each of 2)",
            f"{_mm(SPONSON_FLOAT_X_M[0])} to {_mm(SPONSON_FLOAT_X_M[1])}",
            _mm(dit["sponson_diameter_m"]),
            f"{dit['sponson_m3'] / 2:.2f}",
        ],
    ]
    return floats


def check_rows(data: dict[str, Any]) -> list[list[str]]:
    """Fit table and blade clearances: check, need, have, unit, fits."""
    rows = []
    for r in data["packaging"]["rows"]:
        need, unit = _fit(r["need"], r["unit"])
        have, _ = _fit(r["have"], r["unit"])
        rows.append([r["item"], need, have, unit, "yes" if r["fits"] else "NO"])
    c = data["clearance"]
    gaps = (
        ("no flapping", c["design"]["gap0_m"]),
        (f"trim flapping {c['flap_demand_deg']:.1f}°", c["design"]["gap_demand_m"]),
        (f"flap stop {c['flap_stop_deg']:.0f}°", c["design"]["gap_stop_m"]),
        ("main to tail rotor tips", data["tip_gap_m"]),
    )
    rows += [
        [f"Blade clearance, {name}", "> 0", _mm(gap), "mm", "yes" if gap > 0 else "NO"]
        for name, gap in gaps
    ]
    return rows
