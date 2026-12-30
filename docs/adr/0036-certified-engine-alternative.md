# ADR 0036 — Certified engine for the 30-second requirement: separate study

Date: 2026-12-30 · Status: study, offered and not applied · Design stays Rev. 3.9

## Context
Rev. 3.9 hovers on one engine with 137 % of MCP, the rule of the Brief (+17 kW), but not with the 30-second rating in the
type certificate of the CT7-8A6 (-211 kW). The user asked for a type-certified engine that closes the gap, for all results
with it (systems, fuel and CAD included), in a separate report. A twin is preferred; three engines are the fallback, and three
CT7-8A6 are evaluated too. Spec: `docs/specs/round30-certified-engine.md`.

## Decision
1. **Method as in ADR 0033.** `scripts/engine_alternative.py` runs every case in its own process, replaces the constants before
   `rotorcraft.core` is imported and calls the unchanged review. The package keeps one design. Results:
   `assets/engine_alternative.json`; drawings: `scripts/engine_alternative_drawings.py`.
2. **Engine count is a real input.** The one-engine-failed power is (count - 1) times the rating of one engine.
3. **Engine: RTM322-01/9A with C3098** [EASA2024E009]: MCP 1,611 kW, 30 s 2,204 kW, 232 kg. No certified twin engine passes as
   a simple exchange; this one misses by 96 kW. AL5512 has the power, but the aircraft grows by 1,051 kg and its rotor stalls.
4. **Rotor of Design B**: R 8.58 m, 232 rpm, c_e 0.43 m, twist -20°, tail arm 10.57 m. Of seven rotors only this one passes the
   hover, the stall and the runway check.
5. **Engine bay drawn with the certificate envelope**: cowling 2.60 m wide, top at 4.00 m, engines at y ±0.80 m.

| | Rev. 3.9 | A: engine only | B: engine and rotor | 3 × CTS800-4N | 3 × CT7-8A6 |
|---|---|---|---|---|---|
| MGW, kg | 9,614 | 9,457 | 9,439 | 9,438 | 10,779 |
| Hover margin, Brief / certificate, kW | +17 / -211 | -93 / -96 | +16 / +13 | +272 / +94 | +1,802 / +1,347 |
| Mission 2 passengers | 10 | 10 | 10 | 10 | 9 |
| Stall ratio in cruise | 0.90 | 0.88 | 0.97 | 0.86 | 1.12 |

## Findings for Rev. 3.9
The engine is drawn as a cylinder of 0.40 m. The certificate envelope of the CT7-8A6 is 0.66 × 0.64 m, so the real engine does
not fit the drawn bay. The CAD model of Rev. 3.9 needs a wider cowling as well. Not changed here, because Rev. 3.9 is frozen.

## Consequences
- No Rev. 3.9 value changes: a fresh `review.json` is identical to the old one.
- Open for Design B: 3 % to the stall limit in cruise, margins smaller than the model error, 0.03 m to the deck length limit,
  ten aircraft at exactly V_LRC, C3098 and availability of the engine, no published fuel consumption.
- The three-engine rows leave out the third gearbox input, the wider cowling and the third fire zone, so they are optimistic.
