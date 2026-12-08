# ADR 0011: Point-performance module and empty-mass fleet benchmark

Date: 2026-12-08 · Status: accepted

## Context
The course role table gives the performance role "point and mission
performance, power, OEI and autorotation". The deck had the mission, power
curve and OEI, but no point performance (rate of climb, ceilings, maximum
speed, autorotation) as Lecture 8 asks [UUM527E-8]. The team also felt the
empty mass was too light for real helicopter materials, and asked for the
Systems lecture [UUM527E-Systems] to be used.

## Decision
- New `core/point_performance.py` at MGW, ISA+15, sea level and 1,830 m:
  - climb V_c = (P_MCP − P_req) η / (k W) with the mission climb factor
    k = 1.12 [Johnson2013, §7.2.3]; best climb at V_mp;
  - autorotative descent V_d = (P_req − P_acc) η / W, minimum at V_mp
    [Johnson2013, §7.2.3; Prouty1990, Ch. 3];
  - V_max where P_req meets MCP (power limit only);
  - HOGE ceilings on TOP and MCP, service ceiling at 0.3 m/s by bisection
    [UUM527E-8; Johnson2013, §7.2.5]; search stops at 6,000 m because the
    lapse law is fitted below 2 km;
  - fastest stall-free speed at 1.15 g, 1,830 m [Leishman2006, §6.4.3].
- Review key `point`, figure `point`, slide "Performance · Point".
- Empty mass: no change. Fleet data put our empty/MGW (0.66) above H175
  (0.60) and S-92A (0.57-0.60); AFDD is a fleet regression with technology
  factor 1, i.e. fleet-average materials with no composite credit. The
  Systems lecture asks for proven technology and conservative weights, so the
  AFDD masses stay. The weight slide shows the comparison.

## Consequences
- Sizing and goldens unchanged.
- The energy method fails in vortex-ring state, so the curves start at 20 kt.
- The service ceiling is above the 6,000 m search top and is shown as
  "> 6,000 m"; it is not a design claim.
- V_max is power-limited only; gearbox torque, drag divergence and retreating
  blade stall are not applied (stall at 1.15 g is reported separately).
- Fleet empty masses come from manufacturer web data found by search; the
  full documents could not be fetched from this session (network policy).
