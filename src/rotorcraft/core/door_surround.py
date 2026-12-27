"""Reinforcement of main lift frame F4 where the aft cabin door cuts its sides (SI: m, N, kg).

Preliminary sizing for the CAD model, not a substantiation. The door opening
(``CABIN_DOOR_M``) removes both side legs of F4, the frame under the aft gearbox mount, so
a header beam over each door carries the F4 load to two edge frames: a new frame F4A ahead
of the opening and the existing cabin aft bulkhead F5 behind it.

Ultimate loads: limit load factor 3.5 [EASACS29, 29.337(a)] times 1.5 [EASACS29, 29.303],
plus the hub moment at the flapping stop times 1.5. Statics, one side of the airframe:

- F4 mount load by moment balance about F3: P = (n W (x_hub - x_F3) + M_hub + H z) / (x_F4 - x_F3),
  with H = n W sin(shaft tilt + flapping stop) the forward thrust component at the height z of
  the hub above the mounts; no inertia relief from the rotor, gearbox and engines (safe side);
- header, simply supported on F4A and F5: M = P a b / L (a, b: load to the supports);
- roof beams between the headers: M = P (y_header - y_mount), and for the edge frames the
  reaction times the offset of the header from the frame leg;
- the shear of the aft body crosses the opening in header and sill bending (Vierendeel
  panel, half each): M = V L / 4, and its bending moment as axial load in header and sill;
- the same panel moment bends the edge-frame legs about y, so their depth lies along x.

Each member is an I-section; its two caps carry bending and axial load, its web the shear:
sigma = M / (A_cap h) + N / (2 A_cap), tau = V / (t_w h), h between cap centroids. The
load paths are in equilibrium, so for a ductile material they are safe at yield (lower-bound
theorem of limit analysis). Not covered: lateral-torsional buckling, joints, fatigue, crash
loads, the fore-aft mount load in the roof deck and the skin doublers.
"""

import math
from dataclasses import dataclass
from typing import Any

from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    CABIN_FLOOR_Z_M,
    DOOR_AFT_BODY_KG,
    DOOR_AFT_BODY_X_M,
    DOOR_EDGE_FRAME_X_M,
    DOOR_FRAME_LEG_Y_M,
    DOOR_HEAD_GAP_M,
    DOOR_HEADER_Y_M,
    DOOR_MEMBERS_MM,
    F4_ROOF_BEAM_Z_M,
    FLAPPING_STOP_DEG,
    FRAME_DENSITY_KG_M3,
    FRAME_MODULUS_PA,
    FRAME_POISSON_RATIO,
    FRAME_YIELD_PA,
    FUSELAGE_STATIONS_M,
    G_M_S2,
    LIMIT_MANOEUVRE_LOAD_FACTOR,
    MGB_BOX_M,
    MGB_MOUNT_Y_M,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_MAST_TILT_DEG,
    STRUCTURE_FRAMES_M,
    ULTIMATE_FACTOR_OF_SAFETY,
)
from rotorcraft.common.exceptions import ModelInputError

__all__ = ["IBeam", "door_surround", "f4_mount_load_n"]

_F3, _F4, _F5 = (x for x, what in STRUCTURE_FRAMES_M if "MGB" in what or "aft bulkhead" in what)
_SHEAR_YIELD = 1.0 / math.sqrt(3.0)  # von Mises shear yield over tensile yield
_LONG_PLATE_SHEAR_K = 5.34  # long simply supported plate in shear [Timoshenko1961, §9.7]


@dataclass(frozen=True)
class IBeam:
    """I-section, m: total depth, cap width and thickness, web thickness."""

    depth_m: float
    cap_width_m: float
    cap_thickness_m: float
    web_thickness_m: float

    def __post_init__(self) -> None:
        """All sizes positive and the web between the caps."""
        if not (
            min(self.cap_width_m, self.cap_thickness_m, self.web_thickness_m) > 0.0
            and self.depth_m > 2.0 * self.cap_thickness_m
        ):
            raise ModelInputError(f"impossible I-section: {self}")

    @property
    def cap_distance_m(self) -> float:
        """Distance between the cap centroids."""
        return self.depth_m - self.cap_thickness_m

    @property
    def mass_kg_m(self) -> float:
        """Mass per length, kg/m."""
        web = (self.depth_m - 2.0 * self.cap_thickness_m) * self.web_thickness_m
        return FRAME_DENSITY_KG_M3 * (2.0 * self.cap_width_m * self.cap_thickness_m + web)

    def margins(self, moment_nm: float, axial_n: float, shear_n: float) -> dict[str, float]:
        """Return the margins of safety, allowable / stress - 1: cap and web yield, web buckling.

        Web buckling: tau_cr = k pi^2 E / (12 (1 - nu^2)) (t / h_web)^2, k = 5.34.
        """
        if not (moment_nm > 0.0 and axial_n >= 0.0 and shear_n > 0.0):
            raise ModelInputError(f"need M > 0, N >= 0, V > 0: {moment_nm}, {axial_n}, {shear_n}")
        h, t = self.cap_distance_m, self.web_thickness_m
        sigma = (moment_nm / h + axial_n / 2.0) / (self.cap_width_m * self.cap_thickness_m)
        tau = shear_n / (t * h)
        plate = math.pi**2 * FRAME_MODULUS_PA / (12.0 * (1.0 - FRAME_POISSON_RATIO**2))
        critical = (
            _LONG_PLATE_SHEAR_K * plate * (t / (self.depth_m - 2 * self.cap_thickness_m)) ** 2
        )
        return {
            "cap": FRAME_YIELD_PA / sigma - 1.0,
            "web": _SHEAR_YIELD * FRAME_YIELD_PA / tau - 1.0,
            "web_buckling": critical / tau - 1.0,
        }


def f4_mount_load_n(mass_kg: float, hub_moment_nm: float) -> float:
    """Ultimate upward load of the aft gearbox mounts on F4, both sides, N.

    Parameters
    ----------
    mass_kg : float
        Aircraft mass, kg.
    hub_moment_nm : float
        Limit hub moment, nose down positive (it pulls the aft mounts up), N m.
    """
    if not (mass_kg > 0.0 and hub_moment_nm >= 0.0):
        raise ModelInputError(f"need mass > 0 and hub moment >= 0: {mass_kg}, {hub_moment_nm}")
    lift = LIMIT_MANOEUVRE_LOAD_FACTOR * mass_kg * G_M_S2
    forward = lift * math.sin(math.radians(MR_MAST_TILT_DEG + FLAPPING_STOP_DEG))
    moment = lift * (MR_HUB_STATION_M - _F3) + forward * (MR_HUB_HEIGHT_M - MGB_BOX_M[2])
    limit = (moment + hub_moment_nm) / (_F4 - _F3)
    return ULTIMATE_FACTOR_OF_SAFETY * limit


def door_surround(mass_kg: float, hub_moment_nm: float) -> dict[str, Any]:
    """Return loads, sections, margins and mass of the door surround (both sides)."""
    load = f4_mount_load_n(mass_kg, hub_moment_nm) / 2.0
    x_a = DOOR_EDGE_FRAME_X_M
    a, b, span = _F4 - x_a, _F5 - _F4, _F5 - x_a
    forward, aft = load * b / span, load * a / span
    n = LIMIT_MANOEUVRE_LOAD_FACTOR * ULTIMATE_FACTOR_OF_SAFETY * G_M_S2
    aft_shear = n * DOOR_AFT_BODY_KG / 2.0
    panel = aft_shear * span / 4.0
    floor, clear = CABIN_FLOOR_Z_M, CABIN_DOOR_M[2]
    beams = {name: IBeam(*(v / 1000.0 for v in size)) for name, size in DOOR_MEMBERS_MM.items()}
    height = clear + (beams["header"].depth_m + beams["sill"].depth_m) / 2.0
    couple = aft_shear * (DOOR_AFT_BODY_X_M - 0.5 * (x_a + _F5)) / height
    offset = DOOR_FRAME_LEG_Y_M - DOOR_HEADER_Y_M
    roof_z = float(next(top for x, _, _, top in FUSELAGE_STATIONS_M if x >= _F5))
    leg = roof_z - floor
    width = 2.0 * DOOR_FRAME_LEG_Y_M
    # member: moment, axial load, shear, length, number per aircraft
    cases = {
        "header": (load * a * b / span + panel, couple, aft + aft_shear / 2.0, span, 2),
        "sill": (panel, couple, aft_shear / 2.0, span, 2),
        "f4_roof": (load * (DOOR_HEADER_Y_M - MGB_MOUNT_Y_M), 0.0, load, 2 * DOOR_HEADER_Y_M, 1),
        "edge_roof": (aft * offset, 0.0, aft, width, 2),
        "edge_leg": (panel, aft, 2.0 * panel / clear, leg, 4),
    }
    members = {}
    for name, (moment, axial, shear, length, count) in cases.items():
        beam = beams[name]
        members[name] = {
            "size_mm": DOOR_MEMBERS_MM[name],
            "count": count,
            "length_m": length,
            "moment_nm": moment,
            "axial_n": axial,
            "shear_n": shear,
            "mass_kg": count * length * beam.mass_kg_m,
            "margins": beam.margins(moment, axial, shear),
        }
    return {
        "f4_load_n": 2.0 * load,
        "forward_reaction_n": forward,
        "aft_reaction_n": aft,
        "members": members,
        "mass_kg": sum(m["mass_kg"] for m in members.values()),
        "headroom_under_f4_m": F4_ROOF_BEAM_Z_M[0] - floor,
        "headroom_under_header_m": clear + DOOR_HEAD_GAP_M,
    }
