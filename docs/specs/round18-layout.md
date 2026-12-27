# Round 18 spec: fuel in the sponsons, aft-retracting gear, float reserve, aft-body fairing

Date: 2026-12-19. Source of the requests: instructor feedback after the Rev3.7 review, confirmed
by the user ("A + bu yazdıklarımı yapabilirsin"), plus the instructor's request to place the fuel
tanks the way comparable helicopters do.

## Goal

Move the layout to what comparable offshore helicopters do, show that everything fits, and
re-close the sizing on the new geometry. Units SI, datum unchanged (x aft from the nose, y to
starboard, z up from the ground line).

## Decisions

1. **Fuel cells in the sponsons** (S-92 precedent; ADR 0019).
   - Comparable aircraft:
     - S-92: left and right sponson crash-resistant cells [LockheedS92A2023].
     - AW139: cells around the baggage bay behind the cabin (AIN 2007).
     - H225 and Bell 525: under the floor (secondary sources).
   - The DTIC fuel-system design study and the NTSB S-61N case both link forward under-floor
     tanks to crash damage and post-crash fire.
   - Cell envelope, each side: `FUEL_TANK_BOX_M` = x 5.45-7.85, y 1.43-2.12, z 0.65-1.49 m.
     The usable fraction 0.90 covers the 2 % expansion space (14 CFR 29.969, UNVERIFIED wording)
     plus the bladder, baffles and unusable fuel (team allowance). That gives about 2500 L usable,
     which must be at least `TANK_DESIGN_CAPACITY_L` = 2430 L (test).
   - The fuel centroid comes from the box (x 6.65, z 1.07, lateral arm 1.775 m), so the fuel sits
     inside the CG band.
   - A side-to-side imbalance limit of 100 kg (automatic cross-feed balancing; team assumption)
     caps the lateral fuel moment.
   (ADR 0022 later replaced the volume with 2,434 L and moved the float pack behind the cell.)
2. **Bigger sponson.** `SPONSON_BOX_M` = x 5.40-9.30, y 1.40-2.15, z 0.62-1.52, so the span is
   4.30 m. It houses the fuel cell (forward), the main gear (aft) and the float packs (top).
3. **Main gear retracts aft** into the sponson bay behind the fuel cell.
   - The trunnion is at x 8.15, z 1.05. The wheel stows at x 8.60-9.20, z 0.75-1.35 (test: inside
     the sponson and behind the cell).
   - If the gear collapses in a crash it folds aft, away from the cells.
   - Emergency extension is by gravity plus the oleo gas spring. Unlike a forward-retracting gear,
     the airflow does not help it lock down.
4. **Floats with 25 % reserve buoyancy** (AC 29-2C guidance quoted in a secondary source;
   UNVERIFIED). This is about 11.8 m^3 in total; the hull buoyancy remains as extra reserve.
5. **Aft-body fairing.**
   - The belly upsweep must keep the flow attached in cruise. The criterion is phi - alpha < 20 deg
     [Seddon2011, §6.6], with alpha the cruise attitude (-6.4 deg at 145 kt, from the trim model).
   - New stations replace the 45 deg ramp at x 8.70-9.70 with slopes of at most 12.2 deg (test:
     max slope + |alpha| < 20 deg).
   - The baggage bay still fits (test).
6. **Fit table.** A core `packaging` module lists required versus available space for:
   - seats and aisle,
   - baggage,
   - fuel,
   - main gear stowage.
   
   It goes on a new deck slide.
7. **Monochrome GA drawing.** The three-view is black and white, and the plan view shows the
   sponsons.

## Out of scope

- Structural sizing (the instructor said we are not responsible for structural design).
- Drag credit for the fairing: the drag areas stay at 3.4/4.1 m^2 (team assumption).
- Float pack mass and stowed volume (no source found; volume now in ADR 0024).

## Verification

- Run ruff, mypy, lint-imports, and the full pytest suite with coverage (including the slow
  goldens, updated with ADR 0019 and a CHANGELOG entry).
- Run the critical-coverage and test-ratio reports.
- Rebuild review.json, the figures, both decks and the CAD document.
- Run `viz/team3/check_model.mjs` and `validate.py` on both decks.
