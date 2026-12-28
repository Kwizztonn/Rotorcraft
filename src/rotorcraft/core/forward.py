"""Forward-flight blade-element trim of the main rotor.

Rigid blades, first-harmonic controls (theta_0, A_1, B_1). The three trim
equations require the integrated thrust to equal the demand and the
first-harmonic hub moments to vanish (articulated rotor, disc tilts with the
thrust) [Leishman2006, Ch. 4]. Induced velocity: Glauert momentum
inflow lambda_i = T / (2 rho A sqrt(V^2 + v_i^2)) with a linear longitudinal
skew v_i(1 + k x cos psi) [Leishman2006, Eq. 3.175]: psi = 0 is over the tail,
so the induced velocity is larger in the rear half of the disc.
Induced power uses kappa T v_i; profile power integrates the section drag
times the in-plane velocity U_T = Omega r + V sin psi, i.e. rotor torque plus
the H-force work, which gives P_0 ~ (1 + 3 mu^2) for constant C_d
[Leishman2006, Ch. 5, profile power in forward flight].
"""

import math
from itertools import pairwise

import numpy as np
import numpy.typing as npt
from scipy.optimize import brentq, root

from rotorcraft.common.constants import REVERSE_FLOW_DRAG_COEFF
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.common.types import FloatArray
from rotorcraft.core.airfoil import Sections, section_polar
from rotorcraft.core.atmosphere import Atmosphere
from rotorcraft.core.hover import RotorState, hover_bemt
from rotorcraft.core.rotor import RotorDesign, blade_mesh

__all__ = ["forward_bet", "momentum_inflow", "panel_stall_ratios"]

_HOVER_SPEED_M_S = 1e-4
_HOVER_AXIAL_M_S = 1e-3
_TRIM_TOLERANCE = 1e-3
_SEED_COLLECTIVE_DEG = 10.0
_SEED_LATERAL_PER_M_S = -0.021 / 25.0
_RESEEDS_DEG = ((10.0, 7.0), (13.0, 10.0), (15.0, 13.0))
_STALL_SCREEN_STATION = 0.45
_MIN_CONE_SIN = 0.012


def momentum_inflow(
    thrust_n: float, density: float, area_m2: float, speed_m_s: float, axial_m_s: float = 0.0
) -> float:
    """Mean induced velocity from momentum theory.

    Solves v_i sqrt(V^2 + (V_z + v_i)^2) = T / (2 rho A) [Leishman2006, Ch. 2].
    For V_z = 0 the closed form v_i^2 = 2 v_h^4 / (sqrt(V^4 + 4 v_h^4) + V^2) is used.

    Parameters
    ----------
    thrust_n : float
        Rotor thrust.
    density : float
        Air density, kg/m^3.
    area_m2 : float
        Disk area.
    speed_m_s : float
        Speed in the disc plane.
    axial_m_s : float
        Axial (climb) velocity through the disc.
    """
    target = thrust_n / (2.0 * density * area_m2)
    if abs(axial_m_s) < 1e-6:
        return math.sqrt(
            2.0 * target**2 / (math.sqrt(speed_m_s**4 + 4.0 * target**2) + speed_m_s**2)
        )
    return float(
        brentq(lambda vi: vi * math.hypot(speed_m_s, axial_m_s + vi) - target, 0.0, 60.0, xtol=1e-7)
    )


class _Disc:
    """Velocity field and loads on the rotor disc for one flight state."""

    def __init__(
        self,
        design: RotorDesign,
        atmos: Atmosphere,
        thrust: float,
        u: float,
        v: float,
        axial: float,
    ) -> None:
        mesh = blade_mesh(design)
        self.design, self.thrust, self.w = design, thrust, mesh.weights
        speed = math.hypot(u, v)
        omega = design.omega_rad_s
        self.r = mesh.x[:, None] * design.radius_m
        self.rx = mesh.x[:, None]
        self.sections = Sections(*(a[:, None] for a in mesh.sections))
        self.cos_psi, self.sin_psi = np.cos(mesh.psi_rad), np.sin(mesh.psi_rad)
        self.vt = omega * self.r + u * self.sin_psi - v * self.cos_psi
        projection = (u * self.cos_psi + v * self.sin_psi) / max(speed, 0.001)
        self.vi = momentum_inflow(thrust, atmos.density_kg_m3, design.disk_area_m2, speed, axial)
        skew = design.skew * speed / math.hypot(speed, self.vi + max(0.0, axial))
        vz = axial + self.vi * (1.0 + skew * self.rx * projection)
        self.cone = np.arctan2(vz, np.maximum(self.vt, 0.01))
        self.mach = np.hypot(self.vt, vz) / atmos.sound_speed_m_s
        sin_cone = np.maximum(np.abs(np.sin(self.cone)), _MIN_CONE_SIN)
        tip = np.exp(-design.blades / 2.0 * (1.0 - self.rx) / (self.rx * sin_cone))
        rootl = np.exp(
            -design.blades / 2.0 * (self.rx - design.root_cut) / (design.root_cut * sin_cone)
        )
        self.loss = (2.0 / math.pi * np.arccos(tip)) * (2.0 / math.pi * np.arccos(rootl))
        self.dn = (
            0.5 * atmos.density_kg_m3 * (self.vt**2 + vz**2) * mesh.chord_m[:, None] * design.blades
        )
        self.twist = math.radians(design.twist_deg) * (self.rx - 0.75)
        self.omega_r = omega * self.r

    def loads(self, control: FloatArray) -> dict[str, FloatArray]:
        """Elemental thrust, power, stall ratio, alpha and C_l for controls (theta0, A1, B1)."""
        theta, a1, b1 = control
        alpha = theta + self.twist + a1 * self.cos_psi + b1 * self.sin_psi - self.cone
        d = self.design
        sec = section_polar(alpha, self.mach, self.sections, d.cd0, d.cd2, d.lift_factor)
        forward_flow = self.vt > 0.0
        dt = np.where(
            forward_flow,
            self.loss * self.dn * (sec.cl * np.cos(self.cone) - sec.cd * np.sin(self.cone)),
            0.0,
        )
        dp = np.where(  # drag x |U_T|: torque plus the rotor H-force work
            forward_flow,
            sec.cd * self.dn * np.cos(self.cone) * self.vt,
            REVERSE_FLOW_DRAG_COEFF * self.dn * np.abs(self.vt),
        )
        return {"dt": dt, "dp": dp, "load": sec.stall_ratio, "alpha": alpha, "cl": sec.cl}

    def residual(self, control: FloatArray) -> FloatArray:
        """Thrust error and first-harmonic hub moments, normalised by thrust."""
        dt = self.loads(control)["dt"]
        scale = self.design.radius_m / self.thrust
        return np.array(
            [
                np.dot(self.w, np.mean(dt, axis=1)) * scale - 1.0,
                np.dot(self.w, np.mean(dt * self.rx * self.cos_psi, axis=1)) * scale,
                np.dot(self.w, np.mean(dt * self.rx * self.sin_psi, axis=1)) * scale,
            ]
        )


def _trim(disc: _Disc, u: float, v: float) -> FloatArray:
    """Solve the three trim equations, reseeding once if hybr stalls."""
    speed = math.hypot(u, v)
    seed = np.array([math.radians(_SEED_COLLECTIVE_DEG), 0.0, _SEED_LATERAL_PER_M_S * speed])
    best = root(disc.residual, seed, tol=1e-8).x
    if np.linalg.norm(disc.residual(best)) >= _TRIM_TOLERANCE:
        cycle = np.array([v, -u]) / max(1.0, speed)
        for theta_deg, cyc_deg in _RESEEDS_DEG:
            guess = np.r_[math.radians(theta_deg), cycle * math.radians(cyc_deg)]
            trial = root(disc.residual, guess, tol=1e-8).x
            if np.linalg.norm(disc.residual(trial)) < np.linalg.norm(disc.residual(best)):
                best = trial
            if np.linalg.norm(disc.residual(best)) < _TRIM_TOLERANCE:
                break
    return np.asarray(best, dtype=np.float64)


def _retreating_lift(
    x: FloatArray, vt: FloatArray, omega_r: FloatArray, dt: FloatArray
) -> npt.NDArray[np.bool_]:
    """Disc points of the stall screen: retreating side, outboard, carrying lift.

    Beside the reverse-flow region U_T is a few m/s and C_l means nothing.
    """
    return (vt > 0.0) & (dt > 0.0) & (vt < omega_r) & (x >= _STALL_SCREEN_STATION)


def panel_stall_ratios(design: RotorDesign, state: RotorState) -> tuple[float, ...]:
    """Peak C_l / C_l,max on the retreating side of each airfoil panel, inboard to outboard.

    ``RotorState.stall_ratio_max`` is the largest of these, so its curve against speed bends
    where the governing panel changes. A panel ends halfway across the blended joint to the
    next airfoil; a panel without a screened point returns 0.

    Parameters
    ----------
    design : RotorDesign
        Rotor with an airfoil layout.
    state : RotorState
        Forward-flight trim of that rotor made with ``retain=True``.
    """
    if design.airfoils is None:
        raise ModelInputError("panel stall ratios need a rotor with an airfoil layout")
    if "vt" not in state.fields or "load" not in state.fields:
        raise ModelInputError("panel stall ratios need a trim made with retain=True")
    x = blade_mesh(design).x[:, None]
    fields = state.fields
    screened = _retreating_lift(x, fields["vt"], design.tip_speed_m_s * x, fields["dt"])
    load = np.where(screened, fields["load"], 0.0)
    segments = design.airfoils.segments
    joints = [0.5 * (a[1] + b[0]) for a, b in pairwise(segments)]
    panel = np.searchsorted(joints, x[:, 0])
    return tuple(float(np.max(load[panel == i], initial=0.0)) for i in range(len(segments)))


def forward_bet(
    design: RotorDesign,
    atmos: Atmosphere,
    thrust_n: float,
    u_m_s: float,
    v_m_s: float,
    axial_m_s: float = 0.0,
    retain: bool = False,
) -> RotorState:
    """Trim the main rotor in forward flight (falls back to hover BEMT at rest).

    Parameters
    ----------
    design : RotorDesign
        Rotor parameters.
    atmos : Atmosphere
        Air state.
    thrust_n : float
        Required thrust.
    u_m_s, v_m_s : float
        Airspeed components: u forward (nose), v to starboard.
    axial_m_s : float
        Axial flow through the disc (climb positive).
    retain : bool
        Keep span/azimuth fields for stall maps.
    """
    speed = math.hypot(u_m_s, v_m_s)
    if speed < _HOVER_SPEED_M_S and abs(axial_m_s) < _HOVER_AXIAL_M_S:
        return hover_bemt(design, atmos, float(thrust_n))
    disc = _Disc(design, atmos, thrust_n, u_m_s, v_m_s, axial_m_s)
    control = _trim(disc, u_m_s, v_m_s)
    res = float(np.linalg.norm(disc.residual(control)))
    out = disc.loads(control)
    dt, load = out["dt"], out["load"]
    weights = disc.w[:, None] * np.maximum(dt, 0.0)
    retreat = _retreating_lift(disc.rx, disc.vt, disc.omega_r, dt)
    outboard = disc.rx[:, 0] >= _STALL_SCREEN_STATION
    peak = float(np.max(load[retreat])) if np.any(retreat) else float(np.max(load[outboard, :]))
    x = blade_mesh(design).x
    return RotorState(
        thrust_n=float(np.dot(disc.w, np.mean(dt, axis=1)) * design.radius_m),
        induced_kw=design.forward_induced_factor * thrust_n * disc.vi / 1000.0,
        profile_kw=float(np.dot(disc.w, np.mean(out["dp"], axis=1)) * design.radius_m / 1000.0),
        collective_deg=math.degrees(control[0]),
        cyclic_deg=math.degrees(float(np.linalg.norm(control[1:]))),
        cyclic_vec_deg=(math.degrees(control[1]), math.degrees(control[2])),
        tip_mach=(design.tip_speed_m_s + speed) / atmos.sound_speed_m_s,
        stall_ratio_max=peak,
        stall_fraction=float(np.sum(weights * (load > 1.0)) / np.sum(weights)),
        reverse_flow_fraction=float(
            np.sum(disc.w[:, None] * disc.rx * (disc.vt < 0.0))
            / (len(disc.cos_psi) * np.dot(disc.w, x))
        ),
        converged=res < _TRIM_TOLERANCE,
        residual=res,
        inflow_m_s=disc.vi,
        fields={
            "load": load,
            "alpha": np.degrees(out["alpha"]),
            "cl": out["cl"],
            "dt": dt,
            "vt": disc.vt,
            "mach": disc.mach,
        }
        if retain
        else {},
    )
