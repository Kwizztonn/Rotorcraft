"""Row builders for the CAD hand-over document: SI metres in, whole-millimetre strings out.

Lengths go through ``figures_cad.mm`` (no thousands separator), the CAD output boundary.
"""

from typing import Any

from rotorcraft.app.figures_cad import mm as _mm
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    FUEL_LATERAL_ARM_M,
    FUEL_X_M,
    FUEL_Z_M,
    MAIN_GEAR_TRUNNION_Z_M,
    NOSE_FLOAT_X_M,
    SECTION_CORNER_RATIO,
    SPONSON_FLOAT_X_M,
)

__all__ = [
    "blade_rows",
    "box_rows",
    "check_rows",
    "float_rows",
    "outline_rows",
    "sponson_rows",
    "station_rows",
]


def station_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Fuselage stations: x, full width, bottom, top, corner radius (mm)."""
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


def box_rows(geo: dict[str, Any]) -> list[list[str]]:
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


def blade_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Blade stations: r/R, r, chord, pitch, aft sweep, droop."""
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


def outline_rows(geo: dict[str, Any]) -> list[list[str]]:
    """Fin and ventral-fin outline vertices in the plane y = 0 (mm)."""
    rows = [["fin", str(i), _mm(x), _mm(z)] for i, (x, z) in enumerate(geo["fin"], 1)]
    rows += [
        ["ventral fin", str(i), _mm(x), _mm(z)] for i, (x, z) in enumerate(geo["ventral_fin"], 1)
    ]
    return rows


def _fit(value: float, unit: str) -> tuple[str, str]:
    """Fit-table value and unit: lengths in whole mm, litres and counts whole, volumes 0.01."""
    if unit == "m":
        return _mm(value), "mm"
    return (f"{value:.0f}" if unit in ("L", "-") else f"{value:.2f}"), unit


def sponson_rows(geo: dict[str, Any], data: dict[str, Any]) -> list[list[str]]:
    """Fuel cell, its centroid, the stowed main wheel and the trunnion: part, x, y, z (mm)."""
    g = geo["gear"]
    wx0, wx1, wz0, wz1 = data["packaging"]["main_wheel_stowed_box_m"]
    tx0, tx1, tyi, tyo, tz0, tz1 = geo["fuel_tank"]
    rows = [
        [
            "Fuel cell (each side)",
            f"x {_mm(tx0)} to {_mm(tx1)}",
            f"±{_mm(tyi)} to ±{_mm(tyo)}",
            f"{_mm(tz0)} to {_mm(tz1)}",
        ],
        ["Fuel cell centroid", _mm(FUEL_X_M), f"±{_mm(FUEL_LATERAL_ARM_M)}", _mm(FUEL_Z_M)],
        [
            "Main wheel stowed (box)",
            f"x {_mm(wx0)} to {_mm(wx1)}",
            f"±{_mm(0.5 * g['track'])}",
            f"{_mm(wz0)} to {_mm(wz1)}",
        ],
        [
            "Main-gear trunnion",
            _mm(g["main_x"]),
            f"±{_mm(0.5 * g['track'])}",
            _mm(MAIN_GEAR_TRUNNION_Z_M),
        ],
    ]
    return rows


def float_rows(data: dict[str, Any]) -> list[list[str]]:
    """Deployed floats: name, x span, diameter (mm), volume (m^3) of each float."""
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
