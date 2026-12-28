# ADR 0029: Aerodynamic check of the frozen Rev3.8 design

Date: 2026-12-28 · Status: accepted; the corrections were requested by the user, the notes on similar points are the assistant's

## Context

A check of the aerodynamics found four points. Each one was reproduced with the model before any change. Rev3.8 is
frozen, so masses, powers, fuel, speeds and dimensions must stay the same.

1. The linear inflow made the induced velocity larger at the front of the disc.
2. The hover ceilings (3,129 m and 2,525 m) check only the engine power, not the tail rotor.
3. "Power sets the diameter" is true only at a fixed 248 rpm.
4. The lecture power equation was compared at the hover thrust and without the 0.10 m² mast drag.

## Decision

- **Inflow:** lambda_i = lambda_0 (1 + k_x x cos psi), larger over the tail [Leishman2006, Eq. 3.175]. The coefficient
  0.46 stays.
- **Hover:** the two ceilings stay and are called power limits. `tail_hover_margin` gives the altitude where the usable
  tail-rotor thrust (factor 0.75, team assumption) equals the calm-air torque demand; the WAT chart shows it.
- **Diameter:** 16.40 m stays. Reason: the minimum at 248 rpm is near 16.4 m, and a larger rotor gains little
  (ADR 0016: 17.1 m with the same chord and tip speed added 112 kg MGW, saved 27 kW in hover, no more passengers).
- **Lecture equation:** each row of the power curve carries the closed-form terms for its own trim thrust and the model
  drag area (2.82 + 0.10 m²).

## Consequences

| Value | Before | After |
|---|---|---|
| Azimuth of the peak stall ratio at V_LRC | 294° | 246° |
| Azimuth of the largest M_n - M_dd (ADR 0023) | 92° | 88° |
| Lateral cyclic A1 at V_LRC | −0.31° | +0.31° |
| Hover limit of the tail rotor at MGW, calm air | not given | about 1,300 m (0.85: 2,240 m; 1.0: 3,380 m) |
| Largest hover mass for the tail rotor at sea level | not given | about 10,900 kg |
| Lecture equation against the rotor model from 40 kt, sea level | 2.0 % | 4.2 % |
| The same at 1,830 m | 2.8 % | 5.5 % |

Peak stall ratio (0.90), total cyclic, all powers and all sizing results are unchanged.

Similar points, reported but not changed:

- In the best climb at continuous power the tail rotor needs 9.9 kN at sea level and 8.3 kN at 1,830 m, about 120 % of
  its usable thrust. The full thrust without the factor 0.75 covers it; otherwise the 3.2 m² fin needs C_L 0.4-0.5.
- The mass limits in hover above about 10,900 kg are power limits only.
- k_x = 0.46 is about half of the published models at this advance ratio (Drees: 0.88). With 0.9 the peak stall ratio
  rises from 0.902 to 0.910 and the power does not change.
- The tail-rotor power (191 kW) has no fin interference loss. A 15 % thrust loss would add about 50 kW; the one-engine
  hover margin is 67 kW.

## Alternatives rejected

- **Replace the ceilings by 1,300 m**: the number follows from an assumed factor, and no mission hovers at altitude.
- **Fit k_x to a published model**: small effect, and it would change frozen results.
- **Enlarge the tail rotor**: changes the frozen dimensions and the 0.31 m gap to the main rotor.
