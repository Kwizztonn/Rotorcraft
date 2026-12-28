# ADR 0032: Study of a larger horizontal stabiliser

Date: 2026-12-28 · Status: study accepted; the design keeps 3.0 m² (recommendation corrected the same day)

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
stabilator that turns.

### Whole design at 5.0 m²

`python scripts/stabiliser_study.py --full` runs the complete review again (`assets/stabiliser_full.json`).

| Item | 3.0 m² | 5.0 m² |
|---|---|---|
| Take-off / empty mass | 9,614 / 6,354 kg | 9,649 / 6,384 kg |
| Usable fuel (cells hold 2,404 L) | 2,359 L | 2,365 L |
| Mission 2 margin with 10 passengers | +64 kg | +61 kg |
| Drag area | 2.820 m² | 2.854 m² |
| Hover power / cruise power on mission 1 | 2,162 / 1,959 kW | 2,172 / 1,968 kW |
| V_LRC / V_max at 1,830 m | 165.4 / 189.7 kt | 165.0 / 188.9 kt |
| OEI hover margin / OEI climb to 200 ft | +67 kW / 2.18 m/s | +58 kW / 2.10 m/s |
| Hover ceiling, engines / tail rotor | 3,129 / 1,312 m | 3,094 / 1,271 m |
| CG range at the missions | 6.516 to 6.686 m | 6.541 to 6.713 m |
| Largest aft flapping | 6.1° | 5.9° |
| Fleet / fuel per day | 9 / 43.0 t | 9 / 43.2 t |
| Price of one aircraft | 31.2 M$ | 31.2 M$ |

Every requirement of the Brief stays met, and the rotor, the engines, the D-value and the cabin do not change.

### Other helicopters

| Helicopter | Area m² | Area / disc | Tail volume | Type |
|---|---|---|---|---|
| CH-53D [Heffley1979] | 3.71 | 0.97 % | 0.012 | fixed |
| BO 105 C [Heffley1979] | 0.81 | 1.07 % | 0.010 | fixed |
| OH-6A [Heffley1979] | 0.68 | 1.34 % | 0.015 | fixed |
| UH-1H [Heffley1979] | 2.03 | 1.21 % | 0.010 | moves with the stick |
| UH-60A [Hilbert1984] | 4.18 | 1.99 % | 0.022 | turns automatically |
| Design, 3.0 m² | 3.00 | 1.42 % | 0.013 | fixed |
| Study, 5.0 m² | 5.00 | 2.37 % | 0.022 | fixed |

The trend of [RandKhromov2004] gives 2.2 m² at our mass. 3.0 m² is therefore normal for a fixed stabiliser, and a
fixed one of 5.0 m² would be larger than every fixed one in the table.

**Recommendation: keep 3.0 m² and give the pitch stability to a flight control system that survives a failure.** This is
the usual solution. 4.0 m² is a moderate step (+17 kg, highest dM/dalpha +40). 5.0 m² makes sense only as a stabilator that turns,
or after the trim change in the rotor wake is calculated. The first version of this ADR recommended 5.0 m²; it compared
only with the UH-60A, whose stabilator turns.

The 6.3 m² of ADR 0031 holds for a fixed CG. With the CG shift the light aircraft at 60 kt stays at about +4 kN m/rad even
with 8.0 m².

## Limits

- The trim change when the rotor wake reaches a large fixed stabiliser [Prouty1990, Ch. 10] is not calculated.
- The mass of the tail boom does not grow with the tail load. Folding and the strength of the spar frame are not checked.
- The limits of ADR 0031 also hold here.

## Alternatives rejected

- **Change the design now**: every number, drawing and deck of the frozen Rev3.8 would change.
- **A fixed 5.0 m²**: outside the range of fixed stabilisers, with an unknown trim change in the rotor wake.
- **More than 6 m²**: little gain, because the heavier tail moves the CG aft.
