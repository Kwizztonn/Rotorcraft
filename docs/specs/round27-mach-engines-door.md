# Round 27 spec: Mach and advance ratio, engine alternatives, float pack, door surround

Date: 2026-12-27. Source: user request of round 27. Rev3.8 stays frozen (ADR 0021); no interview, because the
request listed the items.

## Goal

Close the open points of the instructor-comment document and answer three questions: do we pass the speed of
sound or M_dd, what does the advance ratio say, and what would other engines change?

## Scope

1. Nose gear retracts aft: decided (ADR 0022).
2. Float-pack size from published measurements (ADR 0024).
3. Preliminary surround for the aft door at frame F4 (ADR 0025).
4. MATLAB look for data charts; schematics unchanged (ADR 0026).
5. Mach and M_dd over the disc and over cold days; advance-ratio sweep and tip-speed trade (ADR 0023).
6. Engine alternatives as a screening study, including three-engine layouts and the CH-53 engines (ADR 0023).
7. Colab notebook for PDF to Markdown with equations, page index and page images.

## Out of scope

- A new design point, a new rotor, or a cost study for another engine.
- Finite-element analysis, joints and fatigue of the door surround.
- The team's Rev2.2 deck and the course report.

## Verification

- ruff, mypy, lint-imports, full pytest with coverage, critical coverage, test ratio.
- `validate.py` and rendered pages for both decks and the CAD document.
- The notebook's conversion cell run on scanned and digital chapters; Colab itself is not available here.
