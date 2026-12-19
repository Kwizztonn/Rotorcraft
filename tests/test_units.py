"""Unit conversions against exact definitions / NIST SP 811 (2008) Appendix B."""

import pytest

from rotorcraft.common import units


@pytest.mark.parametrize(
    ("func", "value", "expected"),
    [
        (units.kg_to_lb, 0.45359237, 1.0),  # exact by definition
        (units.m_to_ft, 0.3048, 1.0),  # exact by definition
        (units.m_to_mm, 0.001, 1.0),  # SI prefix milli, exact (NIST SP 811, Table 5)
        (units.m_s_to_kt, 1852.0 / 3600.0, 1.0),  # exact
        (units.km_to_nm, 1.852, 1.0),  # exact
        (units.kw_to_hp, 0.745699872, 1.0),  # NIST: 1 hp = 745.6999 W
        (units.n_to_lbf, 4.4482216152605, 1.0),  # exact
        (units.litre_to_us_gal, 3.785411784, 1.0),  # exact
        (units.m2_to_ft2, 0.09290304, 1.0),  # 1 ft^2 = 0.09290304 m^2, exact (NIST SP 811)
        (units.ft2_to_m2, 1.0, 0.09290304),  # same NIST SP 811 factor, inverse direction
        (units.kg_m2_to_slug_ft2, 1.355818, 1.0),  # NIST: 1 slug ft^2 = 1.355 818 kg m^2
        (units.kgh_to_lbh, 0.45359237, 1.0),
        (units.sfc_lb_hp_h_to_kg_kw_h, 1.0, 0.608277),  # NIST: lb and hp factors combined
    ],
)
def test_conversion_reference_values(func, value, expected):
    # 1e-6 relative: NIST tabulates 7 significant digits for hp and slug ft^2.
    assert func(value) == pytest.approx(expected, rel=1e-6)


def test_rpm_to_rad_s():
    assert units.rpm_to_rad_s(60.0) == pytest.approx(2.0 * 3.141592653589793, rel=1e-15)  # exact
