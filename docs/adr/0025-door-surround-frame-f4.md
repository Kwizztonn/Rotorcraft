# ADR 0025: Surround for the aft door where it cuts main frame F4

Date: 2026-12-27 · Status: accepted (preliminary sizing)

## Context

The aft cabin door (x 6.80-7.55 m, round 23) removes both side legs of F4 (x 7.30 m), the frame
under the aft gearbox mount. The instructor does not ask for structural design, but the CAD model
needs a load path. The HH-60G needed a repair design for cracks in its transmission frame at fuselage
station 308 [WoodHarper2011] (abstract only), so this frame is a known weak point of the class.

## Decision

A header beam above each door carries the F4 load to a new frame F4A at x 6.75 m and to F5 at
x 7.70 m; a sill beam closes the opening below.

Loads: 3.5 g limit [EASACS29, 29.337(a)] x 1.5, plus the hub moment at the 10° flapping stop
(41.5 kN m) and the forward hub force from the 4.5° mast tilt and the 10° stop, acting at the hub
height above the mounts. F4 carries 502 kN ultimate, 251 kN per side. Of each side load, 106 kN goes to
F4A and 145 kN to F5.

| Member | Depth x cap x cap t x web t (mm) | Number | Mass (kg) | Lowest margin |
|---|---|---|---|---|
| Header | 180 x 60 x 18 x 5 | 2 | 15.5 | 0.09 |
| Sill | 150 x 40 x 6 x 3 | 2 | 4.8 | 0.37 |
| F4 roof beam | 200 x 90 x 26 x 7 | 1 | 35.6 | 0.08 |
| Edge-frame roof beam | 120 x 60 x 14 x 6 | 2 | 33.6 | 0.10 |
| Edge-frame leg | 80 x 60 x 7 x 3 | 4 | 22.0 | 0.09 |

Material 7050-T7451 plate, yield 63 ksi [Alro7050] (typical data, not MMPDS allowables).

## Consequences

- 111.5 kg gross. It uses most of the 125 kg left in the 165 kg maturity allowance, so MGW stays, but
  only about 13 kg of allowance remains.
- The F4 roof beam hangs 0.14 m below the ceiling and leaves 1.64 m of height under it. The header
  leaves 1.63 m.
- Not covered: lateral-torsional buckling, joints, fatigue, crash loads, skin doublers, and the
  fore-aft mount load in the roof deck. There is no finite-element model. These checks are needed
  before the sizes are used in detail design.
- **Open item:** the door sill is at z 1.33 m and the sponson top at z 1.52 m. The sponson is 190 mm
  higher than the sill, so an outside sliding door cannot run aft. The door type is not chosen yet.

## Alternatives rejected

- **Move the door between F3 and F4**: seat row 4 is there (round 23 decision).
- **Move F4**: it follows the gearbox mount and the hub position.
