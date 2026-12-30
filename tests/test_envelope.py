"""Performance envelope: radius-payload, WAT ceilings, V-h limits, power split, span loading."""

from dataclasses import replace

import numpy as np
import pytest

from rotorcraft.common.constants import (
    CEILING_TOLERANCE_M,
    CRUISE_ALTITUDE_M,
    G_M_S2,
    KNOT_M_S,
    M1_RADIUS_M,
    M2_RADIUS_M,
)
from rotorcraft.core.aircraft import level_flight
from rotorcraft.core.atmosphere import hot_day
from rotorcraft.core.closed_form import KAPPA_NOTES
from rotorcraft.core.engine import Powerplant
from rotorcraft.core.envelope import (
    hover_ceiling_vs_mass,
    hover_span_loading,
    power_curve,
    radius_payload,
    speed_altitude_envelope,
)
from rotorcraft.core.rotor import blade_mesh
from rotorcraft.core.sizing import SizedDesign

pytestmark = pytest.mark.slow


def test_radius_payload_passes_through_sizing_missions(baseline: SizedDesign) -> None:
    rows = radius_payload(baseline, [0, 10, 16])
    # M1 sizes the aircraft: 16 pax at MGW with zero reserve margin flies exactly the RFP radius.
    # 1 km: Brent tolerance is 10 m and the sizing loop closes MGW to 0.01 kg.
    assert rows[2]["radius_km"] == pytest.approx(M1_RADIUS_M / 1e3, abs=1.0)
    assert rows[1]["radius_km"] >= M2_RADIUS_M / 1e3  # M2 (10 pax) closes with tank margin
    radii = [r["radius_km"] for r in rows]
    assert radii == sorted(radii, reverse=True)  # more payload, less radius
    for r in rows:  # take-off never exceeds MGW (1e-6 kg: float round-off of the mass sum)
        assert r["takeoff_kg"] <= baseline.mgw_kg + 1e-6


def test_mass_without_hover_at_sea_level_has_no_power_ceiling(baseline: SizedDesign) -> None:
    pp = Powerplant()
    weak = replace(pp, engine=replace(pp.engine, mcp_kw=0.71 * pp.engine.mcp_kw))
    sized = replace(baseline, design=replace(baseline.design, powerplant=weak))
    light, mgw = hover_ceiling_vs_mass(sized, [8000.0, baseline.mgw_kg])
    assert light["mcp_m"] > 0.0
    assert light["top_m"] > light["mcp_m"]
    # hover at gross mass needs 72 % of the installed continuous power, a little more than is left
    assert mgw["mcp_m"] is None
    assert mgw["top_m"] > 0.0


def test_hover_ceiling_falls_with_mass_and_top_above_mcp(baseline: SizedDesign) -> None:
    rows = hover_ceiling_vs_mass(baseline, [8000.0, baseline.mgw_kg, 10500.0])
    top = [r["top_m"] for r in rows]
    mcp = [r["mcp_m"] for r in rows]
    assert top == sorted(top, reverse=True)
    assert mcp == sorted(mcp, reverse=True)
    assert all(t > c for t, c in zip(top, mcp, strict=True))  # TOP > MCP power at every mass


def test_tail_rotor_limits_hover_below_the_power_ceiling(baseline: SizedDesign) -> None:
    light, mgw, heavy = hover_ceiling_vs_mass(baseline, [8000.0, baseline.mgw_kg, 11000.0])
    assert light["tail_m"] > mgw["tail_m"]
    assert mgw["tail_m"] < mgw["mcp_m"]
    # Report value "about 980 m"; bisection step 10 m. It was 1,119 m in Rev3.9: the main
    # rotor torque in hover is 1.7 % higher (0.9 % from 248 -> 244 rpm, 0.7 % from the mass).
    assert mgw["tail_m"] == pytest.approx(978.5, abs=CEILING_TOLERANCE_M)
    assert heavy["tail_m"] is None and heavy["mcp_m"] is not None  # torque limit at sea level


def test_speed_limits_fall_with_altitude(baseline: SizedDesign) -> None:
    rows = speed_altitude_envelope(baseline, [0.0, 3000.0])
    for key in ("vmax_power_kt", "tip_mach_kt", "stall_kt"):
        assert rows[1][key] < rows[0][key]
    # Power V_max below the tip-Mach limit at sea level: the design is power-limited.
    assert rows[0]["vmax_power_kt"] < rows[0]["tip_mach_kt"]


def test_span_loading_integrates_to_rotor_thrust(baseline: SizedDesign) -> None:
    out = hover_span_loading(baseline)
    mesh = blade_mesh(baseline.design.aircraft.rotor)
    radius = baseline.design.aircraft.rotor.radius_m
    thrust = radius * float(np.dot(mesh.weights, out["thrust_n_per_m"]))
    # Same quadrature the BEMT uses for the total; 1e-9: round-off of a 42-point sum.
    np.testing.assert_allclose(thrust, out["rotor_thrust_n"], rtol=1e-9)
    assert max(out["load"]) < 1.0  # no stalled station in hover at MGW


def test_power_curve_lift_drag_definition_and_split(baseline: SizedDesign) -> None:
    rows = [r for r in power_curve(baseline)["rows"] if r["h"] == CRUISE_ALTITUDE_M]
    assert rows[0]["parasite"] == 0.0 and rows[0]["lift_drag_e"] == 0.0  # hover: no V, no D
    induced = [r["induced"] for r in rows if r["kt"] >= 40]
    assert induced == sorted(induced, reverse=True)  # momentum: v_i ~ 1/V in forward flight
    r = rows[-1]
    main = r["induced"] + r["profile"] + r["parasite"]
    # L/D_e = m g V / P_main by definition [Leishman2006, §5.6]; same arithmetic, round-off only.
    expected = baseline.mgw_kg * G_M_S2 * r["kt"] * KNOT_M_S / (1e3 * main)
    assert r["lift_drag_e"] == pytest.approx(expected, rel=1e-12)


def _induced_velocity_m_s(vh_squared: float, speed: float, axial: float) -> float:
    """Positive root of v^2 (V^2 + (V_z + v)^2) = v_h^4 [Leishman2006, Ch. 2]."""
    roots = np.roots([1.0, 2.0 * axial, speed**2 + axial**2, 0.0, -(vh_squared**2)])
    return float(max(roots[np.isreal(roots)].real))


@pytest.mark.parametrize(
    ("altitude", "largest"),
    [(0.0, 0.045), (CRUISE_ALTITUDE_M, 0.058)],  # report values, one decimal in per cent
)
def test_lecture_equation_uses_the_trim_state_of_each_speed(
    baseline: SizedDesign, altitude: float, largest: float
) -> None:
    rows = [r for r in power_curve(baseline)["rows"] if r["h"] == altitude]
    for r in rows:
        # Same drag area, density and speed: the parasite terms are one formula, round-off only.
        assert r["notes"]["parasite"] == pytest.approx(r["parasite"], rel=1e-12)
    # Same thrust: the induced powers differ by kappa and by the flow D V / T through the tilted
    # disc, which the lecture form leaves out (0.2 % at 40 kt, 1.0 % at 155 kt at sea level).
    # That flow is solved here from the momentum quartic, so the tolerance covers the root finder
    # of the rotor model only (1e-7 m/s of about 2 m/s). The hover thrust would give 5 % more.
    rotor = baseline.design.aircraft.rotor
    for r in (r for r in rows if r["kt"] >= 40):
        speed = r["kt"] * KNOT_M_S
        trim = level_flight(baseline.design.aircraft, baseline.mgw_kg, altitude, speed)
        lecture, tilted = (
            _induced_velocity_m_s(
                trim.thrust_n / (2.0 * hot_day(altitude).density_kg_m3 * rotor.disk_area_m2),
                speed,
                axial,
            )
            for axial in (0.0, 1e3 * trim.parasite_kw / trim.thrust_n)
        )
        expected = KAPPA_NOTES * lecture / (rotor.forward_induced_factor * tilted)
        assert r["notes"]["induced"] / r["induced"] == pytest.approx(expected, rel=1e-6)
    gap = [
        sum(r["notes"].values()) / (r["induced"] + r["profile"] + r["parasite"]) - 1.0
        for r in rows
        if r["kt"] >= 40
    ]
    assert max(map(abs, gap)) == pytest.approx(largest, abs=5e-4)
