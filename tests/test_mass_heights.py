"""Heights of the empty-mass groups against the drawing, and the overturn angle (ADR 0034)."""

import math

import numpy as np
import pytest

from rotorcraft.common.constants import (
    CABIN_FLOOR_Z_M,
    CABIN_HEIGHT_M,
    DEFAULT_CG_Z_M,
    ENGINE_DIAMETER_M,
    ENGINE_Z_M,
    FIN_OUTLINE_M,
    FUEL_TANK_BOX_M,
    FUSELAGE_STATIONS_M,
    HORIZONTAL_TAIL_Z_M,
    MAIN_GEAR_TRACK_M,
    MAIN_GEAR_TRUNNION_Z_M,
    MAIN_GEAR_X_M,
    MGB_BOX_M,
    MR_HUB_HEIGHT_M,
    SPONSON_SKIN_X_M,
    TAIL_HUB_HEIGHT_M,
    WHEELBASE_M,
)
from rotorcraft.core.mass import TEAM_GROUPS, MassGroup, cg_envelope
from rotorcraft.core.skin import body_skin, sponson_skin

Z = [g.z_m for g in TEAM_GROUPS]
# AFDD masses at 9 614 kg in the order of TEAM_GROUPS (group report, Appendix C); 1 kg rounding
AFDD_KG = (1259, 837, 68, 1024, 690, 308, 168, 391, 490, 570, 385, 165)
OVERTURN_LIMIT_DEG = 63.0  # Raymer (2018) Ch. 11, land-based aircraft


def _skin_centre(grid: np.ndarray) -> tuple[float, float]:
    """Area and mean height of a skin grid (station, point, xyz)."""
    p, q, r, s = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    area = 0.5 * np.linalg.norm(np.cross(r - p, s - q), axis=-1)
    height = 0.25 * (p + q + r + s)[..., 2]
    return float(area.sum()), float((area * height).sum() / area.sum())


def _overturn_deg(x_cg: float, z_cg: float) -> float:
    """Angle at the line from the nose wheel to one main wheel, Raymer (2018) Ch. 11."""
    line = math.atan(0.5 * MAIN_GEAR_TRACK_M / WHEELBASE_M)
    arm = (WHEELBASE_M - (MAIN_GEAR_X_M - x_cg)) * math.sin(line)
    return math.degrees(math.atan(z_cg / arm))


def test_fuselage_height_is_the_centre_of_the_drawn_shell() -> None:
    x = np.linspace(FUSELAGE_STATIONS_M[0][0], FUSELAGE_STATIONS_M[-1][0], 400)
    body_m2, body_z = _skin_centre(body_skin(x))
    side_m2, side_z = _skin_centre(sponson_skin(np.linspace(*SPONSON_SKIN_X_M[::3], 100)))
    # both sponsons; their inner faces lie inside the body and are half of a thin box
    shell = np.average([body_z, side_z], weights=[body_m2, side_m2])
    fin = np.mean([z for _, z in FIN_OUTLINE_M])
    # AFDD parts of the group: shell 1 132, crash protection 68, stabiliser 31, fin 27 kg
    height = np.average(
        [shell, CABIN_FLOOR_Z_M, HORIZONTAL_TAIL_Z_M, fin], weights=[1132, 68, 31, 27]
    )
    assert Z[0] == pytest.approx(height, abs=0.05)  # 0.05 m on this group moves the CG by 7 mm


def test_group_heights_lie_inside_their_drawn_parts() -> None:
    assert Z[1] == MR_HUB_HEIGHT_M
    assert Z[2] == TAIL_HUB_HEIGHT_M
    assert MGB_BOX_M[2] < Z[3] < MGB_BOX_M[3]
    assert abs(Z[4] - ENGINE_Z_M) < 0.5 * ENGINE_DIAMETER_M
    assert 0.0 < Z[5] < MAIN_GEAR_TRUNNION_Z_M
    assert FUEL_TANK_BOX_M[4] < Z[6] < FUEL_TANK_BOX_M[5]
    assert CABIN_FLOOR_Z_M < Z[9] < CABIN_FLOOR_Z_M + CABIN_HEIGHT_M


def test_cg_height_and_overturn_angle_stay_inside_the_limit() -> None:
    groups = [
        MassGroup(g.name, float(kg), g.x_m, g.z_m)
        for g, kg in zip(TEAM_GROUPS, AFDD_KG, strict=True)
    ]
    full = cg_envelope(groups, 16, [("TO", 9613.9)], 1229.0)[0]
    # 1 cm: the default height is rounded to 0.1 m of a hand sum of 2.196 m
    assert full.z_m == pytest.approx(DEFAULT_CG_Z_M, abs=0.01)
    assert _overturn_deg(full.x_min_m, full.z_m) == pytest.approx(59.2, abs=0.1)  # hand value
    empty_kg = sum(AFDD_KG)
    light = cg_envelope(groups, 0, [("light", empty_kg + 181.0 + 302.0)], 302.0)[0]
    assert full.z_m < light.z_m
    assert 60.0 < _overturn_deg(light.x_min_m, light.z_m) < OVERTURN_LIMIT_DEG
