# ADR 0034 — Rev. 3.9: 5 % hover download and mass heights from the drawing

Date: 2026-12-29 · Status: accepted (user: "Rev 3.9 hazırla")

## Context
Rev. 3.8 was frozen. The input audit (ADR 0033) found two inputs that were wrong and not on the safe side:

1. **Hover download 3 %.** Strips of the drawn plan area under the rotor wake give 4.7 to 5.0 %, and up to 7.1 % with a
   pessimistic drag coefficient [Prouty1990, Ch. 4; Leishman2006, §6.6.2].
2. **Heights of the mass groups.** The rotor group stood at 3.72 m, but the hub is drawn at 4.55 m. The drive system, the
   engines, the tail rotor and the fuselage were too low as well.

## Decision
1. `DOWNLOAD_FRACTION` 0.03 → **0.05**.
2. Heights in `core/mass.py` from the drawn parts: fuselage 1.60 → **1.87 m**, main rotor 3.72 → **4.55 m** (hub), tail
   rotor 2.68 → **3.10 m** (hub), drive system 3.08 → **3.50 m** (middle of the gearbox), engines 3.05 → **3.47 m**. Groups
   without a drawn place keep their height. `DEFAULT_CG_Z_M` 1.9 → 2.2 m.
3. **Runway decision point (TDP).** With the higher hover power the old rule gave 10.5 m/s at 10 m. After an engine failure
   *before* that point the rotor then fell to 89.1 %, below the 90 % floor of the team. A faster decision speed makes the
   climb before it less steep. `runway_decision_speed_m_s` therefore looks for the lowest speed that allows the continued
   take-off **and** every earlier rejection. The floor carries the time-step error of 0.3 %. The floor itself did not change.

Nothing else changed: the other findings of ADR 0033 stay open and the stabiliser stays at 3.0 m² (ADR 0032).

## Results

| | Rev. 3.8 | Rev. 3.9 |
|---|---|---|
| Take-off mass (MGW), kg | 9,613.7 | 9,613.9 |
| Empty mass, kg | 6,354.1 | 6,354.1 |
| Usable fuel, kg | 1,922.2 | 1,922.3 |
| Mission 2 margin, kg | 64.1 | 64.1 |
| Installed hover power at MGW, kW | 2,162 | 2,216 |
| OEI hover margin, Brief 30 s rating, M1 / M2, kW | +67.5 / +158.7 | **+16.8 / +111.1** |
| OEI hover margin, certificate rating, M1, kW | −160 | −211 |
| Lowest rotor speed in the OEI landing, Brief rating, M1 / M2 | 96.6 / 99.0 % | 94.6 / 97.8 % |
| The same with the certificate rating | 87.5 / 92.1 % | 84.4 / 89.7 % |
| Yaw margin in 35 kt wind | 18 % | 15 % |
| CG height at take-off, m | 2.01 | 2.20 |
| Overturn angle at take-off (limit 63°) | 57° | 59° |
| Largest flapping (stop 10°) | 6.1° | 6.3° |
| Runway TDP speed at 10 m, m/s | 9.5 | 14.0 |
| Runway take-off / rejected distance, m | 221 / 119 | 226 / 176 |
| Helideck TDP height, M1, m | 9.5 | 13.5 |

Mass, fuel and passengers hardly change, because the hover time is short and MGW is set by the cruise.

## Limits
- **The OEI hover margin is only 0.8 %.** 8 of the 20 changed inputs of the audit now break it on their own; in Rev. 3.8
  there were 3 of 21 (`docs/input-audit.md`). The requirement is met, but it is the weak point of the design.
- With the certificate rating of the CT7-8A6 the one-engine landing is below the 90 % floor in both missions. In Rev. 3.8
  this was so in Mission 1 only.
- The 5 % comes from a strip method on the drawing; no wind-tunnel test or CFD confirms it.
- The flight controls have no drawn place. Servos near the roof would add at most 0.03 m to the CG height.

## Alternatives rejected
- **Lower the 90 % floor or keep 9.5 m/s:** this would hide the effect of the higher hover power.
- **Lower the runway TDP to 7 or 8 m:** this works with the Brief rating (90.2 to 90.8 %). With the certificate rating the
  aircraft then needs 17.5 m/s or more and has no time left to slow down.
- **Buy back the margin with a larger rotor or a higher rating:** this is a new design point, not an input correction.
