"""Operating limits from the textbooks: vortex ring, vertical autorotation, tail-drive torque.

SI units throughout (N, kg/m^3, m^2, m/s, kW, N m).

- Hover induced velocity v_h = sqrt(T / (2 rho A)) [Leishman2006, Ch. 2].
- Vortex-ring roughness between 0.23 v_h and 1.25 v_h of vertical descent; it is
  avoided with 10-25 kt of forward speed [Prouty1990, Ch. 2].
- Steady vertical autorotation rate of descent about 2 v_h (Castles and Gray
  test data, 1.97 v_h at -10 deg twist) [Prouty1990, Ch. 2, Fig. 2.13].
- Tail-rotor drive designed for about twice the largest hover tail-rotor torque
  [Prouty1990, p. 116].
- Quick maximum-speed estimate V_max ~ (P / (rho f))^(1/3): parasite power 0.5 rho V^3 f
  taken as half of the available power [Seddon2011, Ch. 7, Eqs. 7.14-7.15].
"""

import math

from rotorcraft.common.constants import (
    TAIL_DRIVE_TORQUE_FACTOR,
    TAIL_RPM,
    VERTICAL_AUTOROTATION_VH,
    VRS_END_VH,
    VRS_ONSET_VH,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = ["hover_induced_velocity_m_s", "ops_limits", "seddon_vmax_m_s"]


def _positive(name: str, value: float) -> None:
    if not (math.isfinite(value) and value > 0.0):
        raise ModelInputError(f"{name} must be positive and finite, got {value}")


def hover_induced_velocity_m_s(thrust_n: float, density: float, area_m2: float) -> float:
    """Ideal hover induced velocity v_h = sqrt(T / (2 rho A)), m/s [Leishman2006, Ch. 2]."""
    for name, value in (("thrust", thrust_n), ("density", density), ("area", area_m2)):
        _positive(name, value)
    return math.sqrt(thrust_n / (2.0 * density * area_m2))


def ops_limits(
    thrust_n: float, density: float, area_m2: float, tail_hover_kw: float
) -> dict[str, float]:
    """Descent limits in hover and the tail-drive design torque.

    Parameters
    ----------
    thrust_n, density, area_m2 : float
        Hover thrust (N), air density (kg/m^3) and disk area (m^2).
    tail_hover_kw : float
        Largest hover tail-rotor shaft power, kW, at ``TAIL_RPM``.

    Returns
    -------
    dict
        v_h, the vortex-ring band and the vertical autorotation descent (m/s);
        hover and design tail-drive torque (N m).
    """
    if not (math.isfinite(tail_hover_kw) and tail_hover_kw >= 0.0):
        raise ModelInputError(f"tail power must be non-negative and finite, got {tail_hover_kw}")
    v_h = hover_induced_velocity_m_s(thrust_n, density, area_m2)
    q_tail = tail_hover_kw * 1000.0 / (TAIL_RPM * 2.0 * math.pi / 60.0)
    return {
        "v_h_m_s": v_h,
        "vrs_low_m_s": VRS_ONSET_VH * v_h,
        "vrs_high_m_s": VRS_END_VH * v_h,
        "autorotation_vertical_m_s": VERTICAL_AUTOROTATION_VH * v_h,
        "tail_hover_torque_nm": q_tail,
        "tail_drive_design_torque_nm": TAIL_DRIVE_TORQUE_FACTOR * q_tail,
    }


def seddon_vmax_m_s(power_kw: float, density: float, drag_area_m2: float) -> float:
    """Approximate maximum speed V = (P / (rho f))^(1/3), m/s [Seddon2011, Eqs. 7.14-7.15].

    It takes the parasite power rho V^3 f / 2 as half of the available power, so it is a
    rough check on the trimmed V_max, not a replacement.
    """
    for name, value in (("power", power_kw), ("density", density), ("drag area", drag_area_m2)):
        _positive(name, value)
    return float((power_kw * 1000.0 / (density * drag_area_m2)) ** (1.0 / 3.0))
