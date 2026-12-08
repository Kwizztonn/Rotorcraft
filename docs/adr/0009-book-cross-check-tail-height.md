# ADR 0009: Book cross-check of the frozen sizing; raise the tail-rotor hub

Date: 2026-12-07 · Status: accepted; tail height superseded by ADR 0010 (hub 3.10 m, bumper)

## Context
The Rev3.3 sizing (ADR 0008) was checked against the design chapters the
course shares: Johnson, *Rotorcraft Aeromechanics*, Ch. 8 [Johnson2013];
Leishman, *Principles of Helicopter Aerodynamics*, Ch. 5 [Leishman2006];
Prouty, *Helicopter Performance, Stability, and Control*, Ch. 10
[Prouty1990]. Every check passes (`docs/assumptions.md` §9) except one: with
the tail-rotor hub at z = 2.68 m, its lowest tip sits 0.99 m above the
ground, and a nose-up pitch about the main wheels of 6.4° puts it on the
deck. Prouty suggests at least 8° for the autorotation flare.

## Decision
Raise the tail-rotor hub to 3.00 m (`TAIL_HUB_HEIGHT_M`): lowest tip 1.31 m,
tail-down angle 8.4° (`layout.tail_down_angle_deg`, in the review under
`clearance.tail_down_deg`). The fin grows by the same 0.32 m.

## Consequences
- Sizing unchanged: the hub height enters only the reported hub roll moment
  (`aircraft.level_flight`). MGW 9,650.8 kg, goldens unchanged.
- The fin extension mass and drag are inside the AFDD tail group and the
  3.4 m² team drag area; not modelled separately.
- Gear stroke is ignored, so the real angle is about the static deflection
  smaller; a tail bumper remains an option if the detailed gear needs it.
- The tail rotor stays 5 % below Prouty's diameter trend
  D_TR/D_MR = 1/(7.15 − 0.27 DL) (DL in lb/ft²); our 0.206 against 0.217 at
  DL 9.4 lb/ft². The yaw sweep (ADR 0003) sizes it; no change. The trend
  equation is read from an OCR copy of Prouty Fig. 10.8 and is UNVERIFIED.
