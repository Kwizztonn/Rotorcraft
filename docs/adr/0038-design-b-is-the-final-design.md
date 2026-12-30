# ADR 0038 — Design B is the final design; Rev. 4.0 is the reserve

Date: 2026-12-30 · Status: accepted (user) · Design: Design B (RTM322-01/9A, rotor 17.16 m)

## Context
The hover on one engine needs a 30-second rating. The Brief allows 137 % of the continuous power. The type certificate of the
CT7-8A6 (Rev. 4.0) gives 122 %, that of the RTM322-01/9A (Design B) gives 137 %. ADR 0036 and 0037 calculated both designs
completely with the same program. The user asked for one design that meets as many requirements as possible.

| | Rev. 4.0 | Design B |
|---|---|---|
| One-engine hover margin, Mission 1, rule of the Brief / certificate, kW | +14 / −214 | +11 / +9 |
| MGW, kg | 9,670 | 9,456 |
| Length with rotors turning (limit 20.88 m), m | 20.10 | 20.85 |
| Aircraft for 200 passengers in 12 h per mission, calm / 35 kt side wind | 9 / 10 | 10 / 10 |
| Distance of long-range cruise to blade stall, kt | 10 | 5 |
| Fuel per day, kg | 43,302 | 40,951 |

## Decision
1. **Design B is submitted.** It is the only one of the two that hovers on one engine with both readings of the 30-second rating.
2. **Rev. 4.0 stays in the repository as the reserve design**, with its group report and its two individual reports.
3. The slide decks are not changed; they show Rev. 3.9, which is an earlier state of the first design.

## Consequences
- The report of Design B is the group report of the team; Chapter 10 compares it with Rev. 4.0 and gives the reasons.
- The engine maker must confirm the delivery with modification C3098 (continuous power 1,611 kW). Without it the margin is
  −32 kW with the rule of the Brief and +20 kW with the certificate.
- Only 0.03 m of length and 5 kt of stall margin remain, and the daily service needs ten aircraft in calm air.
- The constants of the program stay those of Rev. 4.0; `scripts/design_b.py` replaces them for Design B in its own process.
