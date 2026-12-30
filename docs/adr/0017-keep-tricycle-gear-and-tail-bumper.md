# ADR 0017: Keep the tricycle gear and the tail bumper; move the tail rotor to 0.45 m

Date: 2026-12-08 · Status: accepted

## Context
The team asked what happens if a wheel replaces the tail bumper. Building the three.js model
from the layout constants (round 14) also exposed two clashes in the Rev3.4 drawing: the
tail-rotor plane 0.25 m to port lay inside the boom (half-width 0.35 m where the boom
overlaps the disc), and the 1.2 × 3.2 m stabiliser at x = 15.0-16.2 m crossed the disc. The
drawn fin (1.9 m²) and stabiliser (3.84 m²) did not match the weight-model areas (3.2 and
3.0 m²).

## Options (statics, `core/gear_options.py`; CG band 6.51-6.71 m at MGW, z_cg 2.20 m)
| | Tricycle + bumper | (a) Tail wheel at the bumper | (b) Taildragger |
|---|---|---|---|
| Front gear | nose, x 1.95 m | same | mains, x 5.94 m |
| Rear gear | mains, x 8.15 m | same + tail wheel | tail wheel, x 17.30 m |
| Front share, fwd/aft CG | 26 / 23 % | same | 95 / 93 % |
| Static attitude | level | level | 6.7° nose-up, or a tail strut 0.73 m longer for 3° |
| Tail-down / strike | 8.3° / 8.9° | same | tail wheel always down |
| Main-gear load | baseline | same | +24 % per strut |
| Sponsons | x 6.10-9.30 m | same | x 3.89-7.09 m, under the cabin doors |

For (b) the mains sit 16° ahead of the forward CG. Raymer asks that both the forward and the
aft CG fall 16-25° behind the vertical through the main wheels [Raymer2018, Ch. 11]; the range is
confirmed by [Gudmundsson2014, §13.3.2] (15 or 16° forward, 25° aft; Raymer's book was not
opened), and it is a fixed-wing rule. With z_cg 2.01 m the aft CG sits at 21.0° in the level attitude, inside the
range. In the 6.7° three-point attitude the angles grow to 22.7° / 27.7°, so the aft CG leaves
the range; with the 0.73 m longer tail strut (3°) they are 19.0° / 24.0°. The AFDD gear mass scales with
MGW and gear count, so the weight model does not separate the options.

## Decision
Keep the retractable tricycle gear and the tail bumper. Option (a) only changes the contact
(rolls instead of scraping when the tail touches a moving deck) and can be adopted later if
the team wants it; it is not sized. Option (b) tilts the cabin, moves the mains and the float
sponsons into the door zone and loses nose-wheel towing and steering on the deck; current
offshore types (S-92, AW189, H175) are tricycles.

Fix the clashes: tail-rotor plane 0.45 m to port (0.10 m clear of the boom; D-value
20.09 → 20.10 m, no mass change because the offset enters only the D-value and the
drawings), stabiliser at x 14.40-15.27 m sized from S = 3.0 m², AR 4 (0.16 m outside the
disc), fin outline 3.21 m² with the ventral fin. `tail_rotor_gaps_m` and `fin_area_m2`
guard these in the tests.

## Consequences
The three-view, the inboard profile and the renders share one set of tail constants. The
tail wheel question is answered on slide "Landing Gear · Tail wheel".

## Note 2026-12-23
The cabin door moved from ahead of row 1 to behind row 4 (x 6.80-7.55 m, the team's CAD), so the
"door zone" argument against option (b) no longer holds. The decision stands on the other points:
the 6.7° cabin tilt, the lost nose-wheel towing, and sponsons with their fuel cells 2.21 m further
ahead of the CG.
