# ADR 0014: Presenter deck with sections, dividers, systems slides and a backup part

Date: 2026-12-08 · Status: accepted

## Context
The team found the deck dense (53 slides, about 100-320 words each, many tables at 10-11 pt)
and some explanations thin. Presentation guidance (assertion-evidence style: one idea per slide,
an assertion headline, body text 18-24 pt, details in backup slides) asks for a storyline the
audience can follow and fewer details on the main slides. The Systems part had one table
slide for flight controls, electrical, avionics and fuel.

## Decision
- **Storyline of seven questions** (`app/deck_slides_flow.py`): requirements and configuration;
  mass and fuel; main rotor and blade; control, tail and clearance; powerplant and OEI; cabin and
  systems; cost and closure. An agenda slide lists them with their pages.
- **Section dividers** state the question, a one-sentence answer and three numbers read from
  `review.json`, so each section opens with its conclusion.
- **Backup section after the summary** holds the inputs and checks the main slides rely on:
  benchmarks, method and conditions, AFDD inputs, CG table, propulsion weight, fuel model and
  ledger audit, literature slides, blade inputs and comparison, forward-flight trim, tip sources,
  blade trace, reference rotors, references. No slide is deleted; page references follow the
  new order through `pg()`.
- **Four systems slides** (`app/deck_slides_s.py`): system masses with the AFDD ranges, cockpit
  and avionics, flight controls and electrical power, powerplant installation. The avionics fit
  and the electrical architecture are Team 3 design choices and say so on the slide. Renders from
  the Sunumatik kit carry the caption "Illustrative render ... not Team 3 geometry".

## Consequences
- 66 slides: 49 in the main flow (including agenda and 7 dividers) and 17 in the backup.
- The main content slides keep their existing layout and font sizes; slides that still carry
  10-11 pt tables (compliance matrix, mass closure, AFDD group table, rotor sweep, powerplant
  ratings) are the next candidates for splitting.
- The swashplate pitch equation on the controls slide cites Leishman (2006) without a verified
  section number (UNVERIFIED).
