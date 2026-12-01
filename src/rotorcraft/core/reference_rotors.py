"""Rotor data cards of production helicopters, as printed in [Prouty1990, App. A] (SI out).

Values are transcribed from the data cards (printed pp. 684-701; PDF pages
of the team's 25-page extract in ``page_pdf``), in the units of each card
(``us``: lb, ft, ft/s, slug ft^2; otherwise kg, m, m/s, kg m^2) and converted
here. Only what a card prints is recorded: no card gives the tip geometry,
so tip shapes are not inferred from the drawings. Twist is the printed
(linear or equivalent linear) value; the Westland 30 card prints 8.32 without
a sign, so its twist is left out. The UH-60A and S-76A cards print
"SC 1095 R8", recorded as printed (other sources name the SC1094 R8). The
polar moment of inertia J gives the inertia ratio J / (m_MTO R^2) used to
place the Team 3 rotor.
"""

from typing import NamedTuple

from rotorcraft.common.units import KG_PER_LB, KG_PER_SLUG, M_PER_FT

__all__ = ["PROUTY_CARDS", "RotorCard"]


class RotorCard(NamedTuple):
    """One main-rotor data card (native units; see properties for SI)."""

    name: str
    page_printed: int
    page_pdf: int
    us: bool
    mto: float
    radius: float
    blades: int
    solidity: float
    tip_speed: float
    twist_deg: float | None
    airfoil: str
    inertia: float

    @property
    def mto_kg(self) -> float:
        """Maximum take-off mass, kg."""
        return self.mto * KG_PER_LB if self.us else self.mto

    @property
    def radius_m(self) -> float:
        """Main-rotor radius, m."""
        return self.radius * M_PER_FT if self.us else self.radius

    @property
    def inertia_kg_m2(self) -> float:
        """Main-rotor polar moment of inertia J, kg m^2."""
        return self.inertia * KG_PER_SLUG * M_PER_FT**2 if self.us else self.inertia

    @property
    def inertia_ratio(self) -> float:
        """J / (m_MTO R^2)."""
        return self.inertia_kg_m2 / (self.mto_kg * self.radius_m**2)


_PRINTED_SC = "SC 1095 / SC 1095 R8 (printed)"

PROUTY_CARDS = (
    RotorCard(
        "AS 332 L1", 684, 1, False, 8600, 7.79, 4, 0.098, 217, -12.06, "HAS 13112-13106", 7035
    ),
    RotorCard("SA 365 N", 685, 2, False, 4000, 5.965, 4, 0.082, 218, -10.2, "OA 212/209/207", 2090),
    RotorCard("AS 350 B", 686, 3, False, 1950, 5.345, 3, 0.0536, 213, -12.275, "NACA 0012", 995),
    RotorCard("A109", 687, 4, True, 5730, 18.04, 4, 0.0775, 727, -6.0, "NACA 23011.3/13006", 2000),
    RotorCard("Bell 206L-3", 688, 5, True, 4150, 18.5, 2, 0.0373, 763, -11.1, "droop snoot", 724),
    RotorCard("Bell 412", 689, 6, True, 11900, 23.0, 4, 0.0699, 780, -15.5, "FX71-H-080", 2760),
    RotorCard("Bell 222B", 691, 8, True, 8250, 21.0, 2, 0.0657, 765, -10.74, "FX 71-H-080", 1664),
    RotorCard("BO 105 CB", 692, 9, False, 2500, 4.92, 4, 0.07, 218, -8.0, "NACA 23012", 918),
    RotorCard("BK117", 693, 10, False, 3200, 5.5, 4, 0.074, 221, -8.0, "NACA 23012/V23010", 1256),
    RotorCard("AH-64", 695, 12, True, 17650, 24.0, 4, 0.092, 726, -9.0, "HH-02", 3800),
    RotorCard("UH-60A", 698, 15, True, 22000, 26.83, 4, 0.082, 725, -18.0, _PRINTED_SC, 7060),
    RotorCard("CH-53E", 699, 16, True, 69750, 39.5, 7, 0.138, 732, -20.0, "SC1095", 51800),
    RotorCard("S-76A", 700, 17, True, 10300, 22.0, 4, 0.0747, 675, -10.0, _PRINTED_SC, 1890),
    RotorCard(
        "Westland 30", 701, 18, True, 12800, 21.83, 4, 0.0754, 745, None, "NPL 9615/9617", 2175
    ),
)
