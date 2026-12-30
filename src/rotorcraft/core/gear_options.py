"""Tricycle gear against a tail-wheel (taildragger) layout (SI units: m, deg).

Static load shares follow from moment balance about the other gear point
(rigid aircraft on level ground): F_front / W = (x_rear - x_cg) / (x_rear - x_front).
A taildragger puts its mains ahead of the forward CG so that the line from the
main-wheel contact to the CG leans phi from the vertical, x_main = x_cg,fwd -
z_cg tan(phi); the rule is 15-16 deg at the forward and 25 deg at the aft CG
[Gudmundsson2014, §13.3.2] (a fixed-wing rule, applied here to a helicopter). With the
mains at the ground line and the tail wheel touching at height z_t in body axes,
the aircraft sits nose-up by
theta = atan2(z_t, x_t - x_main); the extra strut that brings theta down to a
target is z_t - (x_t - x_main) tan(theta_target).
"""

import math
from typing import NamedTuple

from rotorcraft.common.exceptions import ModelInputError

__all__ = ["GearOption", "front_load_share", "taildragger", "tricycle"]


class GearOption(NamedTuple):
    """Gear layout on level ground.

    Attributes
    ----------
    x_front_m, x_rear_m : float
        Front and rear contact stations, x from the nose.
    front_share : tuple[float, float]
        Share of the weight on the front gear at the forward and the aft CG.
    pitch_deg : float
        Static nose-up attitude with the body contacts as built.
    extension_m : float
        Rear strut lengthening that brings the attitude down to the target (0 if met).
    """

    x_front_m: float
    x_rear_m: float
    front_share: tuple[float, float]
    pitch_deg: float
    extension_m: float


def front_load_share(x_cg_m: float, x_front_m: float, x_rear_m: float) -> float:
    """Share of the weight on the front gear point, moment balance about the rear one."""
    if not x_front_m <= x_cg_m <= x_rear_m:
        raise ModelInputError(f"CG {x_cg_m} m outside the gear base [{x_front_m}, {x_rear_m}] m")
    return (x_rear_m - x_cg_m) / (x_rear_m - x_front_m)


def tricycle(cg_band_m: tuple[float, float], x_nose_m: float, x_main_m: float) -> GearOption:
    """Nose gear ahead, mains aft of the CG band: the cabin floor sits level."""
    shares = tuple(front_load_share(x, x_nose_m, x_main_m) for x in cg_band_m)
    return GearOption(x_nose_m, x_main_m, (shares[0], shares[1]), 0.0, 0.0)


def taildragger(
    cg_band_m: tuple[float, float],
    z_cg_m: float,
    tail_contact_m: tuple[float, float],
    main_angle_deg: float,
    max_pitch_deg: float,
) -> GearOption:
    """Mains ahead of the forward CG by ``main_angle_deg``; tail wheel at ``tail_contact_m``."""
    x_tail, z_tail = tail_contact_m
    x_main = cg_band_m[0] - z_cg_m * math.tan(math.radians(main_angle_deg))
    if not x_main < x_tail:
        raise ModelInputError(f"tail contact {x_tail} m must lie aft of the mains at {x_main} m")
    shares = tuple(front_load_share(x, x_main, x_tail) for x in cg_band_m)
    pitch = math.degrees(math.atan2(z_tail, x_tail - x_main))
    extension = max(0.0, z_tail - (x_tail - x_main) * math.tan(math.radians(max_pitch_deg)))
    return GearOption(x_main, x_tail, (shares[0], shares[1]), pitch, extension)
