"""Component weight checks: AFDD (NDARC) equations and lecture regressions.

The AFDD statistical weight equations are evaluated in their native US units
(lb, ft, hp, rpm) [Johnson2022NDARC, Appendix A §29-7; Johnson2012NDARC,
§19-7]; inputs are converted at this boundary only and outputs returned in kg.

* Gearbox + rotor shaft (AFDD83):
  W = 57.72 P^0.8195 f_Q^0.0680 N_gb^0.0663 (N_eng/1000)^0.0369 / N_rotor^0.6379
* Drive shafts (AFDD82):
  W = 1.166 Q^0.3828 x_hub^1.0455 N_ds^0.3909 (0.01 f_P)^0.2693, Q = P / N_rotor
* Rotor brake: W = 0.000871 W_blade (0.01 V_tip)^2
* Blades / hub (AFDD): W_b = 0.02606 N_b^0.6592 R^1.3371 c^0.9959 V_tip^0.6682 nu^2.5279,
  W_h = 0.003722 N_b^0.2807 R^1.5377 V_tip^0.4290 nu^2.1414 W_b^0.5505
* Lecture regression for the transmission: W = 0.3507 P - 106.31 (kg, kW)
  [UUM527E-Propulsion, p. 9]; the lecture puts the propulsion group (engines,
  transmission, gearboxes, lubricants) near 25 % of gross weight (p. 1).
"""

import math
from dataclasses import dataclass

from rotorcraft.common.constants import MR_HINGE_OFFSET_M
from rotorcraft.common.units import KG_PER_LB, M_PER_FT, W_PER_HP

__all__ = [
    "DriveInputs",
    "DriveWeights",
    "RotorWeights",
    "drive_weights",
    "hinge_offset_ratio",
    "lecture_transmission_kg",
    "rotor_weights",
    "torque_nm",
]

_FLAP_FREQUENCY_NDARC = 1.04  # nu_beta used in the AFDD blade/hub equations
_LECTURE_SLOPE_KG_KW = 0.3507
_LECTURE_INTERCEPT_KG = -106.31


@dataclass(frozen=True)
class DriveInputs:
    """Inputs of the AFDD drive-system equations (SI).

    Attributes
    ----------
    power_limit_kw : float
        Drive-system power limit P_DSlimit (AEO MCP used as proxy).
    engine_rpm, rotor_rpm, tail_rpm : float
        Engine output, main rotor and tail rotor speeds.
    gearboxes, drive_shafts : int
        N_gb (MGB, IGB, TGB) and N_ds (intermediate shafts).
    tail_torque_share_pct : float
        Second-rotor torque share f_Q, percent (NDARC typical 3).
    shaft_length_m : float
        Main-to-tail shaft length x_hub.
    blade_mass_kg : float
        Total blade mass (for the rotor brake).
    tip_speed_m_s : float
        Main rotor tip speed.
    """

    power_limit_kw: float
    engine_rpm: float
    rotor_rpm: float
    tail_rpm: float
    gearboxes: int
    drive_shafts: int
    tail_torque_share_pct: float
    shaft_length_m: float
    blade_mass_kg: float
    tip_speed_m_s: float


@dataclass(frozen=True)
class DriveWeights:
    """AFDD drive-system breakdown, kg."""

    gearbox_and_rotor_shaft_kg: float
    drive_shafts_kg: float
    rotor_brake_kg: float

    @property
    def total_kg(self) -> float:
        """Sum of the three drive items, kg."""
        return self.gearbox_and_rotor_shaft_kg + self.drive_shafts_kg + self.rotor_brake_kg


def drive_weights(inp: DriveInputs) -> DriveWeights:
    """Evaluate AFDD83 / AFDD82 drive weights [Johnson2022NDARC, App. A §29-7.4]."""
    hp = inp.power_limit_kw * 1000.0 / W_PER_HP
    f_q = inp.tail_torque_share_pct
    gearbox_lb = (
        57.72
        * hp**0.8195
        * f_q**0.0680
        * inp.gearboxes**0.0663
        * (inp.engine_rpm / 1000.0) ** 0.0369
        / inp.rotor_rpm**0.6379
    )
    f_p = f_q * inp.tail_rpm / inp.rotor_rpm  # power share, percent
    shafts_lb = (
        1.166
        * (hp / inp.rotor_rpm) ** 0.3828
        * (inp.shaft_length_m / M_PER_FT) ** 1.0455
        * inp.drive_shafts**0.3909
        * (0.01 * f_p) ** 0.2693
    )
    brake_lb = (
        0.000871 * (inp.blade_mass_kg / KG_PER_LB) * (0.01 * inp.tip_speed_m_s / M_PER_FT) ** 2
    )
    return DriveWeights(gearbox_lb * KG_PER_LB, shafts_lb * KG_PER_LB, brake_lb * KG_PER_LB)


@dataclass(frozen=True)
class RotorWeights:
    """AFDD main rotor blade and hub weights, kg (all blades)."""

    blades_kg: float
    hub_kg: float


def rotor_weights(
    blades: int, radius_m: float, chord_m: float, tip_speed_m_s: float
) -> RotorWeights:
    """AFDD blade and hub weight equations [Johnson2012NDARC, §19-7.1]."""
    r_ft, c_ft, v_ft = radius_m / M_PER_FT, chord_m / M_PER_FT, tip_speed_m_s / M_PER_FT
    nu = _FLAP_FREQUENCY_NDARC
    blade_lb = 0.02606 * blades**0.6592 * r_ft**1.3371 * c_ft**0.9959 * v_ft**0.6682 * nu**2.5279
    hub_lb = 0.003722 * blades**0.2807 * r_ft**1.5377 * v_ft**0.4290 * nu**2.1414 * blade_lb**0.5505
    return RotorWeights(blade_lb * KG_PER_LB, hub_lb * KG_PER_LB)


def lecture_transmission_kg(rated_power_kw: float) -> float:
    """Lecture linear regression W = 0.3507 P - 106.31 (kg, kW) [UUM527E-Propulsion, p. 9]."""
    return _LECTURE_SLOPE_KG_KW * rated_power_kw + _LECTURE_INTERCEPT_KG


def hinge_offset_ratio(radius_m: float) -> float:
    """Flap/lag hinge offset e = r_hinge / R for the UH-60A-scaled hub."""
    return MR_HINGE_OFFSET_M / radius_m


def torque_nm(power_kw: float, rpm: float) -> float:
    """Shaft torque Q = P / Omega, N m."""
    return power_kw * 1000.0 / (rpm * 2.0 * math.pi / 60.0)
