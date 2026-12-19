# ADR 0021: Design freeze at Rev3.8

Date: 2026-12-19 · Status: accepted

## Context

The CAD model is built next from the Rev3.8 numbers. Before that the user asked for three things:

- A check of the remaining aerodynamics, performance and systems chapters of the textbooks
  (book_seperated folder).
- A check of every rule of the Design Brief, which is the governing constraint.
- A dimension deck for the CAD work, next to the DOCX.

The interview answer was: freeze at Rev3.8, make small model edits where a chapter calls for them,
and keep the Brief as the main limiter.

## Decision

1. **Freeze.** The Rev3.8 closure is the design baseline for CAD and the final review. The
   goldens in `tests/test_sizing.py` and `tests/test_review.py` lock it:

   | Quantity | Value |
   |---|---|
   | MGW | 9,613.66 kg |
   | Empty mass | 6,354.10 kg |
   | Usable fuel | 1,922 kg |
   | M2 margin with 10 pax | 64.13 kg |
   | V_LRC at 1,830 m | 165.4 kt |
   | Fleet | 9 aircraft |

2. **Small model edits, outputs only.** None of them changes the sizing:
   - The hover roll attitude with the hub moment and the tail-rotor height
     [Bramwell2001, Eqs. 4.16-4.17] comes from the existing `flapping_trim` equilibrium. It is
     −3.24° to −3.29°, against −4.14° from the force balance alone. Seddon Ch. 8 quotes 2-3°.
   - `core/ops_limits.py`:
     - Vortex-ring band 0.23-1.25 v_h, i.e. 3.2-17.6 m/s of vertical descent, and vertical
       autorotation about 2 v_h, i.e. 28 m/s [Prouty1990, Ch. 2].
     - Tail-rotor drive design torque 2 × the hover torque, i.e. 3,045 N·m [Prouty1990, p. 116].
     - Seddon's V_max ≈ (P/ρf)^⅓ check: 190 kt, against 195 kt trimmed [Seddon2011, Ch. 7].
3. **Freeze record in the decks.** Two backup slides, "Book Check by Chapter" and "Operating
   Limits". The full audit is in `docs/chapter_audit.md`.
4. **CAD hand-over.** `deliverables/cad/Team3_CAD_Dimensions_Rev3.8.pptx` is built by
   `app/cad_deck.py` from the same drawings and row builders (`app/cad_tables.py`) as the DOCX.

## Consequences

- From here on, a change to a frozen number needs a new ADR and re-baselined goldens.
- Two book checks sit slightly above their band:
  - The hover roll, 3.3° against 2-3°.
  - The hinge offset, 4.7 % against 3-4 %.

  Both are recorded and both are accepted: the flapping stays inside the ±10° stops, and the
  sizing does not depend on either.
- Prouty Ch. 1 is a scanned PDF without a text layer and was not read. Its hover content is
  covered by Leishman Ch. 2-3, Johnson Ch. 3 and Seddon Ch. 2-3.

## Alternatives rejected

- **Re-size with the hub-moment roll or the book limits.** They do not enter the mission fuel or
  the empty mass, so a re-closure would change nothing but the goldens.
- **Replace the DOCX by the deck.** The user asked to keep both. The CSV tables stay with the DOCX.
