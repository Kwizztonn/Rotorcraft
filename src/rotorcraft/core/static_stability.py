"""Stick-fixed static stability in pitch and yaw (SI units; moments per radian).

A small upward gust or a change of the angle of attack alpha at constant speed,
with fixed controls, changes the pitching moment about the CG by dM/dalpha
(nose up positive; stable when negative). For the rotor, the perturbation
derivatives of [Bramwell2001, Ch. 5, eqs. (5.77)-(5.80)] apply, with
k = 8 mu / (8 mu + a s) for the change of the induced velocity:

    d(t_c)/dw = (a/4) k,   d(a_1)/dw = 2 mu k / (1 - mu^2/2),
    d(h_c)/dw = (a/4) k (a_1/2 - mu theta_0 + mu lambda_D / (1 - mu^2/2)),

w = V dalpha / (Omega R), forces divided by rho s A (Omega R)^2. They act at the
hub: thrust times its arm to the CG, thrust tilt and H-force times the hub
height, and the hub stiffness times the flapping. The fuselage and the tail
surfaces follow [Prouty1990, Ch. 8]; surface lift slope of
[Raymer2018, eq. (12.6)] without sweep and compressibility.

Not included: speed stability, damping, dynamic modes and the automatic flight
control system. The trim neglects the airframe moments, as ``flapping_trim`` does.
"""

import math
from dataclasses import dataclass
from typing import Any, NamedTuple

import numpy as np

from rotorcraft.common.constants import (
    CRUISE_ALTITUDE_M,
    FIN_OUTLINE_M,
    FUSELAGE_DOWNWASH_SLOPE,
    FUSELAGE_PITCH_SLOPE_PER_RAD,
    FUSELAGE_STATIONS_M,
    FUSELAGE_YAW_SLOPE_PER_RAD,
    HORIZONTAL_TAIL_AREA_M2,
    HORIZONTAL_TAIL_ASPECT,
    HORIZONTAL_TAIL_LE_X_M,
    KNOT_M_S,
    MR_HINGE_OFFSET_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    POLAR_LIFT_SLOPE_PER_RAD,
    ROTOR_DOWNWASH_AT_TAIL,
    STABILISER_DYNAMIC_PRESSURE_RATIO,
    TAIL_ARM_M,
    TAIL_WIND_EFFECTIVENESS,
    VERTICAL_TAIL_AREA_M2,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.aircraft import AircraftModel, TailRotor, level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.dynamics import flapping_trim, hub_stiffness_nm_rad
from rotorcraft.core.layout import body_length_m, stabiliser_planform_m
from rotorcraft.core.rotor_review import blade_model
from rotorcraft.core.sizing import SizedDesign

__all__ = [
    "PitchStiffness",
    "RotorDerivatives",
    "YawStiffness",
    "induced_factor",
    "pitch_stiffness",
    "rotor_derivatives",
    "stability_review",
    "surface_lift_slope",
    "yaw_stiffness",
]

_SPEEDS_KT = (60.0, 80.0, 100.0, 135.0)  # V_LRC is added as the fastest case


@dataclass(frozen=True)
class PitchStiffness:
    """dM/dalpha about the CG by source, N m/rad (nose up positive, stable when negative)."""

    thrust_offset: float
    thrust_tilt: float
    h_force: float
    hub: float
    fuselage: float
    stabiliser: float

    @property
    def total(self) -> float:
        """Sum of all sources, N m/rad."""
        return (
            self.thrust_offset
            + self.thrust_tilt
            + self.h_force
            + self.hub
            + self.fuselage
            + self.stabiliser
        )

    @property
    def neutral_area_ratio(self) -> float:
        """Stabiliser area for dM/dalpha = 0 over the present area (same arm and aspect ratio)."""
        return (self.stabiliser - self.total) / self.stabiliser


class YawStiffness(NamedTuple):
    """dN/dbeta about the CG by source, N m/rad (weathercock stable when positive)."""

    tail_rotor: float
    fin: float
    fuselage: float


class RotorDerivatives(NamedTuple):
    """Non-dimensional rotor derivatives with respect to the upward velocity w / (Omega R)."""

    thrust: float
    flapping: float
    h_force: float


def surface_lift_slope(aspect: float) -> float:
    """Low-speed lift slope of an unswept surface, 1/rad [Raymer2018, eq. (12.6)]."""
    if not aspect > 0.0:
        raise ModelInputError(f"aspect ratio must be positive, got {aspect}")
    return 2.0 * math.pi * aspect / (2.0 + math.sqrt(aspect**2 + 4.0))


def induced_factor(mu: float, solidity: float) -> float:
    """Part k of an upward gust that stays at the disc, k = 8 mu / (8 mu + a s)."""
    if not (mu > 0.0 and solidity > 0.0):
        raise ModelInputError(f"mu and solidity must be positive, got {mu}, {solidity}")
    return 8.0 * mu / (8.0 * mu + POLAR_LIFT_SLOPE_PER_RAD * solidity)


def rotor_derivatives(
    mu: float, solidity: float, thrust_coeff: float, disc_inflow: float
) -> RotorDerivatives:
    """Rotor derivatives in forward flight at constant pitch [Bramwell2001, eqs. (5.77)-(5.80)].

    Parameters
    ----------
    mu : float
        Advance ratio, 0 < mu < 1.
    solidity : float
        Rotor solidity s.
    thrust_coeff : float
        t_c = T / (rho s A (Omega R)^2).
    disc_inflow : float
        lambda_D = mu alpha_D - lambda_i, positive up through the disc.
    """
    if not mu < 1.0:
        raise ModelInputError(f"advance ratio must be below 1, got {mu}")
    k = induced_factor(mu, solidity)
    quarter = POLAR_LIFT_SLOPE_PER_RAD / 4.0
    den = 1.0 - mu**2 / 2.0
    # collective, inflow in the no-feathering plane and flapping of the trimmed rotor
    theta0, _, a1 = np.linalg.solve(
        np.array(
            [
                [quarter * 2.0 / 3.0 * (1.0 + 1.5 * mu**2), quarter, 0.0],
                [-8.0 / 3.0 * mu / den, -2.0 * mu / den, 1.0],
                [0.0, 1.0, mu],
            ]
        ),
        np.array([thrust_coeff, 0.0, disc_inflow]),
    )
    return RotorDerivatives(
        thrust=quarter * k,
        flapping=2.0 * mu * k / den,
        h_force=float(quarter * k * (a1 / 2.0 - mu * theta0 + mu * disc_inflow / den)),
    )


def _body_size_m() -> tuple[float, float, float]:
    """Largest width, largest height and length of the fuselage, m."""
    width = max(2.0 * s[1] for s in FUSELAGE_STATIONS_M)
    height = max(s[3] - s[2] for s in FUSELAGE_STATIONS_M)
    return width, height, body_length_m()


def pitch_stiffness(
    ac: AircraftModel, mass_kg: float, speed_m_s: float, x_cg_m: float, z_cg_m: float
) -> PitchStiffness:
    """dM/dalpha of the trimmed aircraft in level flight at the cruise altitude."""
    r = ac.rotor
    mu = speed_m_s / r.tip_speed_m_s
    solidity = r.equivalent_solidity
    rho = hot_day(CRUISE_ALTITUDE_M).density_kg_m3
    q = 0.5 * rho * speed_m_s**2
    k = induced_factor(mu, solidity)
    height = ac.hub_height_m - z_cg_m
    k_hub = hub_stiffness_nm_rad(
        r.blades,
        MR_HINGE_OFFSET_M / r.radius_m,
        r.radius_m,
        r.omega_rad_s,
        blade_model(r).first_moment_kg_m,
    )
    st = level_flight(ac, mass_kg, CRUISE_ALTITUDE_M, speed_m_s, 0.0, 0.0, x_cg_m, z_cg_m)
    flap_aft = flapping_trim(st, MR_MAST_TILT_DEG, k_hub, height).flap_aft_deg
    force = rho * solidity * r.disk_area_m2 * r.tip_speed_m_s**2
    thrust_coeff = st.thrust_n / force
    d = rotor_derivatives(
        mu,
        solidity,
        thrust_coeff,
        -mu * math.radians(st.pitch_deg) - solidity * thrust_coeff / (2.0 * mu),
    )
    arm = MR_HUB_STATION_M - x_cg_m + height * math.radians(MR_MAST_TILT_DEG - flap_aft)
    width, _, length = _body_size_m()
    wash = ROTOR_DOWNWASH_AT_TAIL * (1.0 - k) + FUSELAGE_DOWNWASH_SLOPE
    tail_arm = HORIZONTAL_TAIL_LE_X_M + stabiliser_planform_m()[0] / 4.0 - x_cg_m
    return PitchStiffness(
        thrust_offset=-arm * force * mu * d.thrust,
        thrust_tilt=height * st.thrust_n * mu * d.flapping,
        h_force=height * force * mu * d.h_force,
        hub=k_hub * mu * d.flapping,
        fuselage=q * FUSELAGE_PITCH_SLOPE_PER_RAD * width * length**2,
        stabiliser=-q
        * STABILISER_DYNAMIC_PRESSURE_RATIO
        * HORIZONTAL_TAIL_AREA_M2
        * surface_lift_slope(HORIZONTAL_TAIL_ASPECT)
        * (1.0 - wash)
        * tail_arm,
    )


def _fin_quarter_chord_x_m() -> float:
    """Quarter-chord station of the upper fin at its half height, m."""
    (x_root, _), (x_tip, _), (x_rear, _), _ = FIN_OUTLINE_M
    leading = (x_root + x_tip) / 2.0
    return leading + (x_rear - leading) / 4.0


def yaw_stiffness(tail: TailRotor, speed_m_s: float, x_cg_m: float) -> YawStiffness:
    """dN/dbeta at the cruise altitude: tail rotor, fin and fuselage [Prouty1990, Ch. 8].

    The aspect ratio of the fin is its height squared over its area, without
    credit for the tail boom as an end plate.
    """
    rho = hot_day(CRUISE_ALTITUDE_M).density_kg_m3
    q = 0.5 * rho * speed_m_s**2
    mu = speed_m_s / tail.tip_speed_m_s
    force = rho * tail.solidity * math.pi * tail.radius_m**2 * tail.tip_speed_m_s**2
    slope = POLAR_LIFT_SLOPE_PER_RAD / 4.0 * induced_factor(mu, tail.solidity)
    fin_height = FIN_OUTLINE_M[1][1] - FIN_OUTLINE_M[0][1]
    _, height, length = _body_size_m()
    return YawStiffness(
        tail_rotor=TAIL_WIND_EFFECTIVENESS
        * force
        * mu
        * slope
        * (MR_HUB_STATION_M + TAIL_ARM_M - x_cg_m),
        fin=q
        * STABILISER_DYNAMIC_PRESSURE_RATIO
        * VERTICAL_TAIL_AREA_M2
        * surface_lift_slope(fin_height**2 / VERTICAL_TAIL_AREA_M2)
        * (_fin_quarter_chord_x_m() - x_cg_m),
        fuselage=-q * FUSELAGE_YAW_SLOPE_PER_RAD * height * length**2,
    )


def stability_review(
    sized: SizedDesign, cases: list[tuple[float, list[float], float]], lrc_kt: float
) -> list[dict[str, Any]]:
    """Pitch and yaw stiffness for every (mass, CG stations, CG height) case and speed."""
    ac = sized.design.aircraft
    rows = []
    for mass, stations, z in cases:
        for x in dict.fromkeys(stations):
            for kt in (*_SPEEDS_KT, lrc_kt):
                pitch = pitch_stiffness(ac, mass, kt * KNOT_M_S, x, z)
                yaw = yaw_stiffness(ac.tail, kt * KNOT_M_S, x)
                rows.append(
                    {
                        "mass_kg": mass,
                        "x_cg_m": x,
                        "speed_kt": kt,
                        "pitch_nm_rad": {**pitch.__dict__, "total": pitch.total},
                        "neutral_area_m2": pitch.neutral_area_ratio * HORIZONTAL_TAIL_AREA_M2,
                        "yaw_nm_rad": {**yaw._asdict(), "total": sum(yaw)},
                    }
                )
    return rows
