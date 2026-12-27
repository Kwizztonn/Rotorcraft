"""Data file of the interactive page ``viz/team3/index.html``: geometry, flight table, facts.

``output/`` is not in the repository, so ``viz/team3/team3_data.json`` is committed and the page
opens from a fresh clone. Speeds in kt, powers in kW, masses in kg, all other values in SI units.
"""

import json
from pathlib import Path
from typing import Any

from rotorcraft.app.charts_mach import stall_limit_kt
from rotorcraft.common.constants import CRUISE_ALTITUDE_M, KNOT_M_S, M1_PAX
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.ops_limits import hover_induced_velocity_m_s

__all__ = ["flight_rows", "write_page_data"]

_DECIMALS = 4  # 0.1 mm, 0.1 mm/s, 0.1 W


def flight_rows(review: dict[str, Any]) -> list[dict[str, float]]:
    """Level flight at 1,830 m, ISA+15 and the M1 take-off mass, hover to the maximum speed.

    Power, advance ratio, tip Mach number and stall ratio are the values in ``review``; thrust,
    disc tilt and induced velocity come from the same trim (``core.aircraft.level_flight``), in
    hover from momentum theory. Below 20 kt the hover and forward inflow models do not join
    (2,304 kW at 0 kt, 2,449 kW at 5 kt), so the table goes from hover straight to 20 kt.
    """
    aircraft, study = AircraftModel(), review["advance_ratio"]
    air = hot_day(CRUISE_ALTITUDE_M)
    hover = next(
        r for r in review["power_curve"]["rows"] if r["h"] == CRUISE_ALTITUDE_M and r["kt"] == 0
    )
    at_rest = {
        "speed_kt": 0.0,
        "installed_kw": hover["installed"],
        "mu": 0.0,
        "tip_mach": study["tip_speed_m_s"] / air.sound_speed_m_s,
        "stall_ratio": hover["stall"],
    }
    rows = []
    for r in (at_rest, *study["sweep"]):
        speed = r["speed_kt"] * KNOT_M_S
        state = level_flight(aircraft, review["mgw_kg"], CRUISE_ALTITUDE_M, speed)
        vi = (
            state.rotor.inflow_m_s
            if speed > 0.0
            else hover_induced_velocity_m_s(
                state.thrust_n, air.density_kg_m3, aircraft.rotor.disk_area_m2
            )
        )
        rows.append(
            {
                **{k: r[k] for k in at_rest},
                "vi_m_s": vi,
                "thrust_n": state.thrust_n,
                "tilt_deg": state.pitch_deg,
            }
        )
    return rows


def _facts(review: dict[str, Any]) -> dict[str, float]:
    """Headline numbers of the page."""
    size = review["dimensions"]
    return {
        "takeoff_kg": review["mgw_kg"],
        "empty_kg": review["empty_kg"],
        "fuel_kg": review["tank_kg"],
        "passengers": M1_PAX,
        "main_rotor_diameter_m": size["main_rotor_diameter_m"],
        "tail_rotor_diameter_m": size["tail_rotor_diameter_m"],
        "d_value_m": review["turning_d_value_m"],
        "tip_speed_m_s": review["advance_ratio"]["tip_speed_m_s"],
        "v_lrc_kt": review["advance_ratio"]["v_lrc_kt"],
        "v_stall_kt": stall_limit_kt(review),  # below v_max_kt, which the installed power sets
        "v_max_kt": review["point"]["cruise"]["vmax_kt"],
        "altitude_m": CRUISE_ALTITUDE_M,
    }


def write_page_data(review: dict[str, Any], geometry: dict[str, Any], path: Path) -> Path:
    """Write the page data (compact JSON, 4 decimals) to ``path`` and return it.

    ``geometry`` is the content of ``team3_geometry.json``.
    """
    data = {"geometry": geometry, "flight": flight_rows(review), "facts": _facts(review)}
    rounded = json.loads(json.dumps(data), parse_float=lambda s: round(float(s), _DECIMALS))
    text = json.dumps(rounded, separators=(",", ":"), allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8")
    return path
