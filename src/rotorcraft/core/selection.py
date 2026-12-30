"""Engine and reference-helicopter selection screens (SI units).

Engine screen [BellVFS2026RFP, DDN 6 and §2.4]: installed power per engine
P = P_cat k_loss with k_loss = (1 - 0.045) x 0.930 (installation loss and the
SL ISA+15 power lapse of ``engine.power_lapse`` [UUM527E-Systems, p. 9]).
RFP ratings: AEO MCP = 2 P_MCP k_loss, OEI 30 s = 1.37 P_MCP k_loss. TCDS
sensitivity: OEI 30 s = P_30s,TCDS k_loss. Required powers
come from the trimmed level-flight model at sea level ISA+15.

Catalogue values as compiled by the team from the EASA type-certificate data
sheets and OEM documents [Team3EngineReview2026; EASA2023CT7; EASA2024E009;
EASA2012E006; EASA2021IME022]. Reference helicopters: rotor diameter, blade
count, D-value and MTOW from OEM data and type certificates as compiled in
[Team3EngineReview2026]; disk loading m / (pi R^2) is computed here.
"""

import math
from dataclasses import dataclass

from rotorcraft.common.constants import INSTALLATION_LOSS, OEI30_TO_MCP
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.aircraft import AircraftModel, level_flight
from rotorcraft.core.engine import power_lapse
from rotorcraft.core.oei import static_oei_mass_limit

__all__ = [
    "ALTERNATIVE_ENGINES",
    "ENGINES",
    "HELICOPTERS",
    "EngineEntry",
    "EngineScreen",
    "Helicopter",
    "certificate_oei30_kw",
    "screen_engine",
]

K_LOSS = (1.0 - INSTALLATION_LOSS) * power_lapse(0.0)


@dataclass(frozen=True)
class EngineEntry:
    """Catalogue data of one engine (uninstalled, SL static), kg and kW."""

    name: str
    dry_mass_kg: float
    mcp_kw: float
    oei30_tcds_kw: float


ENGINES = (
    EngineEntry("CT7-8A6", 245.9, 1736.0, 2122.0),
    EngineEntry("RTM322-01/9A", 232.15, 1566.0, 2204.0),
    EngineEntry("RTM322-01/9A C3098", 232.15, 1611.0, 2204.0),
    EngineEntry("CT7-8A5", 245.9, 1608.0, 2065.0),
    EngineEntry("CT7-8A", 245.9, 1523.0, 2043.0),
    EngineEntry("CT7-8E", 245.9, 1522.0, 2042.0),
    EngineEntry("CT7-2E1", 222.7, 1395.0, 1651.0),
    EngineEntry("CT7-2F1", 218.6, 1277.0, 1588.0),
    EngineEntry("Makila 2A1", 278.9, 1303.0, 1776.0),
    EngineEntry("PT6C-67E", 217.0, 900.0, 1485.0),
    EngineEntry("Aneto-1K (E.009)", 260.0, 914.0, 1572.0),
)
# Further engines of the engine-alternative study (ADR 0036); kept apart from ENGINES, whose rows
# are the frozen engine screen of the reports. CTS800-4N: [EASA232]. AL5512: MCP from [FAAFSB234];
# mass and 30-minute OEI rating (no 30-s rating found) second-hand from [WikipediaT55], UNVERIFIED.
ALTERNATIVE_ENGINES = (
    EngineEntry("CTS800-4N", 185.1, 955.0, 1208.0),
    EngineEntry("AL5512", 354.0, 2218.0, 3248.0),
)


def certificate_oei30_kw(name: str) -> float:
    """Installed 30-s OEI power of one engine from the type certificate at sea level, ISA+15, kW."""
    for entry in (*ENGINES, *ALTERNATIVE_ENGINES):
        if entry.name == name:
            return entry.oei30_tcds_kw * K_LOSS
    raise ModelInputError(f"no engine {name!r} in the catalogue")


@dataclass(frozen=True)
class EngineScreen:
    """Installed ratings and power margins of one engine, kW (mass in kg)."""

    entry: EngineEntry
    mcp_aeo_kw: float
    oei30_rfp_kw: float
    hover_aeo_margin_kw: float
    ldp_rfp_margin_kw: float
    heavy_rfp_margin_kw: float
    heavy_tcds_margin_kw: float
    hover_oei_mass_kg: float | None


def screen_engine(
    entry: EngineEntry,
    aircraft: AircraftModel,
    mgw_kg: float,
    approach_kg: float,
    heavy_kg: float,
    ldp_speed_m_s: float,
) -> EngineScreen:
    """Evaluate the RFP and TCDS power margins of one engine.

    Parameters
    ----------
    entry : EngineEntry
        Catalogue data.
    aircraft : AircraftModel
        Rotor and tail (sets the power required).
    mgw_kg, approach_kg, heavy_kg : float
        Masses for the AEO hover, the M1 landing decision point and the
        heavy deck-limit point.
    ldp_speed_m_s : float
        Landing decision point speed.
    """
    one = entry.mcp_kw * K_LOSS
    rfp, tcds = one * OEI30_TO_MCP, entry.oei30_tcds_kw * K_LOSS
    hover = level_flight(aircraft, mgw_kg, 0.0, 0.0).installed_kw
    ldp = level_flight(aircraft, approach_kg, 0.0, ldp_speed_m_s).installed_kw
    heavy = level_flight(aircraft, heavy_kg, 0.0, ldp_speed_m_s).installed_kw
    return EngineScreen(
        entry,
        2.0 * one,
        rfp,
        2.0 * one - hover,
        rfp - ldp,
        rfp - heavy,
        tcds - heavy,
        static_oei_mass_limit(aircraft, rfp, 0.0),
    )


@dataclass(frozen=True)
class Helicopter:
    """Reference helicopter (m, kg); D-value None where not published."""

    name: str
    passengers: str
    rotor_diameter_m: float
    blades: int
    d_value_m: float | None
    mtow_kg: float | None
    role: str

    @property
    def disk_loading_kg_m2(self) -> float | None:
        """Disk loading m / (pi R^2), kg/m^2."""
        if self.mtow_kg is None:
            return None
        return self.mtow_kg / (math.pi * (self.rotor_diameter_m / 2.0) ** 2)

    @property
    def d_ratio(self) -> float | None:
        """Rotors-turning length over main-rotor diameter."""
        return None if self.d_value_m is None else self.d_value_m / self.rotor_diameter_m


HELICOPTERS = (
    Helicopter("AW189", "16 OGP", 14.60, 5, 17.57, 8600.0, "class, cabin, CT7-2E1"),
    Helicopter("H175", "16 (18 max)", 14.80, 5, 18.06, 7800.0, "light functional peer"),
    Helicopter("Bell 525", "16 offshore", 16.61, 5, 19.75, 9300.0, "disk and OGP cabin"),
    Helicopter("H225", "19", 16.20, 5, 19.50, 11160.0, "high disk loading"),
    Helicopter("S-92A", "19 offshore", 17.17, 4, 20.88, 12020.0, "scale, CT7-8A6, drive"),
    Helicopter("AW139", "12 IOGP (15 max)", 13.80, 5, 16.66, 6400.0, "below 16 seats"),
    Helicopter("H160", "12 offshore", 13.40, 5, 15.67, 6050.0, "below 16 seats"),
    Helicopter("UH-60A", "-", 16.36, 4, None, None, "rotor airloads, -18 deg twist"),
    Helicopter("AS532 Mk I", "-", 15.60, 4, 18.70, 9000.0, "rotor geometry"),
)
