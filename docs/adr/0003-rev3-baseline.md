# ADR 0003: Rev3 baseline — referred fuel law, new blade, 3.38 m tail, cruise at V_LRC

Date: 2026-12-01 · Status: accepted (supersedes the golden values of ADR 0001)

## Context
The instructor asked us to re-check the fuel calculation, and the team note of
30 Nov proposed a −18° / 0.68 blade and the 3.38 m tail rotor. The audit found:

* The fuel law m_dot = 95 + 0.29 P ignored altitude, although the lecture
  (Propulsion slide 37) and NDARC §18 write fuel flow in referred quantities,
  W_f / (delta sqrt(theta)). Its slope is 7-12 % above the lecture RTM322 chart,
  the NDARC RPTEM typical engine and the S-92A+ published average.
* With the 3.30 m tail, the worst-heading yaw margin is negative in light wind
  at MGW (−0.56 kN at 0.5 kt); only the 3.38 m tail at 248 rpm is positive.
* The −18° / 0.68 planform lowers the 145 KTAS stall ratio from 0.97 to 0.86
  and, with it, V_LRC (152.7 kt) no longer exceeds the static stall limit.
* The old flapping formula held the fuselage level and added the hub moment
  on top, which double counted and had the wrong sign.

## Decision
* Fuel law in referred form: m_dot = 95 delta sqrt(theta) + 0.29 P_inst; keep
  the team slope as the conservative calibration until an OEM map exists.
* Blade −18° twist, taper 0.68 (same c_e = 0.49 m); empty mass carries the
  AFDD blade + hub difference (+14.1 kg).
* Tail rotor Ø3.38 m (+35 kg, linear extrapolation of the team's +25 kg at 3.30 m).
* Cruise at the RFP V_LRC (no 135 KTAS cap); the cap stays as a sensitivity.
* Attitude and flapping from the linearised hub-moment / pendulum equilibrium
  (dynamics.flapping_trim); the minimum-weight case uses its own CG.
* Deck on the ITU course template (`templates/itu_template.pptx`); the team progress deck
  (Last.pptx) supplied only content: layout views, CG table, gear and systems.

## Consequences
MGW 10,371.3 kg (Rev2 10,374.6 kg), M2 keeps 10 passengers with +20.0 kg,
10 aircraft also in 35 kt crosswind. Golden tests move to Rev3; Rev2 hover,
OEI and yaw goldens remain with an explicit Rev2 geometry so the port is still
checked. Advancing-tip Mach at V_LRC is 0.852, at the 0.85 team screen.
