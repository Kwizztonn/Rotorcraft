# Round 23 spec: aero and performance talk, corrected final deck, door aft

Date: 2026-12-23. Source: user request of round 23; earlier decisions reused (the Design Brief governs,
Rev3.8 is frozen in ADR 0021).

## Goal

A five-minute Aerodynamics + Performance talk that agrees with the Brief, the code and the team's final deck.

## Scope

1. Compare the inputs (passenger, crew, baggage, missions, limits) with the Design Brief, and the results
   with the lecture equations and the separated book chapters.
2. `Team3_Aero_Performance_5min.pptx`: 6 talk slides, 20 backup slides, English and Turkish notes.
3. `Team3_Aero_Performance_QA.docx`: likely questions with answers, sources and the known weak points.
4. `Team3_Final_Sunum_Rev2.1.pptx`: the team's Final Rev2 (115 slides) with wrong text, labels and one old
   chart corrected in place, and one note per slide. Systems drawings unchanged.
5. The cabin door moves aft in the code and in the CAD documents.

## Open team decisions

- Door surround at frame F4 (x 7.30 m), which the aft door cuts (now ADR 0025).

Decided 2026-12-23 (user): the values used in the calculations hold, so the cabin floor is z 1.33 m
(ceiling 3.11 m) and the fuel cell section 690 x 840 mm. Final deck slides 17 and 80 follow; the
Creo model still has to be checked against them.

## Out of scope

Re-sizing; flare simulation, H-V diagram, dynamic stall and vibration analysis.

## Verification

`validate.py`, rendered pages, full pytest with coverage, ruff, mypy, lint-imports.
