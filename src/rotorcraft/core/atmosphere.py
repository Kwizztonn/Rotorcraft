"""Hot-day ISA atmosphere (SI units).

The RFP fixes ISA+15 °C for every mission segment [BellVFS2026RFP, §2.3].
Pressure follows the ISA troposphere; temperature is the ISA value plus the
offset. Density from the ideal-gas law, speed of sound a = sqrt(gamma R T).
"""

import math
from typing import NamedTuple

from rotorcraft.common.constants import (
    DELTA_ISA_K,
    G_M_S2,
    GAMMA_AIR,
    LAPSE_ISA_K_M,
    P0_ISA_PA,
    R_AIR_J_KG_K,
    T0_ISA_K,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = ["Atmosphere", "hot_day"]

_TROPOPAUSE_M = 11_000.0


class Atmosphere(NamedTuple):
    """Air state at one altitude.

    Attributes
    ----------
    density_kg_m3 : float
        Air density.
    sound_speed_m_s : float
        Speed of sound.
    pressure_pa : float
        Static pressure.
    temperature_k : float
        Static temperature.
    """

    density_kg_m3: float
    sound_speed_m_s: float
    pressure_pa: float
    temperature_k: float


def hot_day(altitude_m: float, delta_isa_k: float = DELTA_ISA_K) -> Atmosphere:
    """Return density and speed of sound at a pressure altitude.

    Parameters
    ----------
    altitude_m : float
        Pressure altitude, 0 to 11 000 m.
    delta_isa_k : float
        Temperature offset from ISA, K (RFP: +15).

    Returns
    -------
    Atmosphere
        rho = p / (R T), a = sqrt(gamma R T), p and T with
        p = p0 (T_ISA / T0)^(g / (R L)) and T = T_ISA + dT [ICAO1993Doc7488].
    """
    if not 0.0 <= altitude_m <= _TROPOPAUSE_M:
        raise ModelInputError(f"altitude {altitude_m} m outside the troposphere model")
    t_isa = T0_ISA_K - LAPSE_ISA_K_M * altitude_m
    pressure = P0_ISA_PA * (t_isa / T0_ISA_K) ** (G_M_S2 / (R_AIR_J_KG_K * LAPSE_ISA_K_M))
    temperature = t_isa + delta_isa_k
    return Atmosphere(
        pressure / (R_AIR_J_KG_K * temperature),
        math.sqrt(GAMMA_AIR * R_AIR_J_KG_K * temperature),
        pressure,
        temperature,
    )
