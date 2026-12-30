"""Team 3 geometry for the three.js renders, written as one JSON file (SI units: m, deg).

Every number comes from ``common.constants`` and the review results (blade
chords and hover collective), so the renders in ``assets/renders/team3_*.png``
show the same aircraft as the drawings and the weight model. Coordinates:
x aft from the nose, y to starboard, z up from the ground line.

The file also holds "floats", the inflated floats of ``core.ditching``, and "flow": speed,
fuselage pitch and streamlines [[x, y, z, Cp], ...] of the potential flow in cruise
(``app.figures_flow``), on both sides of the body.
"""

import math
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from rotorcraft.app.figures_flow import cruise_flow
from rotorcraft.common.constants import (
    BAGGAGE_BAY_M,
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    CABIN_WIDTH_M,
    CABIN_X_M,
    COWLING_SKIN_X_M,
    CREW_STATION_X_M,
    CREW_STATION_Z_M,
    ENGINE_DIAMETER_M,
    ENGINE_X_M,
    ENGINE_Y_M,
    ENGINE_Z_M,
    FIN_OUTLINE_M,
    FLOAT_BOTTLE_X_M,
    FLOAT_BOTTLE_Y_M,
    FLOAT_BOTTLE_Z_M,
    FUEL_CELL_NOSE_TAPER,
    FUEL_TANK_BOX_M,
    FUSELAGE_STATIONS_M,
    HORIZONTAL_TAIL_LE_X_M,
    HORIZONTAL_TAIL_Z_M,
    INSTRUMENT_PANEL_X_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    MGB_BOX_M,
    MR_BLADES,
    MR_HINGE_OFFSET_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    MR_RADIUS_M,
    MR_ROOT_CUT,
    MR_RPM,
    MR_TAPER_RATIO,
    MR_TAPER_START,
    MR_TIP_ANHEDRAL_DEG,
    MR_TIP_START,
    MR_TIP_SWEEP_DEG,
    MR_TWIST_DEG,
    NOSE_FLOAT_X_M,
    NOSE_FLOAT_Y_M,
    NOSE_FLOAT_Z_M,
    NOSE_GEAR_TRUNNION_Z_M,
    PILOT_SEAT_Y_M,
    SEAT_COLUMN_Y_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
    SPONSON_BOX_M,
    SPONSON_FLOAT_X_M,
    SPONSON_FLOAT_Y_M,
    SPONSON_FLOAT_Z_M,
    SPONSON_SKIN_X_M,
    TAIL_ARM_M,
    TAIL_BLADES,
    TAIL_BUMPER_X_M,
    TAIL_BUMPER_Z_M,
    TAIL_CHORD_M,
    TAIL_DIAMETER_M,
    TAIL_HUB_HEIGHT_M,
    TAIL_LATERAL_OFFSET_M,
    TAIL_RPM,
    TAIL_SHAFT_RADIUS_M,
    VENTRAL_FIN_OUTLINE_M,
    WHEEL_RADIUS_M,
    WHEELBASE_M,
)
from rotorcraft.core.blade_design import UH60A_LAYOUT
from rotorcraft.core.layout import stabiliser_planform_m
from rotorcraft.core.packaging import (
    float_bay_x_m,
    main_wheel_stowed_box_m,
    nose_wheel_stowed_box_m,
    tail_shaft_path_m,
)
from rotorcraft.core.skin import body_skin, cowling_skin, sponson_skin
from rotorcraft.io.airfoils import airfoil_loop
from rotorcraft.io.results import write_json

__all__ = ["blade_stations", "floats_dict", "geometry_dict", "write_geometry"]

_TWIST_REFERENCE = 0.75  # r/R where the blade pitch equals the hover collective
_STATIONS = (0.30, 0.60, 0.70, MR_TAPER_START, 0.95, 0.975, 1.0)
_BODY_END_M = FUSELAGE_STATIONS_M[-1][0]
_SECTION_POINTS = 24  # points per surface of an exported section
_LINE_POINTS = 60  # points per exported streamline


def _skins() -> dict[str, list[Any]]:
    """Skin grids (station, point, xyz) of ``core.skin``, dense at the blunt noses, 0.1 mm."""
    third = FUSELAGE_STATIONS_M[2][0]
    body = np.r_[third * np.linspace(0.0, 1.0, 16) ** 2, np.linspace(third, _BODY_END_M, 165)[1:]]

    def ends(knots: tuple[float, float, float, float]) -> npt.NDArray[np.float64]:
        nose = knots[1] - (knots[1] - knots[0]) * np.cos(np.linspace(0.0, 0.5 * math.pi, 20))
        return np.r_[nose, np.linspace(knots[1], knots[3], 60)[1:]]

    grids = {
        "body": body_skin(body),
        "sponson": sponson_skin(ends(SPONSON_SKIN_X_M)),
        "cowling": cowling_skin(ends(COWLING_SKIN_X_M)),
    }
    return {name: np.round(grid, 4).tolist() for name, grid in grids.items()}


def blade_stations(root_chord_m: float, collective_deg: float) -> list[dict[str, Any]]:
    """Blade loft stations: r (m), section, chord (m), pitch (deg), aft sweep and droop (m).

    Between two sections the loft blends linearly [Bousman2003, Table 3].
    """
    rows = []
    segments = UH60A_LAYOUT.segments
    edges = {x for seg in segments for x in seg[:2]} - {segments[0][0]}
    for x in sorted({MR_ROOT_CUT, *_STATIONS, MR_TIP_START, *edges}):
        taper = np.clip((x - MR_TAPER_START) / (1.0 - MR_TAPER_START), 0.0, 1.0)
        outboard = max(0.0, x - MR_TIP_START) * MR_RADIUS_M
        rows.append(
            {
                "r": x * MR_RADIUS_M,
                "section": next(name for x0, x1, name in segments if x0 <= x <= x1),
                "chord": root_chord_m * (1.0 - (1.0 - MR_TAPER_RATIO) * float(taper)),
                "pitch_deg": collective_deg + MR_TWIST_DEG * (x - _TWIST_REFERENCE),
                "sweep_m": outboard * math.tan(math.radians(MR_TIP_SWEEP_DEG)),
                "droop_m": outboard * math.tan(math.radians(MR_TIP_ANHEDRAL_DEG)),
            }
        )
    return rows


def geometry_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Collect the layout and rotor geometry for the renderer."""
    chord, span = stabiliser_planform_m()
    hover = data["hover"]
    return {
        "skins": _skins(),
        "sponson": SPONSON_BOX_M,
        "fuel_cell_taper": FUEL_CELL_NOSE_TAPER,
        "float_bottle": (*FLOAT_BOTTLE_X_M, *FLOAT_BOTTLE_Y_M, *FLOAT_BOTTLE_Z_M),
        "door": CABIN_DOOR_M,
        "baggage": BAGGAGE_BAY_M,
        "fuel_tank": FUEL_TANK_BOX_M,
        "nose_float_x": NOSE_FLOAT_X_M,
        "float_bay_x": float_bay_x_m(),
        "cabin": {
            "x": CABIN_X_M,
            "floor_z": CABIN_FLOOR_Z_M,
            "height": CABIN_HEIGHT_M,
            "width": CABIN_WIDTH_M,
        },
        "seats": {
            "rows": SEAT_ROW_X_M,
            "columns": SEAT_COLUMN_Y_M,
            "width": SEAT_WIDTH_M,
            "depth": SEAT_DEPTH_M,
        },
        "crew": {"x": CREW_STATION_X_M, "y": PILOT_SEAT_Y_M, "z": CREW_STATION_Z_M},
        "panel_x": INSTRUMENT_PANEL_X_M,
        "engine": {"x": ENGINE_X_M, "y": ENGINE_Y_M, "z": ENGINE_Z_M, "d": ENGINE_DIAMETER_M},
        "mgb": MGB_BOX_M,
        "main_rotor": {
            "blades": MR_BLADES,
            "hub": [MR_HUB_STATION_M, MR_HUB_HEIGHT_M],
            "tilt_deg": MR_MAST_TILT_DEG,
            "radius": MR_RADIUS_M,
            "rpm": MR_RPM,
            "hinge_offset": MR_HINGE_OFFSET_M,
            "sections": {
                name: airfoil_loop(name, _SECTION_POINTS)
                for name in sorted({seg[2] for seg in UH60A_LAYOUT.segments})
            },
            "stations": blade_stations(hover["root_chord_m"], hover["collective_deg"]),
        },
        "tail_rotor": {
            "hub": [MR_HUB_STATION_M + TAIL_ARM_M, -TAIL_LATERAL_OFFSET_M, TAIL_HUB_HEIGHT_M],
            "radius": 0.5 * TAIL_DIAMETER_M,
            "blades": TAIL_BLADES,
            "rpm": TAIL_RPM,
            "chord": TAIL_CHORD_M,
        },
        "fin": FIN_OUTLINE_M,
        "ventral_fin": VENTRAL_FIN_OUTLINE_M,
        "stabiliser": {
            "x": HORIZONTAL_TAIL_LE_X_M,
            "z": HORIZONTAL_TAIL_Z_M,
            "chord": chord,
            "span": span,
        },
        "gear": {
            "nose_x": MAIN_GEAR_X_M - WHEELBASE_M,
            "main_x": MAIN_GEAR_X_M,
            "track": MAIN_GEAR_TRACK_M,
            "wheel_r": WHEEL_RADIUS_M,
            "main_trunnion_z": MAIN_GEAR_TRUNNION_Z_M,
            "nose_trunnion_z": NOSE_GEAR_TRUNNION_Z_M,
            "main_stowed_box": main_wheel_stowed_box_m(),
            "nose_stowed_box": nose_wheel_stowed_box_m(),
        },
        "tail_shaft": {"path": tail_shaft_path_m(), "radius": TAIL_SHAFT_RADIUS_M},
        "bumper": [TAIL_BUMPER_X_M, TAIL_BUMPER_Z_M],
    }


def _flow(data: dict[str, Any]) -> dict[str, Any]:
    """Cruise streamlines of both sides, points at equal arc length, 0.1 mm."""
    speed, pitch, _, lines = cruise_flow(data)
    starboard = []
    for line in lines:
        arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(line[:, :3], axis=0), axis=1))]
        at = np.linspace(0.0, arc[-1], _LINE_POINTS)
        starboard.append(np.column_stack([np.interp(at, arc, column) for column in line.T]))
    both = np.concatenate([starboard, starboard * np.array([1.0, -1.0, 1.0, 1.0])])
    return {
        "speed_m_s": speed,
        "pitch_deg": pitch,
        "streamlines": np.round(both, 4).tolist(),
    }


def floats_dict(ditching: dict[str, Any]) -> dict[str, Any]:
    """Inflated floats (m): x range, lateral station, centre height and diameter."""
    return {
        "nose": {
            "x": NOSE_FLOAT_X_M,
            "y": NOSE_FLOAT_Y_M,
            "z": NOSE_FLOAT_Z_M,
            "d": ditching["nose_diameter_m"],
        },
        "sponson": {
            "x": SPONSON_FLOAT_X_M,
            "y": SPONSON_FLOAT_Y_M,
            "z": SPONSON_FLOAT_Z_M,
            "d": ditching["sponson_diameter_m"],
        },
        "waterline_z": SPONSON_FLOAT_Z_M + 0.5 * ditching["sponson_diameter_m"],
    }


def write_geometry(data: dict[str, Any], path: Path) -> Path:
    """Write :func:`geometry_dict` with the floats and the cruise streamlines to ``path``."""
    extra = {"floats": floats_dict(data["ditching"]), "flow": _flow(data)}
    write_json({**geometry_dict(data), **extra}, path)
    return path
