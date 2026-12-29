"""Hover model against the measured hover power of the UH-60A (SI; coefficients dimensionless).

Tethered-hover tests give the power coefficient of the whole aircraft as a fit of the weight
coefficient [Bousman2001, Table 2 and Eqs. 4-6]:

    C_P = a_0 + a_1 C_W^1.5 + a_2 C_W^3,

out of ground effect, wind below 3 kt, C_P from the shaft power of both engines and C_W from the
weight plus the tether force. Two groups of tests differ by about 3 % in power and the reason is
not known: aircraft without wing-store fairings (Nagata 1981) and with them (Marshall 1985).
Equation (4) prints a_0 = 6.0892e-6; Table 2 and Figure 1 show that the exponent is -5.

Two corrections of [Shinoda2002] lead from the aircraft to the rotor: the rotor lifts the weight
and the download, C_T = C_W / (1 - k), and the main-rotor shaft takes 0.87 of the engine power
(mean of the UH-60A Airloads flights). k falls from 4.5 % at C_T/sigma 0.05 to 3.0 % at 0.10
[Bousman2001, model test of Balch].
"""

import math
from dataclasses import asdict, dataclass
from typing import Any

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.units import M_PER_FT
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.blade_design import UH60A_TIP
from rotorcraft.core.hover import hover_bemt
from rotorcraft.core.rotor import RotorDesign

__all__ = [
    "CW_RANGE",
    "MEASURED_FITS",
    "HoverCheck",
    "download_fraction",
    "hover_check",
    "hover_validation",
    "measured_engine_cp",
    "uh60a_rotor",
]

# (a_0, a_1, a_2) up to C_W = 0.0070 and above it [Bousman2001, Table 2]
_BREAK_CW = 0.0070
MEASURED_FITS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "without_fairings": ((6.0891e-5, 1.0304, 0.0), (6.0891e-5, 1.0304, 0.0)),
    "with_fairings": ((8.0647e-5, 1.02707, 0.0), (2.57292e-4, 0.42384, 515.0)),
}
# Thrust range of the comparison, C_W. The fits are not used outside it.
CW_RANGE = (0.0055, 0.0085)
_CHECK_CW = (0.0055, 0.0060, 0.0065, 0.0070, 0.0075, 0.0080, 0.0085)
_ROTOR_SHARE = 0.87  # main-rotor shaft power / engine power [Shinoda2002]
_DOWNLOAD = ((0.05, 0.045), (0.10, 0.030))  # (C_T/sigma, download / thrust) [Bousman2001]
_BLADES, _RADIUS_FT, _RPM, _TWIST_DEG = 4, 26.83, 258.0, -18.0  # [Shinoda2002, Table 1]
_SOLIDITY = 0.0826  # [Shinoda2002, Table 1]
_TEST_DENSITY_ALTITUDE_M = 2160.0 * M_PER_FT  # density altitude of the tests without fairings


@dataclass(frozen=True)
class HoverCheck:
    """One thrust of the comparison (dimensionless; powers are main-rotor shaft C_P)."""

    cw: float
    ct_sigma: float
    fm_model: float
    fm_without_fairings: float
    fm_with_fairings: float

    @property
    def excess_without_fairings(self) -> float:
        """Model power over the measurement without wing-store fairings, minus one."""
        return self.fm_without_fairings / self.fm_model - 1.0

    @property
    def excess_with_fairings(self) -> float:
        """Model power over the measurement with wing-store fairings, minus one."""
        return self.fm_with_fairings / self.fm_model - 1.0


def uh60a_rotor() -> RotorDesign:
    """UH-60A main rotor with the airfoils, drag, root cut-out and factors of the Team 3 model.

    The blade twist is taken as linear and the tip has the 20 deg sweep without anhedral.
    """
    radius = _RADIUS_FT * M_PER_FT
    root_cut = RotorDesign.root_cut
    chord = _SOLIDITY * math.pi * radius / _BLADES
    return RotorDesign(
        blades=_BLADES,
        radius_m=radius,
        rpm=_RPM,
        twist_deg=_TWIST_DEG,
        c_eq_m=chord * (1.0 - root_cut**3),  # thrust-weighted chord of a constant-chord blade
        taper=1.0,
        tip=UH60A_TIP,
    )


def measured_engine_cp(cw: float, fit: str) -> float:
    """Engine shaft power coefficient of the aircraft in hover out of ground effect."""
    if not CW_RANGE[0] <= cw <= CW_RANGE[1]:
        raise ModelInputError(f"C_W must be within {CW_RANGE}, got {cw}")
    if fit not in MEASURED_FITS:
        raise ModelInputError(f"unknown fit {fit!r}")
    a0, a1, a2 = MEASURED_FITS[fit][cw > _BREAK_CW]
    return a0 + a1 * math.sqrt(cw) ** 3 + a2 * cw**3


def download_fraction(cw_sigma: float) -> float:
    """Download over rotor thrust of the UH-60A at a weight coefficient over solidity."""
    (s0, k0), (s1, k1) = _DOWNLOAD
    return k0 + (k1 - k0) * (cw_sigma - s0) / (s1 - s0)


def hover_check(cw: float) -> HoverCheck:
    """Compare the hover model with both groups of measurements at one weight coefficient.

    Parameters
    ----------
    cw : float
        Weight (plus tether) coefficient W / (rho A (Omega R)^2), inside ``CW_RANGE``.
    """
    measured = {name: _ROTOR_SHARE * measured_engine_cp(cw, name) for name in MEASURED_FITS}
    rotor, atmos = uh60a_rotor(), hot_day(_TEST_DENSITY_ALTITUDE_M, 0.0)
    ct = cw / (1.0 - download_fraction(cw / _SOLIDITY))
    force = atmos.density_kg_m3 * math.pi * rotor.radius_m**2 * rotor.tip_speed_m_s**2
    state = hover_bemt(rotor, atmos, ct * force)
    model = 1000.0 * (state.induced_kw + state.profile_kw) / (force * rotor.tip_speed_m_s)
    ideal = ct**1.5 / math.sqrt(2.0)
    return HoverCheck(
        cw,
        ct / _SOLIDITY,
        ideal / model,
        ideal / measured["without_fairings"],
        ideal / measured["with_fairings"],
    )


def hover_validation() -> list[dict[str, Any]]:
    """Comparison over the whole range, one row per weight coefficient."""
    return [
        {
            **asdict(row),
            "excess_without_fairings": row.excess_without_fairings,
            "excess_with_fairings": row.excess_with_fairings,
        }
        for row in map(hover_check, _CHECK_CW)
    ]
