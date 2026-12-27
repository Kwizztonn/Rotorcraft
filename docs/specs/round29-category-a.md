# Round 29 spec: Category A take-off paths

Date: 2026-12-27. Source: the user's request ("take-off path and rejected take-off are missing, add them").
Rev3.8 stays frozen (ADR 0021).

## Scope

1. Path after an engine failure at the take-off decision point (TDP), up to 1,000 ft, and the rejected
   take-off: runway (9,614 kg) and FPSO helideck (M1 9,119 kg, M2 8,790 kg).
2. Flight after an engine failure at the landing decision point (balked landing).
3. Both one-engine ratings: 137 % MCP of the Brief (design basis) and the type certificate (sensitivity).
4. Group report: Sections 6.7 and 6.8, Appendix F, compliance table. Two rows of the table were stricter than
   the Brief: it asks for an explanation of the 50 ft fuel-cell drop, not for a test, and accepts an energy and
   power analysis for the flight after a failure at the LDP.

Out of scope: height-velocity diagram, wind, ground effect, pilot and rigid-body dynamics, slides.

## Rules

- 14 CFR 29.59-29.62, 29.67 and 29.85: 15 ft clearance, 35 ft screen, V_TOSS up to 200 ft, 100 ft/min at 200 ft,
  150 ft/min at 1,000 ft. An elevated deck allows a descent below the deck if every part clears the edge by 15 ft.
- Team limit: rotor speed at least 90 %.

## Verification

- `tests/test_cat_a_takeoff.py`: energy balance of the power map, limits, invalid input, path rules.
- `tests/test_reports.py` compares the report numbers with `output/review.json`.
- All other numbers of `output/review.json` are the same as before the change.
