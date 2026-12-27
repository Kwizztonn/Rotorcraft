# ADR 0027: Streamlined outer skin for the drawings, the 3-D model and the CAD tables

Date: 2026-12-27 · Status: accepted by the assistant on the user's request ("pay attention to the
streamlines"); the team confirms it in CAD

## Context

The body was a chain of straight lines between nine stations, the sponsons and the cowling were boxes with
short ends. The drawings and the 3-D model showed corners that a real skin does not have. The user asked for
streamlined body lines, and the instructor said that the sponson looks like an upside-down aerofoil. Masses, powers and drag of Rev3.8 are frozen.

## Decision

`core/skin.py` holds one outer skin; every drawing, the 3-D model, the CAD tables and the blade-clearance
check read it.

- **Body.** The station table stays. Ahead of x = 0.90 m the nose is a blunt power-law curve. Each corner is
  blended with a running mean over ±0.40 m (`BODY_BLEND_M`); the length shrinks to zero at both ends. The
  belly slope stays 12.2°.
- **Sponsons.** Elliptic nose from x = 4.70 to 5.60 m, tail taper from 8.10 to 10.00 m (box before: 5.40 to
  9.30 m). The section stays symmetric, so there is no lift at zero incidence. The equipment does not move.
- **Cowling.** Skin from x = 5.30 to 10.30 m (box before: 5.70 to 9.40 m). The section is
  |y/a|³ + |z/b|³ = 1 above the roof. A half ellipse (power 2) cuts the outer edges of the engines and the
  gearbox.

## Consequences

- The blade gap grows, because the roof corner behind the windscreen is lower: 0.66 m without flapping
  (to the cowling), 0.58 m at 6.1° and 0.27 m at the 10° stop (to the cockpit roof; before: 0.61, 0.53
  and 0.24 m).
- The blended boom top is 9 mm lower at the fin root (x = 15.90 m), so the smallest gap between the tail
  drive shaft and the skin is 0.09 m (ADR 0022: 0.10 m; needed 0.08 m). The shaft path does not change.
- The skins add 10.3 kg (7.1 kg body and sponsons, 3.2 kg cowling). This mass comes from the 165 kg growth
  allowance. With 40 kg for roof floats and 111.5 kg for the door frame, 3 kg remain.
- **Not booked in the frozen drag:** the fuller cowling has 0.12 m² more frontal area (+1.5 % of 8.02 m²).
  Scaled with frontal area this is about 0.013 m² of the 2.82 m² drag area, 4 kW at V_LRC and 3 kg of M2
  fuel (margin 64 kg). The longer tails act the other way. A drag build-up with the new shape is work for
  the next sizing run.

## Alternatives rejected

- **PCHIP spline through the stations**: the belly slope grows to 13.7°, above the 13.0° limit at V_LRC.
- **Moving the stations**: changes the frozen wetted area, mass and drag.
