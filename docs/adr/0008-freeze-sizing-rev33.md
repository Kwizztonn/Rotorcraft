# ADR 0008: Freeze the sizing (Rev3.3): lecture power lapse, no tip masses, §2.5 out of scope

Date: 2026-12-07 · Status: accepted

## Context
The team asked to finish the sizing and to re-check every value and
assumption. Two inputs changed what the model should assume:

1. The course version of the Design Brief strikes §2.5 (graduate rotor task:
   hub sections, elastic modes and fan plot, 1-s rotor droop) and §2.6. The
   7 kg tip masses per blade (ADR 0004) existed only for the 1-s droop.
2. The Airframe Systems lecture gives a power-lapse law for engines without
   manufacturer data [UUM527E-Systems, p. 9]:
   P = P0 (1 − 1.07 Δθ − 5.4 Δθ²)(1 + 1.14 Δδ + 0.2 Δδ²), with Δθ = θ − 1 and Δδ = δ − 1.
   We have no OEM hot-day or altitude data for the CT7-8A6, so this law replaces
   our two unsourced team factors (0.96 hot day, linear lapse to 0.92 at 1830 m).

| Hot-day lapse | SL ISA+15 | 915 m | 1830 m |
|---|---|---|---|
| Rev3.2 team factors | 0.960 | 0.922 | 0.883 |
| Lecture law | 0.930 | 0.849 | 0.772 |

## Decision
- `engine.power_lapse` applies the lecture law to every rating at every
  altitude; `HOT_DAY_FACTOR`, `CRUISE_LAPSE_FACTOR` and
  `LAPSE_REFERENCE_ALTITUDE_M` are removed.
- Remove the tip masses (`MR_TIP_MASS_KG`, `RotorDesign.tip_mass_kg`, the
  AFDD item and the blade-model tip terms).
- Remove the 1-s droop analysis (`oei.droop_history`,
  `oei.required_inertia_kg_m2`) and the §2.5 slides (rotor inertia/droop, fan
  plot). Keep the rigid blade model: hub stiffness, Lock number, Table XX
  blade inertia and the CAT A rotor energy still use it.
- Keep the 1-s recognition time and the 90 % NR floor in the CAT A landing
  screen as team values (`OEI_RECOGNITION_S`, `CAT_A_NR_FLOOR`).

## Consequences
Rev3.2 → Rev3.3 on the Mission 1 closure (each change alone, then both):

| Case | MGW kg | M2 10-pax reserve kg | OEI hover margin, M1 approach, kW |
|---|---|---|---|
| Rev3.2 | 9,734.7 | +23.5 | +59.4 |
| lecture lapse only | 9,701.1 | +24.7 | +0.2 |
| no tip masses only | 9,684.7 | +25.0 | +73.7 |
| Rev3.3 (both) | 9,650.8 | +26.0 | +14.5 |

- The lapse cuts the installed ratings by 3.2 % at sea level (OEI 30 s
  2,180 → 2,112 kW). The drive rating and the take-off segment follow the
  installed MCP, so MGW drops even though the engine is weaker.
- Cruise at V_LRC needs 77 % of the AEO MCP at 1830 m (68 % with the old
  factors), so the cruise speed is not power-limited.
- The one-engine OGE hover at the M1 approach mass keeps only +14.5 kW (0.7 %).
  It turns negative with 5 % download, CD0 +10 %, drive efficiency 0.95 or
  κ_hover +5 %. The CAT A landing itself does not need a sustained OEI hover:
  the energy screen keeps NR at 100 % at both FPSO masses, so the RFP's
  "gross weight limitation" route covers it.
- Rotor inertia falls from 13,704 to 11,101 kg m² (blades alone, J/(m R²)
  still inside the production range of Prouty's data cards).
- The waterfall evaluates every step with the Rev3.3 assumptions, so its
  Rev3.1 and Rev3.2 bars no longer equal the published closures.
- Not analysed: elastic modes, ground resonance of the soft in-plane lag
  (0.26/rev; lag dampers assumed), mast bending.
