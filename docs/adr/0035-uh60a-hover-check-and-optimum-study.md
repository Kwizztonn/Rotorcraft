# ADR 0035 — UH-60A hover check, under-floor tank and optimum study

Date: 2026-12-29 · Status: accepted (validation); the two studies change nothing · Design stays Rev. 3.9

## Context
The user asked for a comparison of the hover model with measured UH-60A data, for the effect of fuel tanks under the cabin
floor (the first layout), and whether Rev. 3.9 is really the optimum for the Design Brief.

## 1. Hover model against UH-60A flight tests
`core/hover_validation.py` runs the unchanged hover model (κ factor, drag polar, root cut and tip credit of our rotor) with the
UH-60A main rotor and compares it with the fits of [Bousman2001]. Engine power → rotor shaft × 0.87 [Shinoda2002]; download
4.0 to 2.9 % of thrust over the range.

- The model needs more power in the whole range C_T/σ 0.069 to 0.106. At our C_T/σ of 0.078: **+7.6 %** (aircraft without
  wing-store fairings) and **+4.3 %** (with fairings).
- The two test groups differ by 3 % and engine power is uncertain by up to 4.5 %. The check gives no sign that hover power is
  too low, but it cannot prove an OEI margin of 17 kW (0.8 %). No credit is taken.
- Not tested: six blades, our anhedral, our taper. The UH-60A twist is modelled as linear.
- Equation (4) of [Bousman2001] prints a_0 = 6.0892e-6. Its Table 2 and Figure 1 need e-5, which is used.

## 2. Fuel under the cabin floor (study only)

| | Sponsons (Rev. 3.9) | Under floor, same sponsons | Under floor, small sponsons |
|---|---|---|---|
| MGW / empty mass, kg | 9,614 / 6,354 | 9,614 / 6,354 | 9,588 / 6,340 |
| Mission 2 fuel, kg | 1,922 | 1,922 | 1,911 |
| V_LRC, kt | 164.8 | 164.8 | 166.3 |
| OEI hover margin M1, kW | +17 | +17 | +23 |
| Mission 2 passengers | 10 | 10 | 10 |
| CG height at take-off, m | 2.199 | 2.193 | 2.195 |
| CG travel by fuel burn M1 / M2, mm | −15 / −23 | −24 / −37 | −24 / −36 |

V_LRC here is the speed of the first cruise segment. The empty mass does not include a stronger floor or tank protection.

The first tank box (x 5.85 to 7.75 m) holds about 2,163 L and 2,359 L are needed, so it would grow to x 5.66 to 7.75 m. The gain
of the third column needs the old small sponsons, and the retracted main gear and the floats do not fit in them. Without them the
gain is zero. The tank would also take the crush zone below the seats. **Fuel stays in the sponsons (ADR 0019).**

## 3. Is Rev. 3.9 the optimum? (every row sized again, except the fixed-MGW rows)

| Case | MGW, kg | Fuel per day, kg | M2 pax | Aircraft | OEI M1 / M2, kW | Stall ratio at 165 kt |
|---|---|---|---|---|---|---|
| **Rev. 3.9** | 9,614 | 43,010 | 10 | 9 | +17 / +111 | 0.90 |
| Cruise 145 / 155 kt | 9,609 / 9,608 | 42,739 / 42,743 | 10 | 10 | +18 / +111 | 0.90 |
| Cruise 160 / 180 kt | 9,610 / 9,636 | 42,872 / 44,196 | 10 | 9 | +17, +13 / +111 | 0.90 |
| R 8.0 / 8.4 m | 9,533 / 9,701 | 42,629 / 43,481 | 10 | 9 | +29, −2 / +125, +91 | 0.99 / 0.82 |
| 235 / 255 rpm | 9,567 / 9,643 | 42,282 / 43,459 | 10 | 9 | +65, −14 / +159, +81 | 1.05 / 0.83 |
| Chord 0.45 / 0.53 m | 9,501 / 9,729 | 42,327 / 43,718 | 10 | 9 | +72, −40 / +165, +56 | 0.99 / 0.82 |
| 242 rpm, chord 0.51 m | 9,646 | 42,983 | 10 | 9 | +14 / +109 | 0.92 |
| 236 rpm, chord 0.54 m | 9,703 | 43,105 | 10 | 9 | −2 / +95 | 0.93 |
| R 8.0 m, chord 0.53 m | 9,640 | 43,264 | 10 | 9 | −23 / +74 | 0.91 |
| R 8.3 m, 242 rpm | 9,632 | 42,859 | 10 | 9 | +34 / +127 | 0.92 |
| R 8.4 m, 238 rpm | 9,658 | 42,819 | 10 | 9 | +43 / +136 | 0.92 |
| MGW fixed at 9,750 kg | 9,750 | 41,675 | 11 | 9 | −22 / +74 | 0.92 |
| MGW fixed at 9,900 kg | 9,900 | 38,769 | 12 | 8 | −66 / +32 | 0.93 |
| MGW fixed at 10,050 kg | 10,050 | 37,414 | 13 | 8 | −109 / −11 | 0.95 |

- Rev. 3.9 is a good compromise, not a proven optimum. A slower, smaller or narrower rotor saves up to 1.7 % fuel and gains
  OEI power, but the blade is then at the stall limit in cruise. The cases with the same stall ratio lie within 0.6 % fuel.
- The one better direction is a slightly larger and slower rotor: R 8.4 m at 238 rpm gives +43 kW instead of +17 kW and 0.4 %
  less fuel for 44 kg more MGW. With the present 10.2 m tail arm its tip gap is only 0.11 m, and the team rule is 0.30 m, so the
  boom must grow by about 0.2 m (D 20.5 m, limit 20.88 m; the boom mass, about 3 kg [ADR 0016], is not in the row). Passengers
  and fleet do not change. This would be a new revision with new drawings; it is offered, not applied.
- Least fuel is at 145 to 155 kt (−0.6 %), but the fleet then needs ten aircraft and the Brief prescribes V_LRC.
- Ten passengers are the maximum for this MGW: an eleventh needs 116 kg and 64 kg are free.
- A heavier aircraft would cut the fleet to eight and the fuel by 10 %. The Brief (§2.3) fixes MGW by Mission 1, with 16
  passengers and only the fuel for 193 km, and it starts both missions at that MGW. The heavier aircraft also misses the
  one-engine hover in Mission 1. It is therefore reported as a possible question to the instructor and not adopted.

## Consequences
No design value, drawing or deck changes. Reports: Performance §3.5, abstract, 8.4, 9.3, 9.4; group report Appendix D.
