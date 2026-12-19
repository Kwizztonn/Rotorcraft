"""Unit conversions used only at input/output boundaries.

The calculation layer works in SI. Conversion factors are exact definitions
or the values tabulated in NIST SP 811 (2008), Appendix B [NIST2008SP811].
"""

import math

__all__ = [
    "KG_PER_LB",
    "KG_PER_SLUG",
    "M_PER_FT",
    "M_PER_NM",
    "M_S_PER_KT",
    "N_PER_LBF",
    "W_PER_HP",
    "ft2_to_m2",
    "kg_m2_to_slug_ft2",
    "kg_to_lb",
    "kgh_to_lbh",
    "km_to_nm",
    "kw_to_hp",
    "litre_to_us_gal",
    "m2_to_ft2",
    "m_s_to_kt",
    "m_to_ft",
    "m_to_mm",
    "n_to_lbf",
    "rpm_to_rad_s",
    "sfc_lb_hp_h_to_kg_kw_h",
]

KG_PER_LB = 0.45359237  # exact (avoirdupois pound)
M_PER_FT = 0.3048  # exact (international foot)
M_PER_NM = 1852.0  # exact (international nautical mile)
M_S_PER_KT = 1852.0 / 3600.0  # exact
N_PER_LBF = 4.4482216152605  # exact (lbf = lb x standard gravity)
W_PER_HP = 745.69987158227022  # mechanical horsepower, 550 ft lbf/s
L_PER_US_GAL = 3.785411784  # exact
KG_PER_SLUG = KG_PER_LB * 9.80665 / M_PER_FT  # 14.593 902 94 kg


def kg_to_lb(mass_kg: float) -> float:
    """Convert kilograms to pounds (mass)."""
    return mass_kg / KG_PER_LB


def m_to_ft(length_m: float) -> float:
    """Convert metres to feet."""
    return length_m / M_PER_FT


def m_to_mm(length_m: float) -> float:
    """Convert metres to millimetres (SI prefix milli = 1e-3, exact)."""
    return length_m * 1000.0


def km_to_nm(length_km: float) -> float:
    """Convert kilometres to nautical miles."""
    return length_km * 1000.0 / M_PER_NM


def m_s_to_kt(speed_m_s: float) -> float:
    """Convert metres per second to knots."""
    return speed_m_s / M_S_PER_KT


def kw_to_hp(power_kw: float) -> float:
    """Convert kilowatts to mechanical horsepower."""
    return power_kw * 1000.0 / W_PER_HP


def n_to_lbf(force_n: float) -> float:
    """Convert newtons to pounds-force."""
    return force_n / N_PER_LBF


def m2_to_ft2(area_m2: float) -> float:
    """Convert square metres to square feet."""
    return area_m2 / M_PER_FT**2


def ft2_to_m2(area_ft2: float) -> float:
    """Convert square feet to square metres."""
    return area_ft2 * M_PER_FT**2


def litre_to_us_gal(volume_l: float) -> float:
    """Convert litres to US gallons."""
    return volume_l / L_PER_US_GAL


def kgh_to_lbh(flow_kg_h: float) -> float:
    """Convert a mass flow from kg/h to lb/h."""
    return flow_kg_h / KG_PER_LB


def kg_m2_to_slug_ft2(inertia_kg_m2: float) -> float:
    """Convert a moment of inertia from kg m^2 to slug ft^2."""
    return inertia_kg_m2 / (KG_PER_SLUG * M_PER_FT**2)


def sfc_lb_hp_h_to_kg_kw_h(sfc_lb_hp_h: float) -> float:
    """Specific fuel consumption lb/(hp h) to kg/(kW h)."""
    return sfc_lb_hp_h * KG_PER_LB / (W_PER_HP / 1000.0)


def rpm_to_rad_s(speed_rpm: float) -> float:
    """Convert revolutions per minute to radians per second."""
    return speed_rpm * 2.0 * math.pi / 60.0
