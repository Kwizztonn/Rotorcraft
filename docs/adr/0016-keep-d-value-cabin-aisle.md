# ADR 0016: Keep D = 20.09 m; widen the cabin aisle to CS 29.815

Date: 2026-12-08 · Status: accepted

## Context
The rotors-turning length is D = 20.09 m against the RFP limit of 20.88 m (§2.2); the team
asked whether growing to 20.80 m pays off in performance, aero, mass or passengers. The
main-rotor radius is bound by the 0.30 m tip-gap rule at the 10.20 m tail arm, so a larger
rotor needs a longer tail arm: at constant gap, ΔD = 2 ΔR.

A seat-by-seat check of the cabin found the 4-abreast layout (0.44 m seats, columns at
±0.47 and ±0.93 m) left a 0.50 m aisle (the slide said 0.48 m), below the 0.51 m (20 in)
that CS 29.815 and 14 CFR 29.815 require at 25 in or more above the floor for 11-19 seats.

## Study (exploratory, full M1/M2 closure, not kept in the package)
R and the tail arm grow together (tip gap 0.31 m kept), tip speed constant (rpm ∝ 1/R),
tail boom +3.0 m² wetted area per metre (AFDD fuselage mass, Cf 0.004 drag), Ø3.38 m tail.

| Case (D = 20.80 m unless stated) | R, m | MGW, kg | Hover, kW | 135 kt, kW | OEI M1 margin, kW | M2 pax | Fuel/day, kg |
|---|---|---|---|---|---|---|---|
| Baseline, D = 20.09 m | 8.20 | 9,650 | 2,172 | 1,627 | +63.7 | 10 | 45,300 |
| Same chord (σ ∝ 1/R) | 8.55 | 9,763 (+112) | 2,146 (−27) | 1,621 (−6) | +85.3 (+22) | 10 | 45,298 |
| Same solidity | 8.55 | 9,826 (+176) | 2,178 (+6) | 1,643 (+16) | +54.5 (−9) | 10 | 45,698 |
| Same rpm (tip speed +4 %) | 8.55 | 9,812 (+162) | 2,199 (+26) | 1,662 (+35) | +33.4 (−30) | 10 | 46,069 |
| Same solidity, D = 20.88 m | 8.59 | 9,847 (+196) | 2,179 | 1,645 | +53.0 | 10 | 45,748 |

At constant MGW the best case adds 64 kg of blades and hub, 30 kg of drive (lower rpm,
higher torque) and 5 kg of boom; the induced-power saving is small because the disc loading
is already 45.7 kg/m² and cruise power is profile- and parasite-dominated. Fleet size (10)
and M2 passengers (10, mass-limited, not seat-limited) do not change in any case. A fifth
seat row would not help either: M1 is fixed at 16 passengers and M2 runs out of mass first.

## Decision
- Keep R = 8.20 m, tail arm 10.20 m, D = 20.09 m. The 0.79 m below the RFP limit stays as
  growth and tolerance margin. The only gain (OEI hover margin +22 kW, static OEI mass
  limit +200 kg) costs 112 kg of MGW, and the OEI margin is already positive.
- Seat columns move to ±0.48 / ±0.94 m: aisle 0.52 m ≥ 0.51 m, four seats 2.32 m inside
  the 2.55 m cabin. Seat width, depth and the aisle rule are constants; a test checks the
  rule. Extra-broad passengers (shoulders ≥ 22 in, UK CAA CAP 1145) need seats next to
  Type III/IV push-out exits [CAACAP1145, UNVERIFIED current text]; the exit layout is not yet sized against this (open item).

## Consequences
- The lateral CG moves by about 1 mm; the M1/M2 closure is unchanged (seat x unchanged).
- Hover trim outside the collective range now raises `ConvergenceError`, so the WAT curve
  runs to the 12,000 kg FPSO deck limit (ADR 0015 stopped at 11,000 kg).
