# Changelog

## 0.3.0 — 2026-11-30

### Added
- `rotorcraft` package (`common`, `core`, `io`, `app`) ported from the Team 3 Rev2
  calculation package; Rev2 baseline reproduced to 1e-6 kg (MGW 10,374.579 kg).
- Corrected NDARC AFDD82/83 drive weight (1,020.12 kg), lecture transmission
  regression and propulsion fractions (instructor comment "%25").
- Drive-train speeds and torques with three gearboxes (instructor comment "gearbox number").
- Fuel study: SFC check, V_BE/V_BR/V_LRC per RFP, fuel-flow and wind sensitivities,
  flight at uncapped V_LRC.
- Yaw at minimum and maximum weight, flapping demand over the CG range, CAT A
  rejected-landing energy screen, 1-s rotor droop, rigid-mode fan plot, fleet and
  mission cost factors, Table XX in SI and US units.
- Design-review deck builder on the ITU template with native OMML equations.
- Physics tests (analytic limits, invariants, golden values).
