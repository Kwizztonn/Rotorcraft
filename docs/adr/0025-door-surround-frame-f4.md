# ADR 0025: Surround for the aft door where it cuts main frame F4

Date: 2026-12-27 · Status: accepted (preliminary sizing)

## Context

The aft cabin door (x 6.80-7.55 m, round 23) removes both side legs of F4 (x 7.30 m), the frame
under the aft gearbox mount. The instructor does not ask for structural design, but the CAD model
needs a load path. UH-60 and HH-60G transmission frames (station 308) cracked in service, so this
frame is a known weak point of the class.

## Decision

A header beam above each door carries the F4 load to a new frame F4A at x 6.75 m and to F5 at
x 7.70 m; a sill beam closes the opening below. Loads: 3.5 g limit [EASACS29, 29.337(a)] x 1.5, plus
the hub moment at the flapping stop. F4 carries 326 kN ultimate.

| Member | Depth x cap x cap t x web t (mm) | Number | Mass (kg) | Lowest margin |
|---|---|---|---|---|
| Header | 180 x 60 x 14 x 5 | 2 | 13.1 | 0.23 |
| Sill | 150 x 40 x 6 x 3 | 2 | 4.8 | 0.37 |
| F4 roof beam | 200 x 80 x 20 x 6 | 1 | 25.9 | 0.18 |
| Edge-frame roof beam | 90 x 60 x 12 x 6 | 2 | 27.6 | 0.12 |
| Edge-frame leg | 100 x 50 x 8 x 3 | 4 | 22.3 | 0.42 |

Material 7050-T7451 plate, yield 63 ksi [Alro7050] (typical data, not MMPDS allowables).

## Consequences

- 93.7 kg gross. It uses most of the 125 kg left in the 165 kg maturity allowance, so MGW stays, but
  about 31 kg of allowance remains.
- The roof beam hangs 0.11 m below the ceiling and leaves 1.67 m of height under it.
- Not covered: joints, fatigue, crash loads, skin doublers and main-rotor torque in the roof deck. A
  finite-element model must check these before the sizes are used in detail design.

## Alternatives rejected

- **Move the door between F3 and F4**: seat row 4 is there (round 23 decision).
- **Move F4**: it follows the gearbox mount and the hub position.
