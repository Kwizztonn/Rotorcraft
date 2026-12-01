# Changelog

## 0.4.1 — 2026-12-01

### Changed (breaking)
- Deck back on `templates/itu_template.pptx` (ITU banner layout, Calibri, ITU palette); the
  team progress-deck template `team3_template.pptx` and the AW189 cover photo are removed.
  `DeckKit` drops the 0.75 canvas scaling; builders keep their 13.333 in coordinates.

### Fixed
- Flapping slide title quoted "below 5.0°" for a 4.99° peak shown as 5.0°; it now states the peak.
- Droop slide states the blade-mass assumption behind the inertia: uniform from the hinge
  (as in the hub stiffness) gives 10,411 kg m² instead of 12,310 and needs 2.6 kg tip mass per blade.

## 0.4.0 — 2026-12-01

### Changed (breaking)
- Baseline is Rev3 (ADR 0003): referred fuel law `95 δ√θ + 0.29 P`, blade −18° / taper 0.68,
  tail rotor Ø3.38 m (+35 kg), cruise at the RFP V_LRC. MGW 10,371.30 kg (was 10,374.58 kg).
- `Powerplant.fuel_flow_kg_h`, `fuel_flow_one_engine_kg_h` and `psfc_kg_kwh` take `altitude_m`.
- `Conditions.cruise_cap_m_s` defaults to `None` (fly V_LRC); new `descent_relief_factor`.
- `Atmosphere` gains `pressure_pa` and `temperature_k`.
- `static_oei_mass_limit` searches from 4 t and raises `SizingError` below that; `None` only
  means "above 12 t".
- Flapping: `dynamics.flapping_trim` (hub-moment and pendulum equilibrium) replaces the
  level-fuselage formula, which double counted the hub moment.
- Deck rebuilt on `templates/team3_template.pptx` (team progress deck); `itu_template.pptx` removed
  (reverted in 0.4.1); slide order in `app.deck.ORDER`.

### Added
- `core.fuel_audit` (team law vs lecture RTM322 chart, NDARC RPTEM and S-92A+), `core.rotor_sweep`
  (332 rotors), `core.selection` (11 engines, 9 reference helicopters), `core.trade_studies`
  (closure waterfall, yaw candidates, airfoil sensitivity); empty mass carries the AFDD blade and hub
  delta of the planform.
- 13 slides: helicopter and engine selection, fuel audit (2), waterfall, rotor sweep, mast tilt,
  literature figures (2), layout, group weights, CG table, gear and systems; 8 figures.
- Tests: referred factor, Willans law through the lecture points, flapping limits and analytic
  value, OEI bounds, RFP sink limit, D-value, ledger vs fine integration.

### Removed
- Dead helpers `mission.with_flow_scale`, `yaw.knots`, `weights.hinge_offset_ratio`,
  `dynamics.fan_plot/per_rev_lines`, `DeckKit.emu`, unused constants and figures.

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
