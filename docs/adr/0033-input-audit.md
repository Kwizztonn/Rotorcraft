# ADR 0033: One audit of all fixed inputs

Date: 2026-12-28 · Status: accepted; the findings are not applied, the user decides

## Context

The stabiliser area had been a team value that nobody had tested until ADR 0031. The user asked to find all values of
this kind in one pass instead of one by one.

## Decision

- `docs/input-audit.md` lists every constant that the core uses and that has no source, says which calculation would show
  a wrong value and gives a verdict. Numbers written inside the core modules have their own section.
- `scripts/input_audit.py` sizes the aircraft again with 21 adverse changes, one at a time (`assets/input_audit.json`).
- `tests/test_input_audit.py` fails when a new constant has neither a source nor a row in the list.
- Rev3.8 is frozen, so a finding that changes a frozen number is reported and not applied.

## Results

- Three inputs break a requirement on their own: fuel flow (Mission 2 loses a passenger), hover induced factor +5 % and
  hover download 7 % (OEI hover margin below zero).
- The take-off mass moves by 1.7 % at most.
- New findings: hover download 3 % is low (4.7 to 5.0 % calculated), the mass groups are booked about 0.2 m too low, the
  side area is low (enough margin), the tail-rotor limit C_T/sigma 0.12 has no source, mast bending has only a hand check.

- One error, corrected: the Category A runway take-off distance was 875 m and is 221 m with the Brief rating (certificate
  rating: 1,039 m and 287 m). Changing the procedure by a little moved it by a factor of four, which showed the error.

## Limits

The audit looks for wrong inputs, not wrong equations; those were checked in ADR 0029 and ADR 0030. Errors that come together
are only added up. A list is only as good as its judgement: the test checks that a row exists, not that it is right.

## Alternatives rejected

- **Correct the download and the heights now**: OEI margin, CG tables, drawings and the individual report would change.
