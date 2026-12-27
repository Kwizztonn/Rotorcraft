# ADR 0019: Fuel in the sponsons, aft-retracting main gear, float reserve, aft-body fairing

Date: 2026-12-19 · Status: accepted · Spec: `docs/specs/round18-layout.md`

## Context

After the Rev3.7 review the instructor asked for these changes:

- Look at the fuselage streamlines.
- Watch which way the retractable gear opens.
- Floating is good, but check the float sizes.
- Under-floor fuel is not common: place the tanks where comparable helicopters carry them.
- Draw the GA drawing without colour.
- Show that seats, baggage and the other items fit in the model.

The Rev3.4 layout carried two cells under the cabin floor (x 5.85-7.75 m). The aft body rose 1.0 m
over 1.0 m behind the baggage bay, which is a 45 deg ramp. The floats displaced exactly MGW.

## Comparable aircraft

| Aircraft | Fuel location | Source |
|---|---|---|
| S-92 | left and right sponson crash-resistant cells, 760 US gal usable | [LockheedS92A2023] |
| AW139 | two main cells wrapped around the baggage bay behind the cabin | [AIN2007AW139] |
| H225 / AS332 | under the cabin floor | secondary (trade press), UNVERIFIED |
| Bell 525 | beneath the cabin floor | secondary (trade press), UNVERIFIED |

A US fuel-system design study [DTICAD0818330] finds forward under-floor tanks prone to crash
damage and prefers fuel high, above floor level. The NTSB S-61N recommendations [NTSBA10148] tie
under-floor tanks to a post-crash fire.

## Decision

> ADR 0022 replaces the cell volume (2,434 L from the drawn shape), the float-pack position
> (between the cell and the main-gear strut) and the float water density (fresh water).

- **Fuel cells in the sponsons (S-92 pattern).**
  - Each cell box is x 5.45-7.85, y 1.43-2.12, z 0.65-1.49 m. 90 % of it is usable: 2 % expansion
    space (14 CFR 29.969 wording UNVERIFIED) plus bladder, baffles and unusable fuel, a team
    allowance. That gives 2504 L usable against the 2428 L sized tank.
  - The centroid is x 6.65 m, inside the CG band. Burning the M1 fuel moves the CG by about 2 cm
    (4 cm with the Rev3.4 under-floor tank). The AW139-style aft position would move it by about
    0.3 m, more than the whole band.
  - Cross-feed balancing limits the left-right difference to 100 kg (team assumption). With a
    1.775 m lateral arm, this replaces the old worst-case bound of a full cell against an empty one.
- **Sponson grows** to x 5.40-9.30, y 1.40-2.15, z 0.62-1.52 m (span 4.30 m). It holds the cell
  forward, the main-gear bay aft and the float pack on top.
- **Main gear retracts aft.**
  - The wheel swings 90 deg about a trunnion at (8.15, 1.05) m and stows at x 8.60-9.20,
    z 0.75-1.35 m, behind the cell and inside the sponson.
  - A crash collapse folds the strut away from the cells.
  - Forward retraction would put the stowed wheel inside the cell. Moving the cell forward
    instead would separate the fuel from the CG.
  - The price is that the airflow does not help emergency extension: gravity and the oleo gas
    spring must lock the gear down (CS 29.729 emergency extension).
- **Floats carry MGW plus 25 % excess buoyancy** [FAAAC29-2C, UNVERIFIED secondary quote]. The
  hull buoyancy is extra reserve.
- **Aft-body fairing.**
  - New stations are (8.70, 1.18, 0.80, 3.10), (10.20, 0.84, 1.12, 3.02) and
    (11.70, 0.60, 1.44, 2.97). The steepest belly slope is 12.2 deg.
  - Seddon [Seddon2011, §6.6] keeps the flow attached while phi - alpha < 20 deg. With the
    trimmed 145 kt attitude alpha = -6.4 deg, the belly may rise at most 13.6 deg. phi - alpha =
    18.7 deg. A first try at 13.1 deg left only 0.4 deg of margin, so the ramp was spread further.
  - The baggage bay stays inside the body (test).
- **Monochrome GA.** The three-view is black on white, and the plan view shows the sponsons.
- **Fit table.** `core/packaging.py` compares need against have for seats, aisle, baggage, fuel
  and the stowed wheel. A deck slide shows the table, and tests pin every row.

## Consequences

- Body plus sponson wetted area rises from 123.9 to 138.1 m^2.
  - The AFDD body weight follows: MGW goes from 9650.4 to 9676.4 kg and empty mass from 6336.5
    to 6361.0 kg.
  - M2 still carries 10 passengers, with a reserve margin of 25.5 kg (was 26.1 kg); +1 % fuel flow leaves 6.8 kg.
  - The Rev3.4 goldens in `tests/test_sizing.py` are updated (CHANGELOG 0.16.0).
- The drag areas stay at 3.4 / 4.1 m^2. The fairing's drag gain is not credited, and the larger
  sponsons' extra frontal area (about 0.04 m^2, estimate) is inside that uncertainty.
- The zone-area test tolerance goes from 2e-4 to 1e-3. Where min(a, b) swaps inside the new
  8.70-10.20 m segment, the station-perimeter trapezoid and the resampled zones differ by 0.05 %.
- Out of scope:
  - float pack mass and stowed volume (no source; volume now in ADR 0024);
  - structural sizing of the sponson (not our responsibility per the instructor).
