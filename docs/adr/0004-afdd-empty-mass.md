# ADR 0004: Empty mass from the AFDD build-up; one blade model with tip masses

Date: 2026-12-01 · Status: accepted (Rev3.1; supersedes the empty-mass part of ADR 0003)

## Context
The twelve Rev3 empty-mass groups were team estimates without a source. At
the same MGW the AFDD equations of NASA NDARC (§19) give a body and empennage
of ~1.2 t against the team's 2,240 kg, a drive of ~1.0 t against 625 kg and a
tail rotor of 70 kg against 170 kg. The gap (≈ 890 kg) is about seven times
the root-sum-square of the AFDD average errors (≈ 115 kg). The review's AFDD
cross-check used the thrust-weighted instead of the mean geometric chord
(NDARC Table 19-3). The blade mass also entered three submodels with two
different distributions (hub stiffness: uniform from the hinge; inertia and
Lock number: uniform from 0.2R).

## Decision
* `sizing.Design.mass_budget = "afdd"` (default): every group with an AFDD
  equation is computed from the design (`core.airframe_weights`): AFDD84 body
  with the wetted area and length of the drawn sections (`core.layout`,
  rounded-rectangle sections), CS-29 n_z = 5.25, tails, tail rotor, parametric
  gear with retraction and crashworthiness, nacelle and accessories, fuel
  tanks and plumbing, rotary-wing controls and hydraulics, blades and hub
  (mean geometric chord), AFDD83/82 drive. Fixed groups keep the team values
  clipped to the NDARC Table 19-20 ranges (avionics/APU raised to 490 kg).
* `"team"` keeps the Rev3 budget as the conservative scenario.
* One blade model (`dynamics.blade_mass_moments`): AFDD blade mass uniform from
  the hinge plus a tip mass at 0.96R, for hub stiffness, polar inertia and Lock
  number. Its inertia ratio J/(m R²) = 0.014 matches the UH-60A card in
  Prouty App. A; the RFP 1-s droop with P ∝ Ω³ needs 11,363 kg m², so each
  blade carries a 7 kg tip mass (MR_TIP_MASS_KG), counted in the rotor group.

## Consequences
MGW falls by ~1 t (Rev3.1 9.39 t); M2 keeps 10 passengers with more reserve;
yaw margins grow, so the 3.38 m tail is kept for margin (AFDD tail-rotor mass
scales with R_TR^0.09). The weight now carries the AFDD regression
uncertainty (±115 kg RSS); a component weight statement should replace the
regressions in Rev4. Golden tests move to Rev3.1; the team budget is tested
through the waterfall (Rev3 = 10,371.3 kg).
