# ADR 0023: Mach and advance-ratio limits; engine alternatives as a screening study

Date: 2026-12-27 · Status: accepted

## Context

The user asked whether any value exceeds the speed of sound or M_dd, asked for the missing
advance-ratio analysis, and asked what other engines would change. Rev3.8 stays frozen (ADR 0021).

## Decision

1. **Whole-disc check.** `core/advance_ratio.py` compares the normal Mach number with the measured
   section M_dd [Bousman2003] over the trimmed disc, not only at the tip. The critical station is
   r/R 0.92, just inboard of the swept tip.
2. **Results at MGW, 1,830 m, ISA+15.**

   | Speed | mu | tip Mach | M_n - M_dd | disc area over M_dd | stall ratio |
   |---|---|---|---|---|---|
   | 130 kt | 0.314 | 0.818 | -0.046 | 0 % | 0.76 |
   | 165.4 kt (V_LRC) | 0.399 | 0.871 | +0.007 | 0.4 % | 0.90 |
   | 195 kt | 0.471 | 0.916 | +0.053 | 4.5 % | 1.09 |

   The speed of sound is not reached in any ISA+15 condition. It is reached only at -40 °C and
   195 kt (tip Mach 1.02). Wave drag above M_dd is already in the power.
3. **Cold-day speed limit.** V <= 0.92 a - Omega R keeps the 0.92 tip-Mach limit [Prouty1990,
   Ch. 10]: 210 kt at sea level ISA+15, 195 kt at ISA, 133 kt at -40 °C.
4. **Rotor speed stays 248 rpm.** At V_LRC, 240 rpm saves 21 kW but the stall ratio rises to 0.99;
   260 rpm costs 46 kW and exceeds M_dd by 0.035.
5. **Engine alternatives are a screening study**, `core/engine_options.py`: same rotor, drag and
   cabin, engine mass, power and fuel law changed, MGW closed again on Mission 1. CT7-8A6 stays.

## Consequences

- V_LRC is at the usual guideline mu = 0.40 [Seddon2011, Ch. 6]. V_max 195 kt is a power limit, not
  a recommended operating speed: mu 0.47 and stall ratio above 1.
- One-engine hover margin on the Brief ratings at the approach mass: CT7-8A6 +67 kW, three
  CTS800-4N +321 kW, three PT6C-67E +168 kW, T901 class +328 kW.
- With type-certificate 30 s ratings the CT7-8A6 is 160 kW short; both three-engine layouts are not.
- T64 (CH-53) closes 1,236 kg heavier and loses a passenger. T408 (CH-53K) does not close.

## Limits

- Engines without a published MCP fuel flow keep the CT7-family value, so their row shows mass and
  power effects only.
- T901 mass (207 kg, the T700-701D value), its fuel flow and MCP, and the T408 MCP are UNVERIFIED
  class estimates.
- A third engine also needs a new gearbox input, cowling, firewalls and fuel feed. Their drag,
  mass beyond the drive-train law and cost are not in the numbers.
