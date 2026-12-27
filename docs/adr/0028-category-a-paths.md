# ADR 0028: Category A paths from one power balance

Date: 2026-12-27 · Status: accepted by the assistant on the user's request; speeds and accelerations are team choices

## Context

The Brief asks for Category A take-offs and landings. The code had a power check and an energy check of the
rejected landing, but no take-off path and no flight after a failure at the LDP. The landing check credited the
descent with 1.12 m g w, more than the momentum theory gives at low speed, and left out the load factor of the
flare. It showed 100 % rotor speed in both missions, which was too good.

## Decision

- `core/oei.py`: `PowerMap` tabulates the steady power P(V, w) of the frozen level-flight model at sea level and
  adds the load factor and the acceleration work. The landing uses it.
- `core/cat_a_takeoff.py`: the continued flight solves the same balance for the climb rate; the rejected take-off
  prescribes the path and gives the rotor speed. The TDP is the lowest point on a grid that meets the rules.
- The Brief rating is the design basis, the certificate rating is shown next to it.

## Consequences

- Landing rotor speed: 97 % (M1) and 99 % (M2) with the Brief rating; 87 % and 92 % with the certificate rating.
  The certificate rating therefore misses the team floor of 90 % in M1.
- Take-off with the Brief rating meets every rule on the runway and on the helideck. With the certificate rating
  M1 sinks 22 m below the deck, and some rejected take-offs fall below 90 %.
- `test_rejected_landing_profile` expected at least 90 % for the superseded mass of 9,916 kg. That mass is above the
  one-engine hover limit (9,439 kg) and now falls below 90 %; the test checks this and the Rev3.8 mass.

## Alternatives rejected

- **Prescribed continued path**: hides the height loss, which is the result the rule asks for.
- **Optimal control of the path**: more accurate, but it needs a pilot and pitch model that the design does not have.
