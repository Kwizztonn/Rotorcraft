"""Parasite drag area by component build-up (SI units: m^2, kg).

The equivalent flat-plate area is the sum of component drag coefficients times
their reference areas,

    f = sum_n C_Dn S_n                                  [Johnson2013, eq. 8.20]

following the preliminary-design procedure of Prouty's worked example
[Prouty1990, Ch. 4, "Drag estimate for example helicopter"]:

- fuselage: C_D on the frontal area A_F (largest body section plus the
  half-elliptic cowling face), read at our fineness ratio from Fig. 4.17,
  then +15 % cooling and leakage (10-20 % in preliminary design);
- sponsons: nacelle C_D at y/D = 0 (they touch the body side), Fig. 4.19,
  on their frontal area;
- main hub and shaft: f = k sqrt(W_MTO), single main rotor
  [Johnson2013, §8.6, after Keys and Rosenstein 1978]; hubs are 25-50 % of
  the total there;
- tail-rotor hub, stabilisers (q_t/q C_D S), rotor-fuselage interference
  Delta C_D A_F (Fig. 4.25 at alpha = 0), exhaust and miscellaneous items as
  in Prouty's example;
- gear: retracted (ADR 0019), so no gear term;
- total x 1.20: Prouty's "at least another 20 %" for items that grow during
  development.

The mast extension above the Rev3.1 hub stays a separate term
(``layout.mast_extension_drag_m2``). Rearward flight uses the Rev2 team ratio
of rearward to forward area. Fineness ratio = body length / equivalent
diameter sqrt(4 A_F / pi).
"""

import math
from typing import NamedTuple

from rotorcraft.common.constants import (
    COOLING_LEAKAGE_FRACTION,
    COWLING_BOX_M,
    DRAG_GROWTH_FACTOR,
    EXHAUST_AND_MISC_DRAG_M2,
    FUSELAGE_DRAG_COEFF,
    FUSELAGE_STATIONS_M,
    HORIZONTAL_TAIL_AREA_M2,
    HORIZONTAL_TAIL_DRAG_COEFF,
    HUB_DRAG_DESIGN_MASS_KG,
    HUB_DRAG_K_M2_PER_SQRT_KG,
    REARWARD_DRAG_RATIO,
    ROTOR_FUSELAGE_INTERFERENCE_DCD,
    SPONSON_BOX_M,
    SPONSON_DRAG_COEFF,
    STABILISER_DYNAMIC_PRESSURE_RATIO,
    TAIL_ROTOR_HUB_DRAG_M2,
    VERTICAL_TAIL_AREA_M2,
    VERTICAL_TAIL_DRAG_COEFF,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.layout import body_length_m, section_area_m2

__all__ = [
    "DragBuildUp",
    "drag_build_up",
    "fineness_ratio",
    "forward_drag_area_m2",
    "frontal_area_m2",
    "hub_drag_area_m2",
    "rearward_drag_area_m2",
    "sponson_frontal_area_m2",
]


class DragBuildUp(NamedTuple):
    """Component flat-plate areas, m^2 (before the growth factor)."""

    fuselage: float
    cooling_leakage: float
    sponsons: float
    main_hub: float
    tail_rotor_hub: float
    horizontal_tail: float
    vertical_tail: float
    interference: float
    exhaust_misc: float

    @property
    def subtotal_m2(self) -> float:
        """Sum of the components, m^2."""
        return sum(self)

    @property
    def total_m2(self) -> float:
        """Subtotal times the development growth factor, m^2."""
        return self.subtotal_m2 * DRAG_GROWTH_FACTOR


def frontal_area_m2() -> float:
    """Fuselage frontal area: largest body section plus the cowling half-ellipse, m^2."""
    body = max(section_area_m2(hw, 0.5 * (zt - zb)) for _, hw, zb, zt in FUSELAGE_STATIONS_M)
    _, _, half_width, z_roof, z_top = COWLING_BOX_M
    return body + 0.5 * math.pi * half_width * (z_top - z_roof)


def fineness_ratio() -> float:
    """Body length over the diameter of the circle with the frontal area."""
    return body_length_m() / math.sqrt(4.0 * frontal_area_m2() / math.pi)


def sponson_frontal_area_m2() -> float:
    """Frontal area of both sponsons (width x height each), m^2."""
    _, _, y_in, y_out, z0, z1 = SPONSON_BOX_M
    return 2.0 * (y_out - y_in) * (z1 - z0)


def hub_drag_area_m2(mtow_kg: float) -> float:
    """Return the main hub and shaft flat-plate area k sqrt(W_MTO), m^2 [Johnson2013, §8.6]."""
    if not 0.0 < mtow_kg < math.inf:
        raise ModelInputError(f"take-off mass must be positive and finite, got {mtow_kg}")
    return HUB_DRAG_K_M2_PER_SQRT_KG * math.sqrt(mtow_kg)


def drag_build_up(mtow_kg: float = HUB_DRAG_DESIGN_MASS_KG) -> DragBuildUp:
    """Component build-up of the forward-flight parasite area at zero fuselage incidence."""
    area = frontal_area_m2()
    fuselage = FUSELAGE_DRAG_COEFF * area
    q_ratio = STABILISER_DYNAMIC_PRESSURE_RATIO
    return DragBuildUp(
        fuselage=fuselage,
        cooling_leakage=COOLING_LEAKAGE_FRACTION * fuselage,
        sponsons=SPONSON_DRAG_COEFF * sponson_frontal_area_m2(),
        main_hub=hub_drag_area_m2(mtow_kg),
        tail_rotor_hub=TAIL_ROTOR_HUB_DRAG_M2,
        horizontal_tail=q_ratio * HORIZONTAL_TAIL_DRAG_COEFF * HORIZONTAL_TAIL_AREA_M2,
        vertical_tail=q_ratio * VERTICAL_TAIL_DRAG_COEFF * VERTICAL_TAIL_AREA_M2,
        interference=ROTOR_FUSELAGE_INTERFERENCE_DCD * area,
        exhaust_misc=EXHAUST_AND_MISC_DRAG_M2,
    )


def forward_drag_area_m2(mtow_kg: float = HUB_DRAG_DESIGN_MASS_KG) -> float:
    """Forward-flight flat-plate area f with the growth factor, m^2."""
    return drag_build_up(mtow_kg).total_m2


def rearward_drag_area_m2(mtow_kg: float = HUB_DRAG_DESIGN_MASS_KG) -> float:
    """Rearward-flight flat-plate area: forward area times the Rev2 team ratio, m^2."""
    return forward_drag_area_m2(mtow_kg) * REARWARD_DRAG_RATIO
