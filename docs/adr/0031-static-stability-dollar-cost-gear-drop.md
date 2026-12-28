# ADR 0031: Static stability, dollar cost estimate and landing-gear drop check

Date: 2026-12-28 · Status: accepted for the calculations; the size of the stabiliser is open, the user decides

## Context

The role table of the team names static stability, landing gear, avionics and a market and competitor analysis. The group
report had only short remarks on them. The user also missed money in the cost section. Rev3.8 is frozen: masses, powers,
fuel, speeds and dimensions must not change, and the main part of the report must stay within 25 pages.

## Decision

- **Static stability** (`core/static_stability.py`): dM/dalpha and dN/dbeta with fixed controls at constant speed. Rotor
  derivatives from [Bramwell2001, Ch. 5], fuselage and tails from [Prouty1990, Ch. 8].
- **Cost:** the Brief (p. 16) says that costs "shall not be dollarized", so the mission cost factors stay the answer.
  `core/cost.py` adds a separate estimate in 2025 dollars: price from [HarrisScully1998], maintenance from the NDARC cost
  model, fuel from the EIA average. It is in Appendix H.2 and one sentence in Section 6.10 points to it.
- **Landing gear** (`core/gear_drop.py`): energy balance of the limit and the reserve-energy drop of 14 CFR 29.725 and
  29.727, with a stroke of 0.25 m and a strut efficiency of 0.80.
- The report headings follow the course template, so the details go to a new Appendix H.

## Results

| Quantity | Value |
|---|---|
| Pitch, 9,614 kg, 60 to 165 kt, front CG | −7 to +32 kN m/rad (negative is stable) |
| Pitch, 9,614 kg, 60 to 165 kt, rear CG | +5 to +77 kN m/rad |
| Stabiliser area for neutral pitch, worst case | 6.3 m² (design 3.0 m²) |
| Yaw, all cases | +71 to +328 kN m/rad (positive is stable) |
| Price of one aircraft | 31 million US$ of 2025, range 25 to 37 million |
| Maintenance and fuel per flight hour | 2,030 + 414 US$ |
| Ground load factor, limit and reserve drop | 1.43 and 1.52 |

**The aircraft is not stable in pitch without help at most speeds.** The stabiliser area stays at 3.0 m², because it is
frozen. The next phase must choose a larger stabiliser or a stability system that still works after a failure.

## Limits

- The H-force derivative of Bramwell leaves out the change of the disc tilt. A numerical integration over the disc in
  the test shows an effect of at most about 4 kN m/rad.
- Stability with speed, damping, dynamic stability and the pitching moment of the airframe in trim are not calculated.
- The price equation is from 1994. The consumer price index is a weak guide for helicopter prices.
- Tyres, side loads, emergency lowering and ground resonance are not checked.

## Alternatives rejected

- **Dollars as the main cost result**: against the Brief.
- **Enlarge the stabiliser now**: changes mass, drag and the helideck layout of a frozen design.
- **A new main-part section for stability**: changes the template headings.
