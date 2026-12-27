# ADR 0007: Raise the main-rotor hub 0.50 m for blade clearance

Date: 2026-12-07 · Status: accepted

## Context
The Rev3.1 review drew the comment that the rotor sits too close to the
fuselage. `core.layout.blade_clearance` checks it: a rigid blade flapped down
by β about the 0.382 m hinge, at every azimuth, on the disc tilted 4.5°
forward, against the rounded airframe top surface (0.5° × 200 stations).
CS 29.661 asks for clearance between the rotor and every part of the
rotorcraft under all operating conditions [EASACS29].

| Hub z | β = 0 | trim flapping 5.6° | 10° stop |
|---|---|---|---|
| 4.05 m (Rev3.1) | 0.111 m | 0.039 m | −0.259 m: strikes the cockpit roof |
| 4.55 m (Rev3.2) | 0.611 m | 0.539 m | 0.241 m |

The trim flapping demand covers calm hover, 35 kt from every bearing and
cruise at both CG limits (`rotor_review.flapping_review`). Ground handling
and start-up in wind push the blade to the droop and flapping stops, so the
stop sets the requirement, not the trim value.

## Decision
Raise the hub to 4.55 m (`MR_HUB_HEIGHT_M`) with a 0.50 m mast extension: a
steel tube Ø0.20 m × 12 mm (27.8 kg, drive group) and an exposed-cylinder
drag area C_d D L = 1.0 × 0.20 × 0.50 = 0.10 m² [Hoerner1965], added to the
drag and side areas. The hub scan in `rotor_review.clearance_review` shows
the gap at the stop crossing zero near 4.31 m; 4.55 m keeps about 0.24 m.

## Consequences
- MGW +43.9 kg on Mission 1 closure (mast mass plus fuel for the drag);
  M2 10-pax reserve margin −7.2 kg.
- Higher hub: more pendulum stiffness in the trim attitude, a longer mast
  moment arm for the hub moment and a higher rotor CG.
- Not checked: mast bending under hub moment, ground resonance with the
  longer mast, and the team CAD and 3D render, which still show the 4.05 m hub.

**Note 2026-12-27 (ADR 0027):** with the smooth skin the gaps are larger. At 4.55 m: 0.66 m, 0.58 m at trim
flapping (6.13°) and 0.27 m at the 10° stop. At 4.05 m: 0.16 m, 0.08 m and −0.23 m. The gap at the stop is
zero at a hub height of 4.28 m. The decision does not change.
