# ADR 0037 — Rev. 4.0: cowling for the real engine, 244 rpm, stabiliser 4.0 m²

Date: 2026-12-30 · Status: accepted (user) · Design: Rev. 4.0 replaces Rev. 3.9

## Context
Rev. 3.9 drew each engine as a cylinder of 0.40 m in a cowling 1.90 m wide. The type certificate gives an envelope of
1,181 × 660 × 635 mm for the CT7-8A6, so two engines do not fit beside the gearbox (found in ADR 0036). The input audit
also found that the stabiliser of 3.0 m² leaves an unstable pitch moment of up to 80 kN m/rad with the CG at the rear
(ADR 0032). The user asked for the correction with all its effects. Spec: `docs/specs/round31-cowling-and-design-b.md`.

## Decision
1. **Cowling** 2.60 m wide, x = 5.70 to 9.40 m, top at z = 4.00 m; engines at y = ±0.80 m, z = 3.55 m. It adds drag, 37 kg of
   cowling and a fuselage group station 77 mm further aft (with the stabiliser).
2. **Rotor speed 244 rpm** instead of 248 rpm. With the cowling alone the one-engine margin falls to +2 kW. A slower rotor has
   less profile power and gives it back. 242 rpm would give +26 kW but leaves only 3 % to the stall limit in cruise.
3. **Stabiliser 4.0 m²** (chord 1.0 m, span 4.0 m) instead of 3.0 m². 5.0 m² would lower the unstable moment further, but costs
   18 kg and 5 kW of the hover margin.
4. **Fuel stays in the sponson cells** (2,367 L of 2,404 L). A floor tank with a shorter sponson saves about 19 kg, but the floor is
   the crash zone, the floats would grow from 1.30 to 1.80 m diameter, and the mass of the tank protection is not in that number.

| | Rev. 3.9 | Cowling only | Rev. 4.0 |
|---|---|---|---|
| MGW, kg | 9,614 | 9,668 | 9,670 |
| Drag area without the 0.10 m² of the mast, m² | 2.820 | 2.908 | 2.925 |
| One-engine hover margin, Brief, Mission 1, kW | +17 | +2 | +14 |
| Long-range cruise speed, kt | 165.4 | 164.2 | 163.5 |
| Stall ratio in cruise (limit 1) | 0.90 | – | 0.95 |
| Largest unstable pitch moment, kN m/rad | +80 | +80 | +44 |
| Aircraft for 200 passengers in 12 h, calm / 35 kt side wind | 9 / 9 | – | 9 / 10 |

## Findings
- The runway decision speed rises from 14.0 to 17.5 m/s: a slower rotor stores less energy (3,585 kJ against 3,744 kJ).
- Nine instead of eight of the 20 input changes of the audit remove the one-engine margin (new: accessory power 60 kW).

## Consequences
- The margin to blade stall in cruise falls from 10 % to 5 %, and the stall-free turn at cruise speed from 24° to 17° of bank.
- Not calculated: flow of the wider cowling to the tail, cooling of the engine bay, dynamic stability. The hover
  download stays 5 % of the weight: the wider cowling lies inside the plan area of the cabin,
  and the stabiliser starts 0.90 R behind the hub, outside the contracted hover wake (0.71 R in momentum theory [Leishman2006]). An AFCS is still needed.
- The presentations show Rev. 3.9 and are not changed.
