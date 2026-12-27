"""Level-flight power balance of the complete aircraft (main + tail rotor).

Steady, unaccelerated flight with the fuselage level. Forces:
airframe drag D = q f (forward/rear areas), side force Y = q S_y,
hover download 3 % W decaying with exp(-(V/25)^2). The main rotor thrust
vector balances weight, download, drag, side force and tail-rotor thrust
[Leishman2006, Ch. 5]. Main rotor shaft power
P_MR = P_i + P_0 + D V + W V_c; torque Q = P_MR / Omega. Tail-rotor thrust
T_TR = (Q + N_wind) / l_TR; tail power from momentum theory with an
effective figure of merit (Rev2 calibration). Installed power

    P_inst = (P_MR + P_TR) / eta_drive + P_acc.
"""

import math
from dataclasses import dataclass, field

from rotorcraft.common.constants import (
    ACCESSORY_POWER_KW,
    DEFAULT_CG_X_M,
    DEFAULT_CG_Z_M,
    DELTA_ISA_K,
    DOWNLOAD_DECAY_SPEED_M_S,
    DOWNLOAD_FRACTION,
    DRIVELINE_EFFICIENCY,
    G_M_S2,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    REV31_HUB_HEIGHT_M,
    SIDE_AREA_M2,
    SIDE_FORCE_HEIGHT_M,
    TAIL_ARM_M,
    TAIL_BLADES,
    TAIL_CHORD_M,
    TAIL_CT_SIGMA_LIMIT,
    TAIL_DIAMETER_M,
    TAIL_FIGURE_OF_MERIT,
    TAIL_HUB_HEIGHT_M,
    TAIL_INCREMENT_KG,
    TAIL_LATERAL_OFFSET_M,
    TAIL_PROFILE_CD0,
    TAIL_REFERENCE_RADIUS_M,
    TAIL_RPM,
    TAIL_THRUST_SEED_N,
    YAW_MOMENT_VOLUME_M3,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.drag import forward_drag_area_m2, rearward_drag_area_m2
from rotorcraft.core.forward import forward_bet
from rotorcraft.core.hover import RotorState
from rotorcraft.core.layout import mast_extension_drag_m2
from rotorcraft.core.rotor import RotorDesign

__all__ = ["AircraftModel", "LevelFlight", "TailRotor", "d_value_m", "level_flight", "tip_gap_m"]

_COUPLING_PASSES = 3


@dataclass(frozen=True)
class TailRotor:
    """Tail rotor parameters.

    Attributes
    ----------
    diameter_m : float
        Tail rotor diameter.
    added_mass_kg : float
        Empty-mass increment relative to the 3.10 m sizing reference.
    profile_increment : bool
        Add the profile power of the larger disc relative to the reference radius.
    """

    diameter_m: float = TAIL_DIAMETER_M
    added_mass_kg: float = TAIL_INCREMENT_KG
    profile_increment: bool = True

    def __post_init__(self) -> None:
        """Validate the diameter."""
        if self.diameter_m <= 0.0:
            raise ModelInputError(f"tail diameter must be positive, got {self.diameter_m}")

    @property
    def radius_m(self) -> float:
        """Tail rotor radius, m."""
        return self.diameter_m / 2.0

    @property
    def solidity(self) -> float:
        """Tail rotor solidity N_b c / (pi R)."""
        return TAIL_BLADES * TAIL_CHORD_M / (math.pi * self.radius_m)

    @property
    def tip_speed_m_s(self) -> float:
        """Tail rotor tip speed, m/s."""
        return TAIL_RPM * 2.0 * math.pi / 60.0 * self.radius_m

    def capacity_n(self, density: float) -> float:
        """Nominal thrust capacity T_max = (C_T/sigma)_max sigma rho A (Omega R)^2, N."""
        area = math.pi * self.radius_m**2
        return density * area * self.tip_speed_m_s**2 * self.solidity * TAIL_CT_SIGMA_LIMIT

    def power_kw(self, thrust_n: float, density: float) -> float:
        """Tail rotor shaft power for a thrust, kW.

        P = T sqrt(T / (2 rho A)) / FM_eff, with FM_eff = 0.70 calibrated at
        R_ref = 1.55 m; for other radii the profile-power difference
        rho A (Omega R)^3 sigma C_d0 / 8 between R and R_ref is added
        [Leishman2006, Ch. 2-3 for the profile term].
        """
        area = math.pi * self.radius_m**2
        induced = thrust_n * math.sqrt(thrust_n / (2.0 * density * area)) / TAIL_FIGURE_OF_MERIT
        extra = 0.0
        if self.profile_increment:
            extra = _tail_profile_w(self.radius_m, density) - _tail_profile_w(
                TAIL_REFERENCE_RADIUS_M, density
            )
        return (induced + extra) / 1000.0


def _tail_profile_w(radius_m: float, density: float) -> float:
    """Tail profile power rho A (Omega R)^3 sigma C_d0 / 8, W."""
    sigma = TAIL_BLADES * TAIL_CHORD_M / (math.pi * radius_m)
    tip = TAIL_RPM * 2.0 * math.pi / 60.0 * radius_m
    return density * math.pi * radius_m**2 * tip**3 * sigma * TAIL_PROFILE_CD0 / 8.0


def d_value_m(main_radius_m: float, tail_radius_m: float, tail_arm_m: float = TAIL_ARM_M) -> float:
    """Rotors-turning length D = R + hypot(l_TR + R_TR, y_TR), m [BellVFS2026RFP, §2.2]."""
    return main_radius_m + math.hypot(tail_arm_m + tail_radius_m, TAIL_LATERAL_OFFSET_M)


def tip_gap_m(main_radius_m: float, tail_radius_m: float, tail_arm_m: float = TAIL_ARM_M) -> float:
    """Return the static main-rotor tip to tail-disc gap l_TR - R - R_TR, m."""
    return tail_arm_m - main_radius_m - tail_radius_m


@dataclass(frozen=True)
class AircraftModel:
    """Aircraft = main rotor design + tail rotor + hub height above the ground line, m.

    A hub above the Rev3.1 one needs a mast extension; its drag area adds to the
    airframe drag and side areas (``layout.mast_extension_drag_m2``).
    """

    rotor: RotorDesign = field(default_factory=RotorDesign)
    tail: TailRotor = field(default_factory=TailRotor)
    hub_height_m: float = MR_HUB_HEIGHT_M

    def __post_init__(self) -> None:
        """Validate the hub height (no mast shorter than the Rev3.1 one)."""
        if self.hub_height_m < REV31_HUB_HEIGHT_M:
            raise ModelInputError(
                f"hub height {self.hub_height_m} m is below the {REV31_HUB_HEIGHT_M} m mast base"
            )

    @property
    def mast_extension_m(self) -> float:
        """Mast length added above the Rev3.1 hub, m."""
        return self.hub_height_m - REV31_HUB_HEIGHT_M


@dataclass(frozen=True)
class LevelFlight:
    """Trimmed level-flight state (powers in kW, forces in N, angles in deg)."""

    installed_kw: float
    induced_kw: float
    profile_kw: float
    parasite_kw: float
    climb_kw: float
    tail_kw: float
    main_shaft_kw: float
    thrust_n: float
    tail_thrust_n: float
    torque_nm: float
    wind_yaw_moment_nm: float
    tilt_deg: float
    roll_deg: float
    pitch_deg: float
    hub_pitch_moment_nm: float
    hub_roll_moment_nm: float
    ct_sigma: float
    rotor: RotorState


_FORWARD_DRAG_M2 = forward_drag_area_m2()  # Prouty Ch. 4 build-up at the design MGW (ADR 0020)
_REARWARD_DRAG_M2 = rearward_drag_area_m2()


@dataclass(frozen=True)
class _Airloads:
    fx: float
    fy: float
    yaw: float
    fz: float


def _airloads(density: float, mass_kg: float, u: float, v: float, mast_m2: float) -> _Airloads:
    """Airframe drag, side force, wind yaw moment and vertical rotor demand."""
    speed = math.hypot(u, v)
    q = 0.5 * density * speed * speed
    angle = math.atan2(v, u) if speed > 0.0 else 0.0
    area = (_FORWARD_DRAG_M2 if u >= 0.0 else _REARWARD_DRAG_M2) + mast_m2
    fz = (
        mass_kg
        * G_M_S2
        * (1.0 + DOWNLOAD_FRACTION * math.exp(-((speed / DOWNLOAD_DECAY_SPEED_M_S) ** 2)))
    )
    return _Airloads(
        q * area * math.cos(angle) * abs(math.cos(angle)),
        q * (SIDE_AREA_M2 + mast_m2) * math.sin(angle) * abs(math.sin(angle)),
        q * YAW_MOMENT_VOLUME_M3 * math.sin(angle),
        fz,
    )


def level_flight(
    aircraft: AircraftModel,
    mass_kg: float,
    altitude_m: float,
    u_m_s: float,
    v_m_s: float = 0.0,
    climb_m_s: float = 0.0,
    x_cg_m: float = DEFAULT_CG_X_M,
    z_cg_m: float = DEFAULT_CG_Z_M,
    retain: bool = False,
    delta_isa_k: float = DELTA_ISA_K,
) -> LevelFlight:
    """Trim the aircraft and return its power budget.

    Parameters
    ----------
    aircraft : AircraftModel
        Rotor and tail parameters.
    mass_kg : float
        Aircraft mass.
    altitude_m : float
        Pressure altitude.
    u_m_s, v_m_s : float
        Airspeed (or wind) components, forward and to starboard.
    climb_m_s : float
        Rate of climb.
    x_cg_m, z_cg_m : float
        CG station and height, used for the hub moments.
    retain : bool
        Keep the rotor span/azimuth fields.
    delta_isa_k : float
        Temperature offset from ISA (RFP: +15).
    """
    if mass_kg <= 0.0:
        raise ModelInputError(f"mass must be positive, got {mass_kg}")
    atmos = hot_day(altitude_m, delta_isa_k)
    rho = atmos.density_kg_m3
    mast_m2 = mast_extension_drag_m2(aircraft.mast_extension_m)
    loads = _airloads(rho, mass_kg, u_m_s, v_m_s, mast_m2)
    tail_thrust = TAIL_THRUST_SEED_N
    for _ in range(_COUPLING_PASSES):
        fy_total = float(loads.fy - tail_thrust)
        thrust = math.hypot(math.hypot(loads.fx, fy_total), loads.fz)
        axial = climb_m_s + max(0.0, (loads.fx * u_m_s + loads.fy * v_m_s) / thrust)
        state = forward_bet(aircraft.rotor, atmos, thrust, u_m_s, v_m_s, axial, retain)
        parasite = float((loads.fx * u_m_s + loads.fy * v_m_s) / 1000.0)
        climb = mass_kg * G_M_S2 * climb_m_s / 1000.0
        main = state.induced_kw + state.profile_kw + parasite + climb
        torque = main * 1000.0 / aircraft.rotor.omega_rad_s
        tail_thrust = (torque + loads.yaw) / TAIL_ARM_M
    tail_kw = aircraft.tail.power_kw(abs(tail_thrust), rho)
    dz = aircraft.hub_height_m - z_cg_m
    sigma_e = aircraft.rotor.equivalent_solidity
    return LevelFlight(
        installed_kw=(main + tail_kw) / DRIVELINE_EFFICIENCY + ACCESSORY_POWER_KW,
        induced_kw=state.induced_kw,
        profile_kw=state.profile_kw,
        parasite_kw=parasite,
        climb_kw=climb,
        tail_kw=tail_kw,
        main_shaft_kw=main,
        thrust_n=thrust,
        tail_thrust_n=tail_thrust,
        torque_nm=torque,
        wind_yaw_moment_nm=loads.yaw,
        tilt_deg=math.degrees(math.atan2(math.hypot(loads.fx, fy_total), loads.fz)),
        roll_deg=math.degrees(math.atan2(fy_total, loads.fz)),
        pitch_deg=math.degrees(math.atan2(loads.fx, loads.fz)),
        hub_pitch_moment_nm=(x_cg_m - MR_HUB_STATION_M) * loads.fz - dz * loads.fx,
        hub_roll_moment_nm=dz * fy_total
        + (TAIL_HUB_HEIGHT_M - z_cg_m) * tail_thrust
        + (SIDE_FORCE_HEIGHT_M - z_cg_m) * (-loads.fy),
        ct_sigma=thrust
        / (rho * aircraft.rotor.disk_area_m2 * aircraft.rotor.tip_speed_m_s**2 * sigma_e),
        rotor=state,
    )
