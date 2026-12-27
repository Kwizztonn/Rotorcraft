# ADR 0024: Float-pack size from measured packs, gas bottles beside the strut

Date: 2026-12-27 · Status: accepted; supersedes the pack estimate in ADR 0022, item 6

## Context

The stowed float was estimated from a 1 mm fabric and a packing factor of 3 (about 90 L with its
bottle). The user asked for manufacturer data.

## Decision

- **Pack volume = 0.0268 x inflated volume.** The CH-46 emergency flotation system stows a 136 ft^3
  float in a 3 x 21 x 100 in pod, a measured ratio of 37:1 [Boeing1981HEFS].
- **Bottles are separate**, at 207 bar, the pressure of the S-76 system [FAA1996Ditching].
- Each 5.13 m^3 sponson float then needs a 137.5 L pack. The bay between the cell and the strut has
  139.1 L, so the bottles do not fit there too. Two 0.24 x 0.50 m bottles go beside the strut,
  x 8.21-8.45 m, z 0.95-1.45 m, 0.13 m from the swinging wheel.

## Consequences

- The pack fits with 1 % margin, so the bay must stay free of brackets and pipes.
- The ratio is from one 1981 system. A supplier quote is still needed before detail design; modern
  fabric may pack smaller.
- No mass change: the float mass is inside the 165 kg maturity allowance.

## Alternatives rejected

- **Keep the fabric estimate**: about 90 L with the bottle, against 137.5 L for the pack alone.
- **Move the cell forward**: it would run into the tapered sponson nose (ADR 0022, item 4).
