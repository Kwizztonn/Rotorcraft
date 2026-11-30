"""Closed-form lecture relations used to cross-check the numerical models.

Hover, modified momentum theory [UUM527E-2, pp. 21, 27; Leishman2006, Ch. 2]:
    C_P = kappa C_T^(3/2) / sqrt(2) + sigma C_d0 / 8,
    FM  = (C_T^(3/2) / sqrt(2)) / C_P.
Forward flight, power coefficient [UUM527E-8, p. 3; Leishman2006, Ch. 5]:
    C_P = kappa C_T^2 / (2 sqrt(mu^2 + lambda^2)) + sigma C_d0 / 8 (1 + K mu^2)
          + 1/2 (f / A) mu^3,
with lambda from the Glauert relation in level flight.
"""

import math

import numpy as np

from rotorcraft.common.types import FloatArray

__all__ = ["forward_power_components", "hover_cp", "hover_fm"]

KAPPA_NOTES = 1.15
CD0_NOTES = 0.01
PROFILE_K_NOTES = 4.65


def hover_cp(
    ct: FloatArray, sigma: float, kappa: float = KAPPA_NOTES, cd0: float = CD0_NOTES
) -> FloatArray:
    """Hover power coefficient from modified momentum theory."""
    return np.asarray(kappa * ct**1.5 / math.sqrt(2.0) + sigma * cd0 / 8.0, dtype=np.float64)


def hover_fm(
    ct: FloatArray, sigma: float, kappa: float = KAPPA_NOTES, cd0: float = CD0_NOTES
) -> FloatArray:
    """Figure of merit FM = C_P,ideal / C_P from the modified momentum theory."""
    return np.asarray(ct**1.5 / math.sqrt(2.0) / hover_cp(ct, sigma, kappa, cd0), dtype=np.float64)


def forward_power_components(
    thrust_n: float,
    density: float,
    area_m2: float,
    tip_speed_m_s: float,
    sigma: float,
    drag_area_m2: float,
    speed_m_s: FloatArray,
) -> dict[str, FloatArray]:
    """Induced, profile and parasite power from the lecture equation, kW.

    Induced velocity from Glauert, v_i^2 = 2 v_h^4 / (sqrt(V^4 + 4 v_h^4) + V^2).
    """
    v = np.asarray(speed_m_s, dtype=np.float64)
    vh2 = thrust_n / (2.0 * density * area_m2)
    vi = np.sqrt(2.0 * vh2**2 / (np.sqrt(v**4 + 4.0 * vh2**2) + v**2))
    mu = v / tip_speed_m_s
    scale = density * area_m2 * tip_speed_m_s**3 / 1000.0
    return {
        "induced": KAPPA_NOTES * thrust_n * vi / 1000.0,
        "profile": sigma * CD0_NOTES / 8.0 * (1.0 + PROFILE_K_NOTES * mu**2) * scale,
        "parasite": 0.5 * density * drag_area_m2 * v**3 / 1000.0,
    }
