# Round 30 spec: a type-certificated engine for the 30-second OEI requirement

Date: 2026-12-30. Source: the user's request ("is there a certificated engine that meets the 30-second OEI
requirement; put it in and show in a separate report how all results change, with systems, fuel and CAD").
Rev3.9 stays frozen: its numbers, drawings and reports do not change.

## Scope

1. Search for certificated engines, two and three per aircraft; the Rev3.9 aircraft is closed again with each one.
2. The user prefers two engines. If none works, take the three-engine option with the least gross mass. Also
   evaluate three of the present CT7-8A6.
3. A twin that meets the requirement with the certificate rating: engine, rotor, tail boom, engine bay.
4. Every result the Design Brief and the course ask for, before and after: sizing, missions, performance, engine
   failure, Category A, stability, mass and CG, systems, fuel cells, gear, floats, cost, fleet, CAD drawings and tables.
5. A separate report (`docs/reports/Team3_Engine_Alternative_Report.tex`) and a CAD package of the alternative.

Out of scope: changing Rev3.9, slides, the Creo model itself, detail design of a new gearbox or cowling.

## Rules

- Requirement: hover at the Mission 1 destination (FPSO, sea level, ISA+15) on the remaining engines, with the
  30-second rating of the type certificate and with 137 % of MCP of the Brief.
- Same methods, assumptions and code as Rev3.9; only the inputs of the case change (ADR 0036).
- Second-hand engine data is marked in the report. Fuel consumption stays at the Rev3.9 value unless a source gives another.

## Verification

- Golden tests of Rev3.9 and a fresh `output/review.json` show no change.
- `tests/test_engine_alternative.py`: cases, committed results, requirement of the matched case, report numbers.
- `viz/team3/check_model.mjs` accepts the geometry of the matched case.
