# ADR 0032: Study of a larger horizontal stabiliser

Date: 2026-12-28 · Status: study accepted; the change to 5.0 m² is a recommendation, the user decides

## Context

ADR 0031 found that the aircraft is not stable in pitch without help at most speeds and left the stabiliser size open.
The user asked for a study of a larger one. Rev3.8 is frozen at 3.0 m².

## Decision

- `scripts/stabiliser_study.py` sets the area, the aspect ratio and the leading edge in a separate process before the core
  package is imported and runs the complete sizing, so the mass, the drag and the fuel all follow. The core package and
  the frozen design do not change. The first case is the design itself and must give the mass of `review.json`.
- The trailing edge stays at 15.27 m, so the gap to the tail rotor stays 0.16 m.
- The mass model books the tail at the station of its fuselage group. The study corrects the CG for the true station.
- The results are kept in `assets/stabiliser_study.json`, so the deck builds without the study run.

## Results

Highest dM/dalpha of the 15 cases of ADR 0031 (negative is stable); aspect ratio 4 except the last row.

| Area m² | Tail kg | MGW kg | M1 trip fuel kg | M2 margin kg | OEI hover margin kW | CG shift at MGW mm | Highest dM/dalpha kN m/rad |
|---|---|---|---|---|---|---|---|
| 3.0 (design) | 31 | 9,614 | 915 | 64 | 67 | 0 | +77 |
| 4.0 | 44 | 9,631 | 917 | 63 | 63 | 10 | +40 |
| 5.0 | 58 | 9,649 | 919 | 61 | 58 | 21 | +13 |
| 6.0 | 71 | 9,667 | 921 | 59 | 53 | 32 | +6 |
| 8.0 | 101 | 9,706 | 925 | 56 | 43 | 54 | +4 |
| 5.0, aspect 5 | 62 | 9,654 | 919 | 61 | 57 | 25 | +8 |

The tail volume S l / (A R) is 0.013 at 3.0 m² and 0.022 at 5.0 m². The UH-60A has 0.022 [Hilbert1984, Table 1], with a
stabilator that turns. **Recommendation: 5.0 m² (span 4.47 m, chord 1.12 m, leading edge 14.15 m) in the next revision.**
The flight control system is needed in every case.

The 6.3 m² of ADR 0031 holds for a fixed CG. With the CG shift the light aircraft at 60 kt stays at about +4 kN m/rad even
with 8.0 m².

## Limits

- The trim change when the rotor wake reaches a large fixed stabiliser [Prouty1990, Ch. 10] is not calculated.
- The mass of the tail boom does not grow with the tail load. Folding and the strength of the spar frame are not checked.
- The limits of ADR 0031 also hold here.

## Alternatives rejected

- **Change the design now**: every number, drawing and deck of the frozen Rev3.8 would change.
- **More than 6 m²**: little gain, because the heavier tail moves the CG aft.
