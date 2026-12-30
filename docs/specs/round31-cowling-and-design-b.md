# Round 31 spec: engine cowling of the main design (Rev4.0) and the complete Design B

Date: 2026-12-30. Source: the user's requests: calculate Design B completely and write a second report like the group
report, then compare both; correct the engine cowling of the main design with all its effects; keep the fuel in the
sponsons and use a stabiliser of 4.0 m² in both designs; put fuel under the floor only if more volume is needed.

## Scope

1. **Rev4.0 of the main design.** Cowling around the certificate envelope of two CT7-8A6 engines, 244 rpm instead of
   248 rpm, stabiliser 4.0 m² instead of 3.0 m² (ADR 0037). Everything that depends on them is calculated again: sizing,
   missions, performance, engine failure, Category A, stability, mass and CG, clearances, systems, cost, fleet, input
   audit, figures, CAD drawings and tables, renders.
2. The group report and the two individual reports (layout, performance) follow Rev4.0.
3. **Design B**: 2 x RTM322-01/9A with C3098 and the rotor of ADR 0036, with the same stabiliser area. The complete
   review, input audit and stabiliser study (`scripts/design_b.py`).
4. `docs/reports/Team3_Design_B_Report.tex`: same chapters, tables and figures as the group report, plus a comparison of
   both designs.

Out of scope: presentations (the user did not ask for them; they still show Rev3.9), the Creo model itself, detail design.

## Rules

- Both designs use the same methods, assumptions and code; only inputs differ.
- A number in a report comes from `output/review.json`, `output/design_b/*.json` or an `assets/*.json` file. Numbers that the
  review does not hold come from `scripts/report_extras.py`.
- The fuel stays in the sponson cells. A floor tank is added only if the cells are too small (they are not: main design
  2,367 L of 2,404 L, Design B 2,278 L).
- Limits of the study are written in the reports: flow from the wider cowling to the tail, cooling of the engine bay, the same
  hover download.

## Verification

- Golden values of the closure in `tests/test_sizing.py`; report numbers in `tests/test_reports.py`.
- `scripts/report_extras.py` reproduces the numbers printed for Rev3.9 when it runs with the Rev3.9 constants.
- Every page of every PDF and every drawing is looked at.
