# ADR 0024: Float-pack size from the CH-46 system documents, one gas bottle above the strut

Date: 2026-12-27 · Status: accepted; supersedes the pack estimate in ADR 0022, item 6

## Context

The stowed float was estimated from a 1 mm fabric and a packing factor of 3 (about 90 L with its
bottle). The user asked for manufacturer data.

## Decision

- **Pack volume = 0.0294 x inflated volume, a ratio of 34:1.** The CH-46 emergency flotation system
  stows a 136 ft^3 float in a pod of 3 x 23 x 100 in [Boeing1981HEFS, float pod section]. This is the
  pod envelope, not a measured pack volume. The overview of the same report gives a pod height of
  21 in (37:1); the detailed section is used because its volume is larger.
- **The fuel cell gives up 30 mm.** Each sponson float has 5.13 m^3 and needs a 150.6 L pack. The aft
  wall of the cell moves from x 7.85 to 7.82 m, and the bay between the cell and the strut
  (x 7.82-8.09 m) then has 154.2 L. Usable fuel is 2,404 L against 2,359 L needed.
- **The gas bottle is outside the bay.** Each sponson has one nitrogen bottle, 0.33 m in diameter and
  0.63 m long, with its axis along y. It is above the gear strut at x 8.10-8.43, y 1.46-2.09 and
  z 1.13-1.46 m, 0.18 m from the swinging wheel (at least 0.05 m is needed). The pressure is 207 bar
  [FAA1996Ditching]. The size is for -10 °C with the real-gas factor of nitrogen [Bell2014]: 35.4 L of
  gas is needed and the bottle holds 37.7 L.

## Consequences

- The pack fits with a margin of about 2 %, so the bay must stay free of brackets and pipes.
- The fuel margin is 1.9 %.
- The ratio is from one 1981 system. A supplier quote is still needed before detail design; modern
  fabric may pack smaller.
- No mass change: the float mass is inside the 165 kg maturity allowance.

## Alternatives rejected

- **Keep the fabric estimate**: about 90 L with the bottle, against 150.6 L for the pack alone.
- **Two bottles beside the strut**: the first version of this decision; one bottle above the strut is
  simpler and farther from the wheel.
- **Move the cell forward**: it would run into the tapered sponson nose (ADR 0022, item 4).
