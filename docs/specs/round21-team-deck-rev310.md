# Round 21 spec: final team deck Rev3.10

Date: 2026-12-22. Source: user request of round 21; earlier decisions reused (Design Brief is the
governing constraint, Rev3.8 frozen in ADR 0021, fuel in the sponsons, group report left as is).

## Goal

One final team deck without repeated or contradicting content, equal to `output/review.json`.

## Scope

1. Base: the team's own `Team3_Ara_Sunum_Rev3_9_Aero.pptx` (120 slides), edited in place. The team's
   text, order and systems drawings stay; the drawings are not redrawn or moved.
2. Every number on the slides against `output/review.json`. A value that differs only by its
   condition (mass, altitude, speed) keeps its value and names the condition.
3. Remove slides that repeat another slide: old 65, 78, 83, 85, 117, 120. Result 114 slides,
   page numbers 1-114.
4. Realism check against the course notes and the separated book chapters. A mismatch is stated on
   the slide; the frozen sizing does not move.
5. A wrong number that comes from the code is fixed in the code first, with a regression test.
6. The same corrections go into the slide sources, so the generated review deck agrees.

## Out of scope

- Re-sizing; new CAD renders (the Creo pictures still show the under-floor tank and are labelled so).
- Prouty Ch. 1 (scan without a text layer).

## Verification

- `validate.py` on the three decks, every slide rendered and viewed.
- ruff, mypy, lint-imports, full pytest with coverage.
- Rev3.10 is an edited file, not a build output: a later model change needs a manual pass over it.
