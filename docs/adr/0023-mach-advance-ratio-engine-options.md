# ADR 0023: Mach and advance-ratio limits; engine alternatives as a screening study

Date: 2026-12-27 · Status: accepted

## Context

The user asked whether any value exceeds the speed of sound or M_dd, asked for the missing
advance-ratio analysis, and asked what other engines would change. Rev3.8 stays frozen (ADR 0021).

## Decision

1. **Whole-disc check.** `core/advance_ratio.py` compares the normal Mach number with the measured
   section M_dd [Bousman2003] over the trimmed disc, not only at the tip. The critical station is
   r/R 0.93, just inboard of the swept tip, at azimuth 88° (92° before the inflow sign fix, ADR 0029).
2. **Results at MGW, 1,830 m, ISA+15.**

   | Speed | mu | tip Mach | M_n - M_dd | disc area over M_dd | stall ratio |
   |---|---|---|---|---|---|
   | 130 kt | 0.314 | 0.818 | -0.040 | 0 % | 0.76 |
   | 165.4 kt (V_LRC) | 0.400 | 0.871 | +0.013 | 0.4 % | 0.90 |
   | 189.7 kt (V_max by power) | 0.458 | 0.908 | +0.050 | 3.6 % | 1.04 |

   At sea level, ISA+15, V_max by power is 195 kt: mu 0.47, tip Mach 0.898, stall ratio 0.90. No
   ISA+15 condition reaches the speed of sound. Wave drag above M_dd is already in the power.
3. **Cold-day speed limit.** V <= 0.92 a - Omega R keeps the tip-Mach limit of 0.92, the upper book
   value [Prouty1990, Ch. 10]: 210 kt at sea level ISA+15, 195 kt at ISA, 133 kt at -40 °C. At
   -40 °C the tip would reach the speed of sound at 181 kt. That needs about 3,610 kW, more than the
   installed continuous power of about 3,320 kW there, so level flight does not reach it.
4. **Rotor speed stays 248 rpm.** At V_LRC, 240 rpm saves 20 kW but the stall ratio rises to 0.99;
   260 rpm costs 46 kW and exceeds M_dd by 0.041.
5. **Engine alternatives are a screening study**, `core/engine_options.py`: same rotor, drag and
   cabin, engine mass, power and fuel law changed, MGW closed again on Mission 1. CT7-8A6 stays.

## Consequences

- mu 0.40 is a guide for the maximum speed, because vibratory loads rise with mu [Seddon2011,
  Sec. 6.8]. V_LRC is already at 0.40 and V_max is above it, but below 0.5 [Johnson2013, Sec. 8.4].
  Vibratory loads above mu 0.40 are an open item.
- V_max is a power limit, not a recommended speed. At 1,830 m the rotor reaches its stall limit
  first, at 184 kt.
- One-engine hover margin with the Brief rating rule, at the Mission 1 approach mass: CT7-8A6 +67 kW
  (Mission 2: +159 kW), three CTS800-4N +321 kW, three PT6C-67E +168 kW, T901 class +328 kW.
- With type-certificate 30 s ratings the CT7-8A6 is short: -160 kW on Mission 1 and -69 kW on
  Mission 2. Both three-engine layouts stay positive.
- T64 (CH-53) closes 1,236 kg heavier and loses a passenger. T408 (CH-53K) does not close below
  11,800 kg, the upper limit of the sizing search.

## Limits

- Engines without a published MCP fuel flow keep the CT7-family value, so their row shows mass and
  power effects only.
- T901 mass (207 kg, the T700-701D value), its fuel flow and MCP, and the T408 MCP are UNVERIFIED
  class estimates.
- The -40 °C power uses the sea-level rating without a cold-day gain (assumption).
- A third engine also needs a new gearbox input, cowling, firewalls and fuel feed. Their drag,
  mass beyond the drive-train law and cost are not in the numbers.
