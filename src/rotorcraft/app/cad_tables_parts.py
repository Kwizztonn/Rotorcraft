"""More row builders of the CAD hand-over document: frames, gear, mast, tail and open items.

Same rules as ``cad_tables``: SI metres in, whole-millimetre strings out.
"""

import math
from typing import Any

from rotorcraft.app.figures_cad_sheet import mm as _mm
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    DOOR_EDGE_FRAME_X_M,
    FLAPPING_STOP_DEG,
    MAIN_GEAR_STRUT_RADIUS_M,
    MAST_OUTER_DIAMETER_M,
    MAST_WALL_M,
    MGB_MOUNT_Y_M,
    STRUCTURE_FRAMES_M,
)

__all__ = ["MISSING", "frame_rows", "gear_rows", "mast_rows", "tail_rows"]

# Item, what is open, starting value. The values are the drawing choices of the 3-D render model
# (viz/team3/team3_model.mjs); no calculation uses them.
MISSING = (
    ("Windscreen", "outline", "x 420 to 1620, across the top of the nose"),
    ("Cockpit side windows", "outline", "x 1050 to 2400, z 2050 to 2750"),
    (
        "Cabin windows",
        "number, size, position",
        "one per seat row and side, centred on the row (x 3800, 4690, 5580, 6470), 540 wide, "
        "z 1950 to 2480; the row 4 window crosses main frame F3 (x 6350), which must not be cut: "
        "narrow it, for example to x 6400 to 6700; one in each aft door, x 6975 to 7375, "
        "z 2080 to 2580",
    ),
    ("Crew doors", "position, size, type", "ask"),
    ("Aft cabin door", "door type; the opening is fixed", "ask"),
    (
        "Rotor hub",
        "outline",
        "disc Ø 840 from 160 below to 140 above the hub centre, cap Ø 320 up to 320 above it",
    ),
    (
        "Blade cuff (r 382 to 1640)",
        "chord and shape",
        "chord 160 at r 382, 240 at r 900, 420 at r 1230",
    ),
    ("Main gearbox", "width", "y ±450 as the mounts"),
    (
        "Engine exhaust",
        "size and direction",
        "Ø 280, from the rear face of the engine 450 aft, 350 outboard and 120 up",
    ),
    (
        "Tail-rotor hub and gearbox",
        "outline",
        "hub Ø 260, 240 long; gearbox x 16850 to 17170, y −350 to +60, z 2960 to 3240",
    ),
    ("Fin, ventral fin", "section", "NACA 0015, NACA 0012"),
    ("Stabiliser, tail-rotor blade", "section", "NACA 0012"),
    ("Tyres and nose leg", "tyre width, leg diameter", "tyre 200, nose leg Ø 100"),
    ("Tail bumper", "shoe size", "x 17120 to 17380, y ±50, z 1330 to 1390"),
    (
        "Cockpit floor and panel",
        "outline",
        "floor x 1500 to 3300, y ±1000, z 1280 to 1330 as the cabin floor; "
        "panel y ±950, z 1780 to 2150, 120 thick",
    ),
    ("Frames outside the door surround, skin", "section, thickness", "ask"),
    ("Landing-gear doors, stowed nose floats", "outline", "ask"),
    ("Deployed floats", "y and z position", "ask"),
)


def frame_rows() -> list[list[str]]:
    """List the main frames and the door edge frame F4A, nose to tail: name, x (mm), purpose."""
    frames = [(x, f"F{i}", use) for i, (x, use) in enumerate(STRUCTURE_FRAMES_M, 1)]
    frames.append((DOOR_EDGE_FRAME_X_M, "F4A", "door edge frame, ahead of the door opening"))
    rows = []
    for x, name, use in sorted(frames):
        cut = CABIN_DOOR_M[0] < x < CABIN_DOOR_M[1]
        text = use.replace("MGB", "main gearbox") + (", cut by the door opening" if cut else "")
        rows.append([name, _mm(x), text[0].upper() + text[1:]])
    return rows


def gear_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Landing gear points, gear down and stowed: part, x, y, z (mm), size."""
    g = geo["gear"]
    side = f"±{_mm(0.5 * g['track'])}"
    wheel = f"wheel Ø {_mm(2 * g['wheel_r'])}"
    rows = []
    for name, x, y, trunnion, box, tube in (
        ("Nose", g["nose_x"], "0", g["nose_trunnion_z"], g["nose_stowed_box"], ""),
        ("Main", g["main_x"], side, g["main_trunnion_z"], g["main_stowed_box"],
         f", strut Ø {_mm(2 * MAIN_GEAR_STRUT_RADIUS_M)}"),
    ):  # fmt: skip
        stowed_x, stowed_z = 0.5 * (box[0] + box[1]), 0.5 * (box[2] + box[3])
        leg = f"axle to trunnion {_mm(trunnion - g['wheel_r'])}{tube}"
        rows += [
            [f"{name} wheel axle, gear down", _mm(x), y, _mm(g["wheel_r"]), wheel],
            [f"{name} gear trunnion (axis along y)", _mm(x), y, _mm(trunnion), leg],
            [f"{name} wheel axle, stowed", _mm(stowed_x), y, _mm(stowed_z), "leg turned 90° aft"],
        ]
    x, z = geo["bumper"]
    return [*rows, ["Tail bumper, lowest point", _mm(x), "0", _mm(z), "fixed"]]


def mast_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Main-rotor shaft, hub and gearbox mounts: item, size, position (mm)."""
    mr, box = geo["main_rotor"], geo["mgb"]
    (hx, hz), tilt = mr["hub"], math.radians(mr["tilt_deg"])
    foot_x, drop = hx + (hz - box[3]) * math.tan(tilt), (hz - box[3]) / math.cos(tilt)
    return [
        ["Hub centre", "-", f"x {_mm(hx)}, y 0, z {_mm(hz)}"],
        [
            "Shaft axis",
            f"tilted {mr['tilt_deg']:.1f}° forward",
            f"in the plane y = 0, through the hub centre and through x {_mm(foot_x)}, "
            f"z {_mm(box[3])} (gearbox top)",
        ],
        [
            "Mast tube",
            f"Ø {_mm(MAST_OUTER_DIAMETER_M)}, wall {_mm(MAST_WALL_M)}, length {_mm(drop)}",
            "on the shaft axis, from the gearbox top to the hub centre",
        ],
        [
            "Flap and lag hinges",
            "one set per blade",
            f"{_mm(mr['hinge_offset'])} from the shaft axis",
        ],
        [
            "Blades",
            str(mr["blades"]),
            f"every {360 / mr['blades']:.0f}°; radius {_mm(mr['radius'])} from the shaft axis",
        ],
        [
            "Rotation",
            "counter-clockwise seen from above",
            "leading edge first: the starboard blade moves forward",
        ],
        ["Flapping stops", f"±{FLAPPING_STOP_DEG:.0f}°", "at the flap hinge (proposed)"],
        [
            "Gearbox mounts",
            "4",
            f"x {_mm(box[0])} and {_mm(box[1])}, y ±{_mm(MGB_MOUNT_Y_M)} (assumed)",
        ],
    ]


def tail_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Tail rotor and stabiliser: item, size, position (mm)."""
    tr, st = geo["tail_rotor"], geo["stabiliser"]
    x, y, z = tr["hub"]
    side = f"−{_mm(-y)}"  # port
    return [
        [
            "Tail-rotor hub centre",
            "-",
            f"x {_mm(x)}, y {side} (port), z {_mm(z)}; shaft along y",
        ],
        [
            "Tail-rotor blades",
            f"{tr['blades']} blades, Ø {_mm(2 * tr['radius'])}, chord {_mm(tr['chord'])}",
            f"disc in the plane y = {side}",
        ],
        [
            "Stabiliser",
            f"chord {_mm(st['chord'])}, span {_mm(st['span'])}",
            f"leading edge x {_mm(st['x'])}, chord plane z {_mm(st['z'])}, "
            f"y ±{_mm(0.5 * st['span'])}; rectangular",
        ],
        ["Fin and ventral fin", "outline in the next table", "plane y = 0"],
    ]
