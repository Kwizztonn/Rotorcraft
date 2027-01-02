# Changelog

## 0.38.0 — 2026-12-30 (Design B is the final design, ADR 0038; Rev4.0 as the reserve, ADR 0037)

Design values change: MGW 9,613.9 → 9,669.5 kg, empty mass 6,354.1 → 6,403.8 kg, V_LRC 165.4 → 163.5 kt, OEI hover margin of
Mission 1 +16.8 → +13.5 kW (Brief rating) and −211 → −214 kW (certificate rating), Mission 2 fuel margin +64.1 → +59.2 kg.

### Design B, the final design
- `scripts/design_b.py` runs the complete review, the input audit and the stabiliser study for Design B (2 x RTM322-01/9A with
  modification C3098, rotor 17.16 m, 232 rpm, MGW 9,456.3 kg) and stores the short form in `assets/design_b.json`.
- `Team3_Design_B_Report` (group), `Team3_Design_B_Layout_Report` and `Team3_Design_B_Performance_Report` (individual). Chapter 10 of
  the group report compares both designs; `scripts/design_comparison.py` and `app/figures_comparison.py` calculate and draw it.
- `scripts/design_b_drawings.py`: all figures, the CAD package and the 3D pictures of Design B, stored in `assets/design_b/`.
  Every picture of the three reports is one of these; only the outline and the result chart of Chapter 10 show both designs.
- New 3D pictures from the geometry file, for both designs: fuel system, hydraulics, flight controls, cockpit, landing gear (extended and
  retracted) and ditching (`viz/team3/team3_systems.mjs`). They replace the concept pictures of an earlier shape in all reports.
- `app/figures_seating.py`: seats of the ten passengers of Mission 2, drawn from the seats that the CG calculation uses.
- `geometry_export.floats_dict`: the emergency floats are part of `team3_geometry.json`.
- The trade grids of `core/review.py` are module constants, and the long-radius rows of `core/rotor_sweep.py` take the lowest twist and
  taper of the grid, so both can be moved to another design. `scripts/input_audit.py` and `scripts/stabiliser_study.py` accept another design.
- Tests: `test_design_b.py`, `test_design_b_report.py`, `test_design_b_individual_reports.py` (headings, numbers and pictures of the final
  design), `test_figures_seating.py`; `test_reports.py` checks the text rules and captions of all six reports.
- The deliverables of Rev4.0 are in `deliverables/reserve_rev4.0/`.

- `deliverables/performance_section/`: the Performance chapter of Design B in three pages for the team's own LaTeX file, with half-width figures
  (`scripts/performance_section.py`), a dollar estimate for each mission marked as an extra, and `tests/test_performance_section.py`.
- Review of 2026-12-31 (numbers unchanged): the Design B reports now state the negative lift of the advancing tip at long-range cruise
  (96 % of the negative stall limit of the model, new test), the D-value of the 3D model with blade-tip corners (20.87 m), the 5 kg left of
  the growth allowance, the 5 mm between the engine envelope and the gearbox mount line, the pitch instability at the aft CG, the take-off
  rating of the certificate and the counting of the last airport stop in the fleet size. The empty-mass row of the conclusions names the
  crew (both designs). `scripts/stabiliser_study.py`: labels "CG at minimum mass" and "Margin of the F4 roof beam" (they named a mass of
  an older design and a member that is not the smallest margin). `tests/test_cad_tables.py`: the Design B run takes `src` of this checkout.
  `docs/assumptions.md`: mass of the fuel-flow case brought up to date (9,670 to 9,838 kg).
- Performance section: the cost table says that values per passenger are the daily total divided by 200, the one-engine text gives both
  margins (11 kW Brief, 9 kW certificate), and the CPI reference names the table it was read from. Chapter 10 of the Design B report
  names the stop after the last flight. The Design B test probes take `src` of this checkout.
- Instructor's comments of 2027-01-01 (ADR 0039): cost in dollars in the main text and the break-even of the manufacturer for a profit of
  10 and 20 % (`core/cost.py`: `profit_per_aircraft_usd`, `break_even_aircraft`; constants `DEVELOPMENT_COST_USD_2025`, its range and
  `PROFIT_MARKUPS`; chart `break_even`, `b_break_even.pdf`). Design B group report Section 6.10, individual performance report Section 7.2
  (new dollar table) and `deliverables/performance_section/` (break-even chart in place of the one-engine mass chart, which stays in the
  folder). The development cost of 1.0 billion US$ is a team assumption. Tests: `tests/test_break_even.py`. In
  `tests/test_performance_section.py` three text checks were removed or changed with the sentences they checked (autorotation descent,
  "2.7 times", "without them nine aircraft"); the numbers stay checked in the table rows and the fleet test.
- Instructor's comment on Figure 2: the Design B group report shows the power required and available in cruise with the speeds of the
  aircraft (chart `power_speeds`, `b_power_speeds.pdf`) instead of the power terms; the terms stay in the individual performance report,
  which shows the new chart as well. `app/charts_perf.py`: `fig_power_speeds`, `stall_speed_kt`. Tests: `tests/test_power_speeds.py`.

### Fixed in all reports (second audit)
- `stabiliser_full` of Design B compared the design with itself.
- The fuel consumption of 0.258 kg/kWh for the RTM322 had a wrong source and is removed; no result used it.
- The tail-rotor limits (C_T/sigma 0.12, fin factor 0.75) now have a source: Wiesner and Kohler, USAAMRDL TR 73-99 (1974). The factor 0.75 is
  optimistic for the worst wind direction; the product is safe if the blade section reaches C_l,max of about 1.05.
- The CG shift for a skin spread over its area is 87 mm (Rev4.0) and 99 mm (Design B).
- Charts had texts of the first design: rotor speed range, bend of the blade stall limit, hub heights, hover legend. They come from the data now.
- `seat_position_m` returned the last row for an unknown seat name; it now raises `KeyError`.
- Labels of the 3D pictures were too small in print; the render step now checks that no label is cut.
- Coordinates of a front door without a source are removed.
- Every picture of the six reports was compared with the design data and the text (41 findings). The front views of the ditching figure
  were a sketch with wrong proportions; they and the cabin section now come from `figures_layout.section_shapes`. The rotor disc, the fin,
  the tail bumper and the tail-rotor servo link are drawn from the data in all views, and the F4 roof beam (headroom 1,640 mm) is shown.
- Engine-option chart: an engine without a sizing solution has no bar. The constant `MASS_SEARCH_LIMIT_KG` is gone; the one-engine mass
  chart names the helideck limit of 12,000 kg instead of the end of the search.

- The CAD document wrote the tail gearbox, the tail bumper, the blade cuff and the openings for the tail shaft as fixed Rev4.0 values in
  every design; they follow the geometry now (`cad_tables_parts.missing_rows`, `shaft_roof_mm`).
- The blade drawing of Design B was 7 mm wider than the text; its scale is now 1:55 (`figures_cad_tail.blade_scale`), Rev4.0 keeps 1:50.
- The engine study of ADR 0036 took frame F8 of Rev4.0 (14.89 m) in place of its own 14.99 m. No result used it; the CAD package is rebuilt.
- The fuel-system figure says that the gravity fillers are not drawn.

### Changed in Rev4.0
- Engine cowling 1.90 → 2.60 m wide, top 3.85 → 4.00 m: it now holds two CT7-8A6 with the envelope of the type certificate
  (1,181 x 660 x 635 mm). Engines at y ±0.62 → ±0.80 m and z 3.47 → 3.55 m, diameter 0.40 → 0.65 m.
- Main rotor 248 → 244 rpm: with the cowling alone the OEI hover margin falls to +2 kW.
- Stabiliser 3.0 → 4.0 m²: the largest unstable pitch moment falls from 80 to 44 kN m/rad.
- Drag area 2.82 → 2.92 m², loaded CG 6.516–6.686 → 6.534–6.705 m, fuselage mass group 6.92 → 6.997 m, frame F8 14.62 → 14.52 m.
- `review.json`, figures, renders, CAD drawings and tables, group report and both individual reports follow Rev4.0.
  `deliverables/cad` holds the Rev4.0 package; `Team3_CAD_Dimensions_Rev3.9.pptx` is replaced by `Team3_CAD_Dimensions_Rev4.0.pptx`.
- `docs/assumptions.md`, `docs/input-audit.md` and the README baseline hold the Rev4.0 values. `docs/chapter_audit.md` stays the record of Rev3.9.
- `scripts/engine_alternative.py` sets the Rev3.9 constants itself, so the study of ADR 0036 stays reproducible.
- `Team3_Engine_Alternative_Report` is marked as a Rev3.9 screening study replaced by the Design B report, `Team3_Aero_Check` as based on Rev3.8.
- The design-step chart has one more step (248 → 244 rpm). All its steps use the airframe drag of the present design.
- `pyproject.toml`: `core/mass.py` is a 100 % critical target (its table of group stations changed).
- The reference `Bousman2001Hover` was a second entry of `Bousman2001`; one key is left.
- The decks, except the CAD deck, still show Rev3.9.

### Added
- `scripts/report_extras.py`, `assets/report_extras.json`, `tests/test_report_extras.py`: report numbers that the review does not hold.

### Found
- 35 kt side wind: the slower cruise needs 10 aircraft instead of 9 (calm air: 9).
- The slower rotor stores 3,585 instead of 3,744 kJ, so the runway decision speed rises from 14.0 to 17.5 m/s.
- Stall ratio in long-range cruise 0.90 → 0.95; bank without stall at that speed 24° → 17°.
- Tail-rotor hover ceiling at MGW 1,119 → 979 m. The advancing tip is now at drag divergence (excess Mach 0.013 → 0.001).
- Input audit: 9 instead of 8 of the 20 changes remove the OEI hover margin (new: accessories 60 kW, −3 kW).
- The runway take-off is more sensitive to the team values than the audit said: 4 of the 14 changes (acceleration 1.2 m/s², decision height 14 m,
  run-on speed 7.5 m/s, sink rate 3.0 m/s) leave no decision speed from which every earlier failure can be rejected above 90 % rotor
  speed. The lowest values are 89.5 to 90.3 %. The helideck take-off passes all 14 with the Brief rating.

### Fixed
- Engine-option chart: the label "−297" lost its minus sign at the axis edge.
- Performance report, fuel law table: the 9,830 kg belong to a factor of 1.111, not 1.112.
- Input audit: tail rotor share of the hover power, rotor speeds after the landing, yaw stability range and wheel load were still Rev3.9 values.

### Tests with a new reference
One test was removed with its constant (`test_mass_search_limit_is_the_one_of_the_sizing`); two chart tests replace it, and
`test_layout_figures.py` is new. One absolute limit is wider: see `test_body_flow`.
- Closure and review: MGW, empty mass, margins and masses of the missions (`test_sizing`, `test_review`, `test_input_audit`, `test_stabiliser_study`);
  +1 % fuel flow 46.27 → 41.24 kg; kit +8 kg 56.10 → 51.16 kg; third design step 10,349.26 → 10,372.69 kg; collective 9.34 → 9.63°; blade stall
  0.902 → 0.948 (6 blades) and 1.223 → 1.467 (5 blades); X-hub drive 996.03 → 1,005.36 kg; best reserve speed 147.5 → 145.0 kt; fleet in side wind 9 → 10.
- Geometry: cowling top 3.85 → 4.00 m, frontal area 8.019 → 8.683 m², drag area 2.820 → 2.925 m², stabiliser 3.0 → 4.0 m².
- `test_advance_ratio`: drag-divergence excess 0.0133 → 0.0011 (hand value 0.0005 plus 0.0006 for the flow through the disc);
  V_max 195.0/189.7 → 193.7/188.0 kt; the adopted row is read with `MR_RPM`.
- `test_envelope`: tail-rotor ceiling 1,119 → 978.5 m (main rotor torque +1.7 %); largest gap to the lecture equation 4.3/5.5 → 4.5/5.8 %.
- `test_envelope`, induced power: the old check allowed 1 %, and at 155 kt at sea level the flow through the tilted disc now makes 1.0 %.
  The test calculates this flow from the momentum equation and compares with a tolerance of 1e-6, so it is stricter than before.
- `test_model_limits`: power-limited speed 179.8 kt at 3,500 m → 181.4 kt at 3,000 m, because at 244 rpm the rotor ends before the power already at 3,500 m.
- `test_engine_options`: the T408 now stops at the end of the speed grid. A CT7-8A6 of 1,200 kg covers "does not close"
  and one of 3,000 kg covers "payload exceeds MGW". All three messages are checked.
- `test_cat_a_takeoff`: runway decision speed 14.0 → 17.0 m/s on the coarse map of the test, rotor energy 3,743.6 → 3,623.8 kJ, lowest rotor speed 0.903 → 0.904.
- `test_aerodynamics`: stall ratio 0.90 → 0.95, lateral cyclic 0.31 → 0.32°; the peak now changes its place between 115 and 120 kt (was 120 to 130 kt).
- `test_body_flow`: the zero-force check divides by the frontal area of the complete half airframe (5.02 m²) and no longer by that of the bare body (3.6 m²).
  The limit stays 0.02, so the absolute limit grows from 0.072 to 0.100 m². The panel model of the wider cowling gives 0.080 m², 1.6 % of the frontal area; the old limit would fail.
- `test_clearance`: the lowest gap may lie beside the centre line, because the crown of the cowling is flat; the test now limits the height difference to 0.01 mm.
- `test_reports`: one deck-edge clearance for both missions, no sink below the decision height, and the pitch stability of the rotor at both CG limits.
- Tests of the Rev2 and Rev3.1 rotors set 248 rpm themselves.

## 0.37.0 — 2026-12-30 (separate study: a certified engine for the 30-second requirement, ADR 0036)

No design value changes; Rev3.9 stays frozen. A fresh `review.json` is identical to the one before the change.

### Added
- `Team3_Engine_Alternative_Report.pdf`: 14 engine options, Design B (2 x RTM322-01/9A with a 17.16 m rotor) with missions,
  performance, systems, fuel, CAD, compliance and final parameters, and the options with three engines.
- `scripts/engine_alternative.py`, `scripts/engine_alternative_drawings.py`, `app/figures_alternative.py`,
  `assets/engine_alternative.json`, `deliverables/cad_engine_alternative/`; tests of the results and the report numbers.

### Changed
- The number of engines and the engine output speed are inputs of `EngineSpec`; the power after a failure uses (count - 1)
  engines. `engine.py` and `certificate_oei30_kw` are critical `targets` (100/100).
- Cases without a hover ceiling or a tail-rotor solution are reported as such and no longer stop the review.
- The blade drawing and the 3D label of the engine follow the design; both were fixed to the Rev3.9 values.

### Found, not changed
- Rev3.9 draws the engine as a cylinder of 0.40 m, but the certificate envelope of the CT7-8A6 is 0.66 x 0.64 m: the engine
  bay in the Creo model needs a wider cowling.

### UNVERIFIED (none is used in Design B)
- AL5512 mass and one-engine rating, all TV7-117V data, RTM322 fuel consumption from a second-hand source.

## 0.36.0 — 2026-12-30 (sources of the unverified values, version of the Brief)

No design value changes; Rev3.9 stays frozen. No checked value was wrong.

### Added
- Reports: which Brief is used (Rev. 2, 19 Nov 2026) and why the 30-second rating is 137 % of MCP. Both versions of the
  Brief give 137 % and exclude known engine ratings above MCP, so +17 kW is the design result; the certificate rating
  (-211 kW in Mission 1, -116 kW in Mission 2) is an additional check. Group A.6 and performance 3 and 6.1, with a test.
- Sources read for values that were marked UNVERIFIED: life raft 48 kg (Survitec data sheet), UH-60A blade 96 kg
  (NASA TM-4239), sweep principle (Leishman §3.5, Johnson §6.22), 25 % excess buoyancy (AC 29-2C, MG 10-4), 2 % expansion
  space (14 CFR 29.969), 7050 density and Poisson's ratio, CAP 1145 action A9.
- Comparison values for team estimates: accessory power 45 kW (UH-60A about 65 hp = 48 kW), float masses (S-76: 114 lb).

### Changed
- Books that could not be opened are no longer the cited source of a number: Raymer's gear angles now cite Gudmundsson
  §13.3, the lift slope the Virginia Tech notes eq. (9), the plate factor 5.34 NACA TN 1851. The values are the same.
- Speaker note of the empty-mass slide in three decks, edited in place: blade source named. No slide changed.

### Still UNVERIFIED
- T901 mass and MCP, T408 MCP (rejected engines only); tank position of H225/AS332 and Bell 525 (trade press only);
  amendment number of CS-29; author and year of DTIC AD0818330; year of the GE data sheet; Prouty chart readings of the
  rejected 8 % tip (ADR 0012); the scanned equation in ADR 0009.
- Without a published value, kept as team choices: roof-edge floats 40 kg, fuel difference limit 100 kg.

## 0.35.0 — 2026-12-30 (audit against the Brief, the task table and the cited sources)

No design value changes; Rev3.9 stays frozen.

### Added
- 2-minute OEI rating of Brief Rev. 2 (126.3 % of MCP), listed beside the 110 % and 30-second ratings in the group and
  performance reports: 1,947 kW installed at sea level, 148 kW short of the Mission 1 hover and 54 kW short in Mission 2,
  so no landing result uses it. `OEI2_TO_MCP` in `common/constants.py`; slide 2-minute value now comes from it.
- `tests/test_reports.py`: pounds of the cost table, one-engine sensitivity table, 2-minute rating.

### Fixed
- Group report: Mission 1 fuel is 2,709 lb (was 2,708, converted from the rounded mass). Performance report: gross mass
  with +100 kg empty mass is 9,733 kg (was 9,734).
- `docs/assumptions.md`: OEI mass limits and rotor speeds of Rev3.9 instead of Rev3.8.
- Citations compared with the books: Prouty's data cards are in App. B (not A), the lift-to-drag ratio is Leishman
  §5.5.3 (not §5.6), power in climb §5.5.4 (not §5.2), tail radius NDARC §11-1 (not §11-2), rotor weights §19-2.
- Decks edited in place: only those source lines (12 lines in four decks); no other slide content changed.
- Two tests failed on a clean copy because the files they read are generated (`output/review.json`,
  `output/team3_geometry.json`). They now skip until `review` and `geometry` have run, like the other tests of that kind.

## 0.34.0 — 2026-12-29 (final review: corrections, pictures and one set of numbers)

No design value changes; Rev3.9 stays frozen. Only new keys were added to `review.json`.

### Added
- `core/rotor_review.py`: largest cyclic and collective in hover; `review.json` also holds the stall ratio and the trim at V_LRC.
- `PLANNED_MH_PER_FH` = 1.8 (H175 scheduled value 1.2 plus 50 % for unscheduled work): 128 man-hours a day.
- Reports: drawings and renders of the slides in the appendices (group B, layout A, performance C). `assets/renders/concept_*`
  are the slide pictures; `team3_aft` and `team3_top` are new renders of the Team 3 model.
- `tests/test_reports.py`: the dimensions printed inside those pictures are compared with the results.

### Fixed
- Reports and decks: the 2 × 1,202 L are the volume of the cells, not usable fuel. Full tanks are 2 × 1,180 L = 1,922.3 kg.
- Reports and decks: seats and aisle need 2.32 m, two 20 mm seat gaps included; arrival mass (9,202 kg) and mass after the
  landing (9,185 kg) are named; the door type is open, so no sliding door is claimed.
- Decks edited in place: maintenance 1.8 instead of 1.2, stall ratio 0.90 at V_LRC, drag area 2.82 + 0.10 m² for the mast.
- Statements that contradicted each other (16 places): compliance table (offshore equipment is "Analysis", rafts not
  drawn), sign of the rotor pitching moment (H.1), cost input 3,820 kW, tail-wheel study 5.89 m and 6.6°, two tail drive
  shafts, empty-mass row of the conclusions. The fit table row is now "Fuel volume, sponson cells"; the fin corners in the
  tail drawing are P1-P4, because F1-F4 are frames.
- Decks: the RFP is met "by calculation" and ditching is a "Concept", as in the reports; the helideck mass is the arrival mass.
- Final deck pictures: blade tips swept aft (slide 71), no door rail (15), no forward door (55), "Tail bumper" (19).

## 0.33.0 — 2026-12-29 (hover model against UH-60A flight tests)

No calculated design value changes; Rev3.9 stays frozen (ADR 0035).

### Added
- `core/hover_validation.py`, chart `hover_validation` and key `hover_validation` in `review.json`: the hover model with the
  UH-60A rotor needs 4.3 to 7.6 % more power than flight tests at our blade loading.
- Performance report: comparison in Section 3.5; abstract, 8.4, 9.3 and 9.4 follow. Group report: one check in Appendix D.
- ADR 0035 also records two studies without a design change: fuel under the cabin floor, and how close Rev3.9 is to an optimum.

## 0.32.0 — 2026-12-29 (individual report on performance)

No calculated value changes.

### Added
- `docs/reports/Team3_Performance_Report.tex` and `docs/reports/performance/`: individual technical report for the performance
  role. The course template exists only for the layout role, so its structure is adapted.
- `docs/reports/shared/`: mission, speed, take-off and fleet tables printed by the group and the performance report.
- `tests/test_reports.py`: the wording and headline checks run for all three reports; the numbers of the performance report and
  the balance and power of the layout report are compared with the results file.

### Fixed
- Group report: Rev3.8 values left on the cover, in Section 2.7 (tail rotor 191 → 198 kW) and in Section 8.1; gross mass
  21,194 → 21,195 lb; diversion speed explained.
- Configuration and Layout report brought from Rev3.8 to Rev3.9. The one-engine hover leaves 58 kg, so only about 50 kg of extra
  empty mass is allowed (about 200 kg before).
- Final deck, slide 109, Turkish note: 10,349.0 → 10,349.3 kg as on the slide.

## 0.31.0 — 2026-12-29 (Rev3.9: 5 % hover download, mass heights from the drawing)

Rev3.9 replaces the frozen Rev3.8 (ADR 0034). MGW 9,613.7 → 9,613.9 kg, usable fuel 1,922.2 → 1,922.3 kg, 16 and 10
passengers, speeds and dimensions unchanged.

### Changed
- `DOWNLOAD_FRACTION` 0.03 → 0.05: installed hover power 2,162 → 2,216 kW, OEI hover margin 67.5 → 16.8 kW (Mission 1) and
  158.7 → 111.1 kW (Mission 2). The certificate rating gives −211 and −116 kW.
- Heights of the first five mass groups in `core/mass.py` come from the drawing: CG at take-off 2.01 → 2.20 m, overturn angle
  57° → 59° (limit 63°), largest flapping 6.1° → 6.3°.
- `core/cat_a_takeoff.py`: the runway decision speed must also allow every earlier rejection: 9.5 → 14.0 m/s.
- Golden values in `tests/test_sizing.py`. `tests/test_cat_a_takeoff.py`: the values follow the new decision points. The 1,955 kW
  example of the climb-rate regression is replaced by a direct comparison of zero and real climb rate at the failure, because
  the decision speed now moves until earlier rejections are safe; the certificate rating covers the case where none is.
- `tests/test_input_audit.py`: eight of 20 changed inputs now use up the OEI hover margin (three of 21 before).
- Group report, decks, CAD documents, figures and studies recalculated. The individual report is not changed.

### Added
- `tests/test_mass_heights.py`: the mass groups stand at the drawn hubs, gearbox and engines.

## 0.30.0 — 2026-12-28 (audit of the fixed inputs, whole design with a larger stabiliser)

Masses, powers, fuel, speeds and dimensions of Rev3.8 are unchanged (ADR 0032, 0033).

### Fixed
- Category A runway take-off distance: 221 m (was 875 m) with the Brief rating and 287 m (was 1,039 m) with the certificate
  rating. The code asked for a climb rate that never dips again; 14 CFR 29.61(a) asks for an established climb.
- Recommendation of 0.29.0 corrected: a fixed stabiliser of 3.0 m² is normal compared with existing helicopters, so it stays.
  5.0 m² is only sensible if it turns. Group report H.1, the main deck and the final deck are changed.
- `docs/assumptions.md` section 10: sensitivities run again for Rev3.8.

### Added
- `scripts/input_audit.py`, `assets/input_audit.json`, `docs/input-audit.md`: every input without a source, its check, and
  the aircraft sized again with 21 adverse values. Three of them break a requirement: fuel flow, hover induced power and a
  download of 7 %. `tests/test_input_audit.py` fails when a new input has neither a source nor a check.
- `scripts/stabiliser_study.py --full`, `assets/stabiliser_full.json`: the whole review with 5.0 m².
- Group report: tables of the whole design and of other helicopters in H.1, new section H.7 on the inputs.
- Decks: slides on the fixed inputs. `docs/references.bib`: Heffley1979, RandKhromov2004, Teles2023.

## 0.29.0 — 2026-12-28 (study of a larger stabiliser, decks up to date)

Masses, powers, fuel, speeds and dimensions of Rev3.8 are unchanged (ADR 0032).

### Added
- `scripts/stabiliser_study.py`, `assets/stabiliser_study.json`: the aircraft sized again with stabilisers of 3.0 to 8.0 m².
  Group report H.1 and the deck show the result: 5.0 m² is recommended for the next revision, Rev3.8 keeps 3.0 m².
- Main deck: slides on static stability, stabiliser size and the dollar estimate; drop check on the gear slide.
- Final deck: slides 115-117 on the same topics (the references are now slide 118); slides 23, 59 and 87 point to them.

### Fixed
- Group report H.1 and `docs/assumptions.md`: the neutral area of 6.3 m² holds only for a fixed CG.

## 0.28.0 — 2026-12-28 (static stability, dollar estimate, landing gear)

Masses, powers, fuel, speeds and dimensions of Rev3.8 are unchanged (ADR 0031).

### Added
- `core/static_stability.py`: static stability in pitch and yaw. Yaw is stable; in pitch the 3.0 m² stabiliser is too
  small at most speeds. The area is not changed.
- `core/cost.py`: extra cost estimate in 2025 dollars. The mission cost factors stay the answer to the Brief.
- `core/gear_drop.py`: load factor of the limit and the reserve-energy drop.
- `output/review.json`: `static_stability`, `cost` and `gear_drop`.
- Group report: Appendix H (stability, dollars, landing gear, avionics, frames, rotor details from the slides), market
  and competitor paragraph in Section 2.4, short references in Sections 4.10, 6.10, 7.3, 7.4 and 8.8.

## 0.27.0 — 2026-12-28 (review of the calculation limits)

Masses, powers, fuel, speeds and dimensions of Rev3.8 are unchanged (ADR 0030).

### Fixed
- `core/cat_a_takeoff.py`, `core/oei.py`: a rejected runway take-off starts with the real climb rate at the failure, and
  the 30 s power ends after 30 s. The lowest rotor speed is 90.8 %, not 91.8 %; the floor is 90 %.
- `core/point_performance.py`, `core/envelope.py`, `core/performance.py`: a rotor state without a trim solution gives no
  power and no V_max. The power-limited speeds at 4,000 m and 4,500 m are removed from the chart.
- `core/advance_ratio.py`, group report: the 220 rpm row of the rotor-speed trade is removed, because the rotor cannot
  make the thrust at V_LRC. `core/sizing.py`: the search starts at the heaviest mass with a trim solution.
- `core/mission.py`, `core/performance.py`: a radius shorter than climb plus descent, and a wind that leaves no ground
  speed, raise `SizingError`.
- `core/mass.py`, `core/sizing.py`: the empty mass is the sum of the groups for every engine and budget.
- Main deck: the reserve row shows the flown 145 kt and the 147.5 kt optimum.
- Door-surround drawing: more space between the note and the labels when another font replaces Carlito.

### Added
- `tests/test_model_limits.py`: regression tests for the points above and for branches without a test.
- `python-docx` (needed by `cli cad`) and `pypdfium2` (notebook tests) in `pyproject.toml`; font note in the README.
- `output/review.json`: `trim_kt` in the speed-altitude rows and `reserve_flown_m_s`.

### Changed
- `empty_groups` takes `engine_increment_kg`; `normal_takeoff` also returns the climb rate; `PowerGrid` has `converged`.
- `pyproject.toml`: `core/mission.py` and `core/performance.py` are 100 % critical targets.

## 0.26.0 — 2026-12-28 (aerodynamic check of Rev3.8)

Masses, powers, fuel, speeds and dimensions are unchanged (ADR 0029).

### Fixed
- `core/forward.py`: the linear inflow is larger over the rear of the disc. The disc map mirrors fore and aft, the peak
  stall ratio at V_LRC moves from 294° to 246°, and the lateral cyclic A1 changes sign.
- `core/envelope.py`: the lecture power equation uses the trim thrust of each speed and the mast drag. The largest
  difference from 40 kt is 4.2 % at sea level and 5.5 % at 1,830 m, not 2 %.
- Reports and decks: the reason for the 16.40 m rotor (lowest hover power only at a fixed 248 rpm).

### Added
- `core/point_performance.py`: `tail_hover_margin` and `hover_ceiling_tail_m`; `tail_m` in the WAT rows and a third
  curve in the WAT chart. The 3,129 m and 2,525 m ceilings are now called power limits.
- `docs/reports/Team3_Aero_Check.tex`: short internal report of the check with its charts.

### Changed
- `power_curve` in `output/review.json`: the closed-form terms are in each row (`notes`), not in one top-level block.
- Group report: AI declaration covers this check. The individual report is unchanged.
- `pyproject.toml`: `_Disc.__init__` moved to the 100 % critical targets; the rest of `core/forward.py` stays at 98 %.

## 0.25.0 — 2026-12-28 (slide decks brought up to date)

The calculations and the reports are unchanged. The user asked for slides again after round 28.

### Changed
- All five decks in `deliverables/` and the question-and-answer document carry the current numbers and the current
  charts: one-engine landing (rotor speed 97 % / 99 %, certificate rating 87 % / 92 %), floats 12.0 m³ in fresh
  water, usable fuel 2,404 L, fuel cell 2.37 m long at x 6.635 m, stowage margins, CG 6.531 m and hover trim.
- Main deck: door, sponson, skin, engine-data and maintenance slides follow the Rev3.8 drawings and the reports.
- Final deck, slide 17: the two cell numbers printed inside the team's cabin picture are corrected.
- `README.md` and `AGENTS.md` say which decks are built and which are edited in place.

### Fixed
- Main deck, fuel location: the CG shift of the belly and aft tanks was older than the calculation (now −36 mm and
  −256 mm, each from its own take-off CG).
- Main deck, belly upsweep: the pitch at 145 kt was used for the cruise speed. At V_LRC the angle is 19.2°, under the
  20° rule; at 190 kt it is 21.2°, above the rule.
- Main deck, section 04: a tile showed the tail-rotor tip gap as the blade-to-cabin gap.
- CAD deck: the plan, cabin, sponson, tail and blade drawings ran off the slide.

## 0.24.0 — 2026-12-27 (Category A take-off paths, corrected one-engine landing)

The Rev3.8 sizing (masses, powers, fuel, speeds) is unchanged.

### Added
- `core/cat_a_takeoff.py` (ADR 0028): continued and rejected take-off after an engine failure at the TDP, runway
  and helideck, and the flight after a failure at the LDP. Results under `cat_a` in `output/review.json`, figure
  `takeoff`, Table and Figure in Appendix F of the group report. The one-engine mass-limit chart moved to Appendix F as well.
- `selection.certificate_oei30_kw`; `nr_min_certificate` for the landing.

### Changed
- Compliance table of the group report: 8 met, 12 by analysis, none open. The fuel-cell drop row and the row for
  flight after a failure at the LDP were stricter than the Brief.
- `core/oei.py` moved to the 100/100 critical-coverage targets; `core/cat_a_takeoff.py` added.
- `test_rejected_landing_profile`: the superseded mass of 9,916 kg now has to fall below 90 % rotor speed; the
  Rev3.8 mass has to stay above it.

### Fixed
- One-engine landing: the power model gave too much credit for the descent and had no load factor. Lowest rotor
  speed 97 % (M1) and 99 % (M2) with the Brief rating (was 100 %), 87 % and 92 % with the certificate rating.
- Smooth curves showed corners in the charts, because Plotly drops points (`line.simplify`); it is now off.

## 0.23.0 — 2026-12-27 (group and individual report in LaTeX, corrected charts, CAD document layout)

The Rev3.8 sizing (masses, powers, fuel, speeds) is unchanged. The slide decks are no longer updated from
this round on (user decision).

### Added
- `docs/reports/`: the group technical report and the individual report "Configuration and Layout" in
  LaTeX, with the headings of the two course templates. Cover data are in `docs/reports/details.tex`.
- `python -m rotorcraft.app.cli report` (`app/report.py`): typesets both reports and writes the PDFs and
  an Overleaf ZIP to `output/reports`. It needs `latexmk` and `biber`, and it stops on a missing figure or
  an undefined reference. `all` runs it too.
- Every figure is also saved as vector PDF next to its PNG.
- `core/skin.py` (ADR 0027): one smooth outer skin for the body, the sponsons and the cowling. The drawings,
  the 3-D model, the CAD tables and the blade-clearance check use it. It adds 10.3 kg, taken from the growth
  allowance.
- `core/body_flow.py` and figure `body_flow`: potential flow (source panels) around the smooth body, with
  streamlines and pressure coefficient. No friction, rotor wake or separation.
- Interactive Team 3 page `viz/team3/index.html`, adapted from the helicopter part of the Sunumatik kit:
  exterior, cutaway, exploded and rotor-flow views with our geometry and flight numbers. `cli geometry` also
  writes its data, `viz/team3/team3_data.json` (`app/page_data.py`). Checks: `viz/team3/check_page.js` and
  `tests/test_page_data.py`.
- `tests/test_reports.py`: headings and headline numbers of the reports against the templates and
  `output/review.json`.

### Changed
- Charts are redrawn for a 160 mm text width: larger text, no overlapping labels, `V_max` of each
  altitude at its own power limit, the stall limit marked at 184 kt.
- Blade gap with the smooth skin: 0.66 m to the cowling without flapping, 0.58 m at 6.13° and 0.27 m at the
  10° stop to the cockpit roof (was 0.61, 0.53 and 0.24 m).
- CAD dimensions document (`Team3_CAD_Dimensions.docx`): new drawing sheets and page layout
  (`app/figures_cad*.py`).

### Fixed
- CG shift of the three tank positions: each option now starts from its own take-off CG. Under the floor
  36 mm (was 39 mm), behind the cabin 256 mm (was 291 mm), sponsons 15 mm.
- The check of the stowed main wheel uses the tapered sponson tail, not the full section: 0.09 m margin at
  the top and 0.05 m at the bottom.
- The gap between the tail drive shaft and the boom is measured to the smooth skin: 0.091 m at the fin root
  (was 0.10 m to the straight station lines; needed 0.08 m). `tail_shaft_gap_m` and its tests, the reports
  and the CAD document changed.
- Independent check of every number in both reports and the CAD document: 40 local corrections (wording,
  sources, rounding), no headline value changed. Charts: μ = 0.40 is called a guide, the 90 % rotor speed is
  a team limit, the old 135 kt cap is gone from the specific-range chart. Drawings: crew seats at the same
  height as the passenger seats, both roof floats shown, and the instrument panel has one size in every
  drawing (`INSTRUMENT_PANEL_Z_M`, `INSTRUMENT_PANEL_HALF_WIDTH_M`).
- The CAD document gives the two openings that the tail drive shaft needs in the body roof;
  `tests/test_cad_doc.py` derives them on its own.
- The cutaway label of the tail rotor points at the hub.
- ADR 0023: disc margins (+0.013 at V_LRC), V_max row at 1,830 m (190 kt, not 195 kt), 20 kW instead of
  21 kW at 240 rpm, sonic tip speed at -40 °C is beyond the available power, one-engine margins of both
  missions and both rating rules, mu 0.40 is a guide for the maximum speed.
- ADR 0024: pack ratio 34:1 from the pod envelope, 150.6 L in a 154.2 L bay, one gas bottle per sponson.
- ADR 0025: F4 load 502 kN ultimate (was 326 kN), new member table, 111.5 kg, source for the HH-60G frame
  cracks, open item for the door type.
- `docs/assumptions.md` and `README.md`: fuel-cell volume, CT7-8A6 margin at 12 t (+62 kW), stall-free speed
  at 1.15 g (152 kt), GE part-power case on Rev3.8, and other values that differed from `review.json`.
- `deliverables/PDF_Markdown.ipynb`: page pictures also for Turkish captions and for pages with drawings;
  a second run reuses the uploaded PDF and goes on where it stopped; spaces inside `\text{}` and after
  one-digit exponents are kept; the file names in the text are the real ones. Tests for each case.
- `deliverables/Team3_Instructor_Comments.docx`: float pack, fuel volume, gas bottle and door-surround
  mass follow the values above.

## 0.22.0 — 2026-12-27 (Mach and advance ratio, engine alternatives, float pack, door surround; ADR 0023-0026)

The Rev3.8 sizing (masses, powers, fuel, speeds) is unchanged.

### Added
- `core/advance_ratio.py`: Mach number against M_dd over the whole disc, reverse-flow area, lift-to-drag
  ratio, cold-day speed limit and a tip-speed trade. Deck slides "Speed of sound and M_dd", "Advance
  ratio" and "Tip-speed trade".
- `core/engine_options.py`: the design re-sized with ten engine options, two of them three-engine
  layouts. Two deck slides. Screening study; the CT7-8A6 stays.
- `core/door_surround.py`: header, sill and edge frames for frame F4 at the aft door (111.5 kg inside the
  maturity allowance). Deck slide, CAD document section and CAD deck slide.
- `deliverables/PDF_Markdown.ipynb`: Colab notebook, PDF to Markdown with LaTeX equations (Marker).

### Changed
- Float pack from the pod of the CH-46 system (34:1), 150.6 L per sponson float (was an estimate of about
  90 L with the bottle). One gas bottle per sponson, above the gear strut. The fuel cell gives up 30 mm:
  2,404 L usable (was 2,434 L), 2,359 L needed.
- Data charts use a MATLAB look (ADR 0026).
- The nose gear retracting aft is a decision, no longer a proposal (ADR 0022).
- `size_design` raises `SizingError` when an engine is too heavy to close, instead of a numeric error.
- `tests/test_packaging.py`: the tests of the old fabric-thickness pack model are replaced, because that
  model is gone.
- `[tool.critical-coverage]`: `door_surround.py`, `advance_ratio.py`, `engine_options.py` and `sizing.py`
  (moved from the legacy list) are 100 % targets.

### Fixed
- `docs/assumptions.md`: advance ratio 0.40 (was 0.38) and advancing-tip Mach 0.87 (was 0.86) at V_LRC.
- CAD document: the DOCX settings now pass the OOXML schema check (zoom percentage was missing).

## 0.21.0 — 2026-12-27 (instructor comments: stall chart, engine ratings, CAD layout; ADR 0022)

The Rev3.8 sizing (masses, powers, fuel, speeds) is unchanged.

### Fixed
- Retreating-blade-stall chart: one curve per airfoil panel. The bend near 125 kt was the critical
  section moving between panels, not a sudden stall. The specific-range chart has a single axis.
- Fuel-cell volume from the drawn shape: 2,434 L usable (was 2,504 L from the plain box).
- Emergency floats sized for fresh water (AC 29-2C MG 10): 12.0 m³ (was 11.7 m³ for sea water).
- Tail drive shaft in the 3-D model: 0.10 m from the boom skin (was about 6 mm).
- `docs/assumptions.md`, `docs/chapter_audit.md`, `viz/README.md`: stale fleet, fuel, M_dd, one-engine
  hover and MGW values.

### Added
- Deck slides "Retreating-Blade Stall" and "Rating Basis" (catalogue, installed, Brief 30 s and
  type-certificate 30 s in one table).
- `io/airfoils.py` and `assets/airfoils/`: SC1095 and SC1094 R8 coordinates (NASA/TP-2003-212265).
- CAD: nose-gear retraction, float pack, tail-shaft path and blade-section tables and drawings.
- `deliverables/Team3_Instructor_Comments.docx`: every comment, its cause, the fix and its report page.

### Changed
- Cost Factors slide: maintenance hours per flight hour from the H175 brochure (1.2, scheduled), as the
  Brief asks; the CTM dollar figure stays in the notes.
- `[tool.critical-coverage]`: `packaging.py` and `ditching.py` are 100/100 targets.
- `core.review`: new `retreating_blade` block; `packaging` has the nose wheel, float pack and shaft.

## 0.20.1 — 2026-12-24 (engine table on one rating basis, 3-minute performance speech)

### Fixed
- Engine selection table (final deck slide 25, `f09_engines` in the repo deck): the MCP column was uninstalled and
  the 30 s column showed the type-certificate rating (CT7-8A6 1,884 kW) while the margins used the
  rating the Design Brief requires. Both columns are now installed ratings with 30 s = 1.37 MCP
  (DDN 6), so CT7-8A6 reads 1,541 / 2,112 kW as on slides 24 and 37. Results are unchanged.

### Added
- `deliverables/Performans_EN_TR_v4.pdf`: the presenter's performance notes with a 3-minute speech for
  slides 32-38 (354 words, EN and TR).

### Changed
- `Team3_Final_Sunum_Rev2.1.pptx` is now `Team3_Final_Sunum_Rev2.2.pptx`; only slide 25 differs.

## 0.20.0 — 2026-12-23 (door behind row 4, aero and performance talk)

### Changed
- `CABIN_DOOR_M`: the sliding door moved from ahead of row 1 to behind row 4, x 6.80-7.55 m, as in the
  team's CAD. The door now cuts main frame F4 (x 7.30 m); the CAD cabin table says so. Sizing, masses
  and CG are unchanged (the mass model has no separate door item). Test
  `test_cabin_door_opens_behind_the_last_seat_row`.
- Layout figure: doors drawn in the plan view, door labels clear of the fuel cell and the wheel.
- Tail-wheel slide and ADR 0017: the argument against the taildragger is the fuel ahead of the CG,
  no longer the door.
- `docs/chapter_audit.md`: Prouty Ch. 1 and six more book checks.

### Added
- `deliverables/Team3_Aero_Performance_5min.pptx` (6 talk + 20 backup slides, EN/TR notes),
  `Team3_Aero_Performance_QA.docx` (33 questions) and `Team3_Final_Sunum_Rev2.1.pptx` (the team's
  final deck, corrected, with a note per slide; slides 17 and 80 use the calculated cabin floor
  z 1.33 m and fuel cell section 690 x 840 mm); scope in `docs/specs/round23-aero-performance-talk.md`.

## 0.19.0 — 2026-12-22 (final team deck Rev3.10, stall-screen fix)

### Fixed
- `core.forward.forward_bet`: the stall screen counts lifting sections only. A station beside the
  reverse-flow region (0.47R, psi near 268 deg, U_T of a few m/s) carried no thrust but set the
  peak C_l/C_l,max above 160 kt. At V_LRC f is 0.88 at the M1 cruise mass (was 1.29) and 0.90 at
  MGW (was 1.24); in the V-h chart stall takes over from power at about 1.3 km (was 1.5 km).
  Regression test `test_stall_screen_ignores_sections_that_carry_no_lift`. Sizing unchanged.
- Slide sources: numbers that disagreed between slides (stall ratio by mass, tip Mach against M_dd, V_max crossover,
  FPSO deck mass, tank capacity against need, book-check count) now come from `review.json`
  and name their condition; a missing f-string prefix in `deck_slides_f.py`.

### Changed
- `fig_group_weights` draws the Mi-8 and UH-60A shares from NASA CR-3580 next to our masses and
  replaces the picture `assets/group_weights_cr3580.png` (removed).
- Mass-closure step label names the flat-plate area (`f = 2.82 m²`); the only change in
  `review.json` besides the stall ratio.
- README baseline moved from Rev3.3 to the frozen Rev3.8 values.
- `deliverables/Team3_Ara_Sunum_Rev3.10.pptx` (the team's Rev3.9 file edited in place, 114 slides)
  replaces `Team3_Ara_Sunum_Rev3.8.pptx`; scope in `docs/specs/round21-team-deck-rev310.md`.
- Bibliography: Stepniewski and Shinn (1983), Schwinn et al. (2021).

## 0.18.0 — 2026-12-19 (design freeze Rev3.8, CAD dimension deck)

### Breaking
- `core.review._hover` returns a nested `ops` block (`core.ops_limits`); review.json `hover.ops`.
- `app.deck_slides_s._render(k, s, assets, name, x, y, w, note)` takes a path relative to
  `assets`; the Sunumatik kit renders are no longer used on any slide.
- `app.team_edits._SUB_CAD` removed; team CAD slides 7-14 take titles from `_CAD_VIEWS`.
- Row builders `principal_rows`, `cabin_rows` and `READING` moved from `app.cad_doc` to
  `app.cad_tables`.

### Added
- ADR 0021: Rev3.8 frozen for CAD (MGW 9613.66 kg, empty 6354.10 kg, fuel 1922 kg).
- `core.ops_limits`: hover induced velocity, vortex-ring band (0.23-1.25 v_h, Prouty 1990),
  vertical autorotation 2 v_h, tail-drive design torque 2 x hover, Seddon V_max cube-root check;
  constants `VRS_ONSET_VH`, `VRS_END_VH`, `VERTICAL_AUTOROTATION_VH`, `TAIL_DRIVE_TORQUE_FACTOR`.
- `core.rotor_review.flapping_review`: hover roll with the hub moment (`hover_roll_min/max_deg`,
  Bramwell 2001 eqs. 4.16-4.17): -3.3 deg against -4.1 deg from the force balance alone.
- Backup slides k01 (book check, 11 rows) and k02 (operating limits); `docs/chapter_audit.md`.
- `app.cad_deck`: 12-slide CAD dimension deck `Team3_CAD_Dimensions_Rev3.8.pptx` (ITU template,
  one drawing and its mm table per slide), built by `cli cad` next to the DOCX.

### Changed
- Backup slides no longer repeat the main slide's picture or headline; each has its own title and
  the detail table. Stale Rev3.3/Rev3.4 notes now read Rev3.8.
- Systems slides use Team 3 renders built from the layout constants.
- Team deck: CAD and structures slides titled by content; fuel slide names the fuelling ports.

## 0.17.0 — 2026-12-19 (Prouty Ch. 4 drag build-up, team deck Rev3.8)

### Breaking
- Flat-plate area comes from a component build-up (`core.drag`, ADR 0020) instead of the team
  value: f = 2.82 m² (was 3.4). `DRAG_AREA_FORWARD_M2` and `DRAG_AREA_REARWARD_M2` removed;
  `REARWARD_DRAG_RATIO` (4.1/3.4) and the build-up coefficients added to `common.constants`.
- Goldens re-baselined: MGW 9676.41 -> 9613.66 kg, empty 6361.02 -> 6354.10 kg, M2 margin
  25.47 -> 64.13 kg; V_LRC 157 -> 165 kt; fleet 10 -> 9 aircraft (calm and 35 kt crosswind).
- Power grid to 195 kt (`GRID_SPEED_MAX_KT`, was 170) and point-performance curve to 210 kt, so
  V_LRC and the sea-level V_max stay inside the sweep.
- `app.team_deck.build_team_deck(review, base, out, groups, data, cabin_figure, agenda, fuel_slide)`:
  base slides come in `BaseGroup`s with page prefixes; output renamed `Team3_Ara_Sunum_Rev3.8.pptx`.
- `templates/team_base.pptx` regenerated from the team's Rev3.7 deck (27 slides: title, systems,
  CAD section, structures backup; 18 MB, was 1.6 MB).

### Added
- `core.drag` (fuselage, cooling, sponsons, hubs, tails, interference, exhaust; × 1.20 growth),
  `core.layout.section_area_m2`, `common.units.ft2_to_m2`; review.json `drag` block; `tests/test_drag.py`.
- `app.team_edits`: Rev3.8 text edits for the team's slides (sponson fuel, MGW, sources, footers).
- Team deck: section 08 "CAD model and integration" in the agenda, structures backup B8.x, pictures
  that ran under text cards are shrunk, placeholder banners removed.
- CAD document (12 pages, DOCX + PDF in `deliverables/cad`): section 5 sponsons with fuel cells,
  stowed main wheel, trunnion and deployed floats, new sponson drawing (`app.figures_cad_sponson`),
  section 8 fit and blade-clearance checks; row builders moved to `app.cad_tables`.

### Changed
- Deck title and labels Rev3.8; review-response slide answers the 17 Dec feedback; fleet and V_LRC
  texts read from review.json.
- `docs/assumptions.md` headline and §9 rows on Rev3.8; §10 sensitivities still on the Rev3.4 base
  (stated in the file).

## 0.16.0 — 2026-12-19 (instructor feedback: sponson fuel, aft gear, float reserve, fairing, fit table)

### Breaking
- Fuel moves from under the cabin floor to two crash-resistant cells in the sponsons (ADR 0019).
  `FUEL_X_M`, `FUEL_Z_M` and `FUEL_LATERAL_ARM_M` are now derived from `FUEL_TANK_BOX_M`
  (6.65 m, 1.07 m, 1.775 m; were 6.80, 1.04, 0.51).
- Aft-body stations in `FUSELAGE_STATIONS_M` replaced: the 45 deg belly ramp becomes a fairing
  with at most 12.2 deg upsweep (11 stations, was 9).
- Floats sized for MGW plus 25 % reserve buoyancy (`FLOAT_RESERVE_BUOYANCY`).
- Lateral fuel moment is capped by the cross-feed limit `FUEL_IMBALANCE_LIMIT_KG` (100 kg).
- Goldens re-baselined: MGW 9650.40 -> 9676.41 kg, empty 6336.48 -> 6361.02 kg, M2 margin
  25.47 kg (more sponson and fairing wetted area through the AFDD body weight).

### Added
- `core.packaging`: fit table (seats, aisle, baggage, fuel cells, gear bay), usable cell volume,
  stowed main-wheel box, CG shift on fuel burn. `core.layout.belly_upsweep_deg`.
- Deck slides r01 (fuel location vs S-92, AW139, H225), r02 (fit table), r03 (upsweep) and the
  `upsweep` figure; review.json `packaging` block.
- References: AIN2007AW139, DTICAD0818330, NTSBA10148, FAAAC29-2C. `hypothesis` dev dependency.

### Changed
- GA drawing is black and white (instructor feedback); sponsons and cowling drawn.
- Main gear retracts aft into the sponson (drawn stowed position); team3 3D model updated.
- `tests/test_zones.py` zone-area tolerance 2e-4 -> 1e-3: the new stations put more of the
  min(a, b) kink of the skin split inside one panel; the comment says why.

## 0.15.1 — 2026-12-19 (agent rules merged from claude/project-rules, written 2026-12-06)

### Changed
- AGENTS.md is the master rule file from Kwizztonn/Agents (`7569c82`) plus this repository's section;
  CLAUDE.md imports it.

### Added
- Hookify rules in `.claude/` from Kwizztonn/Agents (`70f0dda`): warnings for CLAUDE.md edits, skipped tests and
  `pragma: no cover`, silent failures, force-push/merge without approval.
- `scripts/check_critical_coverage.py`, `scripts/check_test_ratio.py` (verbatim from Kwizztonn/Agents).
- Coverage settings: branch coverage over common, core and io; floor 97.8% (measured); proposed critical
  `legacy_targets` (98% per function, report-only); test-ratio roots. `.gitattributes` (LF for Python) and
  the standard `.gitignore` entries that match no tracked file.
- Baseline 2026-12-06: 79 tests pass; core/common/io 97.86%; 20 of 83 critical-function results below 98%;
  test/source ratio 0.05 (report-only).
- Re-measured 2026-12-19 on this branch after the merge: 127 tests pass (slow included);
  common/core/io 97.87%; 8 of 82 critical functions below 98% (16 line/branch results); test/source
  ratio 0.07 (report-only).

## 0.15.0 — 2026-12-13 (CAD document geometry only, mass pages in the deck)

### Breaking
- CAD CSV headers carry the unit (`x_mm`, `chord_mm`, ...); all CAD numbers are whole millimetres
  with no thousands separator (was `6,850`, read as 6.85 in Turkish).
- `Team3_CAD_Dimensions.docx` drops the mass allocation, structure and zone pages; they are deck
  slides now (`app/deck_slides_m.py`: `m01_mass_allocation`, `m02_mass_zones`, `m03_structure`).

### Added
- Cabin interior drawing and table (`app/figures_cad_cabin.py`): seats, pitch, aisle, doors, crew
  seats, panel, baggage bay, cushion and headrest heights (`SEAT_CUSHION_HEIGHT_M`, `SEAT_BACK_HEIGHT_M`).
- "How to read the numbers" table; wide drawings on landscape pages; every drawing labelled in mm
  with a units line (`figures_cad.mm`, `mm_axes`, `unit_note`).

## 0.14.0 — 2026-12-13 (CAD hand-over document, mass pages)

### Breaking
- `app.figures_layout`: `_outline_side`, `_rotors_side`, `_gear_side` are now public
  `outline_side`, `rotors_side`, `gear_side` (reused by the CAD figures).

### Added
- `python -m rotorcraft.app.cli cad` (also in `all`): `output/cad/Team3_CAD_Dimensions.docx` with
  datum, principal dimensions, fuselage stations, equipment boxes, gear, main and tail rotor, tail
  outlines, renders, mass allocation, structural concept and mass by zone; CSV tables in mm
  (`app/cad_doc.py`, `app/figures_cad.py`, `app/figures_mass_cad.py`, `app/cad_mass.py`).
- `core/zones.py`: skin area per zone, point-mass and lever-rule splits (ADR 0018).
- Constants `CABIN_DOOR_M`, `MASS_ZONES_M`, `STRUCTURE_FRAMES_M`; `common.units.m_to_mm`.
- Tests `tests/test_zones.py` (area, mass and moment conservation, document build).

## 0.13.1 — 2026-12-08 (model checked against the design values)

### Breaking
- `BAGGAGE_BAY_M` (7.85, 9.20, 0.85, 1.10, 1.74) → (7.85, 9.10, 0.85, 1.24, 1.94): the aft floor
  corners sat 15 cm below the tapering tail-cone skin; same 1.47 m³ requirement (box 1.49 m³).

### Added
- `viz/team3/check_model.mjs`: builds the three.js model in Node and compares its mesh dimensions,
  rotor radii, D-value, gear, tail-rotor gaps and housed systems with `output/review.json`;
  slow test `test_three_js_model_matches_the_design_values`, test `test_baggage_bay_fits_inside_the_tail_cone`.

### Fixed
- Render model: sponsons drawn 8 cm too wide (span 3.98 → 3.90 m); tail drive shaft floated 0.2 m
  above the boom (now inside the boom top, then up the fin); MGB block narrowed inside the cowling.
- Raymer tail-dragger rule: range 16-25° confirmed in secondary sources and applied at both CG
  limits (aft CG 21.0° level, 27.7° in the three-point attitude); cited as Ch. 11, section UNVERIFIED.

## 0.13.0 — 2026-12-08 (Team 3 3D model, tail fixes, tail-wheel study, final table)

### Breaking
- `TAIL_LATERAL_OFFSET_M` 0.25 → 0.45 m: the tail-rotor plane sat inside the boom; D-value
  20.093 → 20.099 m, no mass change (ADR 0017).
- Private drawing geometry in `app/figures_layout.py` and `app/figures_dimensions.py` (`_WHEEL_R`,
  `_ENGINE_*`, `_MGB`, `_PANEL_X`, `_PILOT_Y`, the fin and stabiliser literals) moves to
  `common.constants` (`WHEEL_RADIUS_M`, `ENGINE_*_M`, `MGB_BOX_M`, `INSTRUMENT_PANEL_X_M`,
  `PILOT_SEAT_Y_M`, `FIN_OUTLINE_M`, `VENTRAL_FIN_OUTLINE_M`, `HORIZONTAL_TAIL_LE_X_M`,
  `HORIZONTAL_TAIL_Z_M`).
- Stabiliser redrawn from S = 3.0 m², AR 4 (0.87 × 3.46 m at x 14.40 m, was 1.2 × 3.2 m crossing the
  tail disc); fin outline redrawn to the 3.2 m² weight-model area (was 1.9 m²).

### Added
- `core.layout`: `polygon_area_m2`, `fin_area_m2`, `stabiliser_planform_m`, `tail_rotor_gaps_m`.
- `core.gear_options` (tricycle vs taildragger statics) and `review.json` keys `gear_options`,
  `tail_geometry`; ADR 0017.
- `app/geometry_export.py` and CLI step `geometry` (`output/team3_geometry.json`); three.js model
  `viz/team3/team3_model.mjs`; renders `team3_exterior`, `team3_cutaway`, `team3_blade`.
- Slides `z01_model`, `z02_cutaway`, `z03_tail_wheel`, `z04_final_table` (deck 79 → 83 slides).

### Changed
- Systems overview and summary slides show the Team 3 render instead of the kit / old CAD image.

## 0.12.0 — 2026-12-08 (D-value study, cabin aisle, team fuel slide from data)

### Breaking
- `SEAT_COLUMN_Y_M` (−0.93, −0.47, 0.47, 0.93) → (−0.94, −0.48, 0.48, 0.94): aisle 0.50 → 0.52 m
  to meet CS 29.815 (ADR 0016). New constants `SEAT_WIDTH_M`, `SEAT_DEPTH_M`, `MIN_AISLE_WIDTH_M`
  replace the private `_SEAT_W`, `_SEAT_D` in `app/figures_layout.py`.
- `hover_bemt` raises `ConvergenceError` (was SciPy's `ValueError`) when the thrust demand is
  outside the collective range.
- `build_team_deck` takes the review data (`data`) and the cabin figure (`cabin_figure`) and
  refills the team fuel-and-CG slide (table, headline, tank volume, cross-section picture).

### Added
- `principal_dimensions` gains `aisle_width_m` and `seat_row_width_m`; tests for the aisle rule,
  the hover error and the team fuel slide.
- ADR 0016: D = 20.09 m kept after a 20.80/20.88 m study (larger rotor costs 112-196 kg MGW).

### Changed
- WAT hover ceiling runs to the 12,000 kg FPSO deck limit.
- Controls-and-power slide follows the team's 28 V DC starter-generator architecture (was AC
  generators, TRUs and an APU, which contradicted the team's electrical slide).
- Team fuel slide: usable fuel 1,976.9 → 1,976.5 kg and M1 fuel 1,283.3 → 1,282.9 kg (stale
  since Rev3.4); all its values now come from `review.json`.

## 0.11.0 — 2026-12-08 (lean main slides, performance envelope, team deck format)

### Breaking
- `review._power_curve` moves to `core.envelope.power_curve`; its rows gain `lift_drag_e`.
- `app/benchmarks.py`, `charts_mission.fig_benchmark` and slide `s05_benchmarks` are removed
  (the helicopter screen carries the same numbers); the figure key `benchmark` is gone.
- `GRID_MASS_MIN_KG` 7,000 → 6,500 kg so the power grid covers the 0-pax radius-payload point.
- `deck.ORDER`: eight lean main slides replace their dense originals, which move to the backup
  part; the deck has 79 slides (ADR 0015).

### Added
- `core/envelope.py`: radius-payload, WAT hover ceiling vs mass, speed-altitude envelope,
  hover span loading, power curve with equivalent L/D; `review.json` gains `envelope`,
  `power_curve` and `dimensions`.
- `core/layout.principal_dimensions` (overall length checked against the D value).
- `app/charts_perf.py`, `app/figures_dimensions.py`, `app/deck_slides_l.py` (lean slides),
  `app/deck_slides_p.py` (dimensions, span loading, L/D, radius-payload, WAT, V-h).
- `app/team_deck.py` and `cli team`: the team's systems slides in the review format
  (`templates/team_base.pptx`, output `Team3_Ara_Sunum_Rev3.4.pptx`).
- `viz/sunumatik/scripts/three-resolver.mjs` so the kit validator runs (226 checks pass).
- Tests: `tests/test_envelope.py` (slow), `tests/test_team_deck.py`, principal dimensions.

### Fixed
- Tail slide claimed Ø3.38 m has the largest wind margin; Ø3.40 m has more (+0.93 vs
  +0.78 kN) but sits on the 0.30 m tip-gap rule. Title and notes now say so.
- Powerplant slide source cited a non-existent TCDS number; it cites EASA IM.E.010.
- Controls slide cites Johnson (2013) §1.1, §2.2 instead of an UNVERIFIED Leishman section.

## 0.10.0 — 2026-12-08 (charts in Plotly, Sunumatik kit, presenter deck)

### Breaking
- Data charts move to Plotly: `app/figures_mission.py`, `app/figures_rotor.py` and
  `app/figures_rev3.py` are removed, `figures_blade.fig_airfoil_data` and
  `fig_prouty_inertia` move to `app/charts_blade.py`; the registry keys in `figures.FIGURES`
  are unchanged (ADR 0013).
- `deck.ORDER` is reorganised into seven sections and a backup part; the deck has 66 slides
  (ADR 0014).

### Added
- `app/charts.py` (deck palette, `new`, `line`, `save`, `ref_h`, `ref_v`, `note`, `star`) and
  `app/charts_{mission,rotor,ops,rev3,blade}.py`; dependencies `plotly==7.2.0`, `kaleido==1.5.2`.
- `viz/sunumatik/` (Drive Sunumatik three.js rotorcraft kit, unchanged copy) and
  `viz/render/` (headless block renders into `assets/renders/kit_*.png`).
- `app/deck_slides_flow.py` (agenda, section dividers) and `app/deck_slides_s.py` (systems
  overview, cockpit and avionics, controls and electrical power, powerplant installation).

### Changed
- `plotstyle.py` imports the palette from `charts.py` and styles the schematics only.
- The CG chart x range is 6.50-6.90 m; the old chart clipped the M1 take-off point.
- `cli` silences Kaleido's browser log lines.

## 0.9.0 — 2026-12-08 (Rev3.4: swept anhedral tip, systems, open items)

### Breaking
- `RotorDesign.tip` defaults to `DESIGN_TIP` (20° sweep and 20° anhedral from 0.929R); the
  historical Rev2/Rev3 rotors and their goldens pass `tip=None` (straight tip).
- `fuel_audit(sized)` takes the `SizedDesign` (was the fuel-law inputs) to re-close the mission
  at GE's part-power SFC.
- `blade_study` labels: the adopted tip row is "20° sweep + 20° anhedral (adopted)"; the trade
  waterfall gains the step "+ 20° sweep, 20° anhedral tip (Rev3.4)".
- `tests/test_sizing.py::test_golden_rev33_closure` → `test_golden_rev34_closure`.
- Team deck `deliverables/Team3_Ara_Sunum_Rev3.3.pptx` → `Team3_Ara_Sunum_Rev3.4.pptx` (updated in place).

### Changed
- Goldens (design change, tolerances unchanged): MGW 9,650.80 → 9,650.40 kg, empty
  6,336.52 → 6,336.48 kg, M2 margin 25.98 → 26.13 kg, M1 deck mass 9,198.83 → 9,198.64 kg,
  +1 % fuel flow margin 7.31 → 7.47 kg, 8 kg kit margin 17.98 → 18.13 kg (ADR 0012).
- Hover induced power × (1 + 0.02)^-1.5 with the anhedral tip [Sikorsky1987RD]; no
  forward-flight credit. Blade droop of the anhedral tip in `layout.blade_points`.

### Added
- Airfoils "NACA 0012" and "Thin 8 %" in `blade_design.AIRFOILS`; blade study now 13 cases
  (NACA 0012 only, thin 8 % tip from 0.95R, 30° sweep, anhedral only).
- `point_performance.tip_mach_speed_m_s` (V = 0.92 a − ΩR) and the stall-free load factor at
  V_LRC (review `point.turn_vlrc`, `point.tip_mach_speed_kt`).
- `dynamics_review` regressive/progressive lag whirl frequencies (ground resonance) [Seddon2011].
- `fleet.ctm_maintenance_usd_per_fh` (CTM cost model) and review `maintenance_usd_1994_per_fh`.
- `core/ditching.py` float sizing; review `ditching`; figures `hydraulics`, `ditching`;
  slides `h01_hydraulics`, `h02_ditching` (`app/deck_slides_g.py`); compliance ditching row.
- Fuel audit sensitivity `flow_ge_part_power`; fuel slides show the re-closed GE case.
- ADR 0012.

## 0.8.0 — 2026-12-08 (point performance, weight benchmark)

### Added
- `core/point_performance.py`: climb rate, autorotative descent, V_max, HOGE and service
  ceilings, 1.15 g stall-free speed at MGW, ISA+15 (ADR 0011); constants
  `SERVICE_CEILING_CLIMB_M_S`, `CEILING_SEARCH_TOP_M`, `CEILING_TOLERANCE_M`,
  `TURN_LOAD_FACTOR`.
- Review key `point`, figure `point`, slide `g02_point` ("Performance · Point") after OEI.
- Weight slide: empty/MGW against H175 and S-92A.

### Changed
- `docs/assumptions.md` §9 point-performance rows use the module values; role-table coverage note.
  Sizing and goldens unchanged.

## 0.7.2 — 2026-12-08 (tail bumper, performance book check)

### Changed
- Tail-rotor hub z 3.00 → 3.10 m; tail bumper at the ventral-fin heel (`TAIL_BUMPER_X_M`,
  `TAIL_BUMPER_Z_M`) is the first contact at 8.3°; the tail-rotor disc touches at 8.9°
  (ADR 0010). `layout.tail_down_angle_deg` now takes the body stations and the bumper.
  Sizing and goldens unchanged.

### Added
- `layout.tail_rotor_strike_angle_deg` (lower tangent to the disc); review
  `clearance.tail_rotor_strike_deg`; bumper on the layout figure; rigid-gear statement on the
  clearance slide.
- Performance cross-check table in `docs/assumptions.md` §9 (Seddon Ch. 7, Johnson Ch. 7,
  Prouty Ch. 2-3, Leishman Ch. 5-6); ADR 0010.

## 0.7.1 — 2026-12-07 (Rev3.3 layout, book cross-check)

### Changed
- Tail-rotor hub z 2.68 → 3.00 m (`TAIL_HUB_HEIGHT_M`): tail-down angle 6.4° → 8.4°,
  Prouty's 8° flare guidance (ADR 0009). Sizing and goldens unchanged.

### Added
- `layout.tail_down_angle_deg`, `MIN_TAIL_DOWN_ANGLE_DEG`; review `clearance.tail_down_deg`.
- Book cross-check table in `docs/assumptions.md` §9 (Johnson Ch. 8, Leishman Ch. 5,
  Prouty Ch. 10); ADR 0009.

## 0.7.0 — 2026-12-07 (Rev3.3, sizing frozen)

### Changed (breaking)
- Power lapse from the Systems lecture law, `engine.power_lapse(altitude_m)`
  [UUM527E-Systems, p. 9]; `Powerplant.hot_day_factor`, `Powerplant.cruise_lapse`,
  `HOT_DAY_FACTOR`, `CRUISE_LAPSE_FACTOR` and `LAPSE_REFERENCE_ALTITUDE_M` removed (ADR 0008).
- Tip masses removed with the struck §2.5 droop: `MR_TIP_MASS_KG`, `MR_TIP_MASS_STATION`,
  `RotorDesign.tip_mass_kg`, `AirframeInputs.tip_mass_kg`, the `tip_masses` AFDD item;
  `dynamics.blade_mass_moments(blade_mass_kg, radius_m, hinge_offset)`.
- `oei.droop_history`, `oei.required_inertia_kg_m2` and `ROTOR_DROOP_LIMIT` removed; the review
  drops `oei.droop*`, `oei.required_inertia`, `dynamics.tip_mass_kg`, `mass.tip_masses_kg`.
  `CAT_A_NR_FLOOR` (0.90) marks the CAT A landing figure.

### Changed
- Rev3.3 baseline: MGW 9,650.8 kg, empty 6,336.5 kg (goldens updated, ADR 0008).
- Deck: §2.5 slides (rotor inertia/droop, fan plot) removed; compliance shows §2.5 as out of
  scope; engine, waterfall, summary and notes use the lecture lapse.

### Added
- `docs/assumptions.md`: assumption register by course role with sources and sensitivities.
- ADR 0008; `UUM527E-Systems` in `docs/references.bib`.

## 0.6.0 — 2026-12-07 (Rev3.2)

### Changed (breaking)
- `AircraftModel.hub_height_m` (default `MR_HUB_HEIGHT_M` = 4.55 m, ADR 0007); a hub below
  the Rev3.1 4.05 m raises `ModelInputError`. The mass-review variant `x_hub_mast` reads it
  (`_ROTOR_TO_HUB_M` removed). `AirframeInputs.mast_extension_m` adds the mast-extension item
  to the drive group.
- `dynamics.rigid_modes(hinge_offset, radius_m, blade)` takes the blade model
  (nu^2 = 1 + e R S_beta / I_b) instead of assuming a uniform blade.

### Fixed
- Profile power integrates section drag times U_T, so it carries the work against the rotor
  H-force, (1 + 3 mu^2) [Leishman2006, Ch. 5]; cruise power rises at V_LRC.
- AFDD blade-weight input uses the mean chord from root cutout to tip [Johnson2012NDARC, §11-2],
  not blade area over R.
- OEI slide: one engine on 30-s power hovers at both FPSO masses (the sign was inverted).
- Team-budget mass fractions divide by the team empty mass; AFDD error bands for drive shafts
  and rotor brake (NDARC Tables 19-21).
- Lecture RTM322 fuel law divides its slope by the installation loss like the NDARC law.
- Slide wording: CG position against the mast, compliance claims, mission deck margin, GE
  part-power SFC gap stated as open, SR plot shows SR_max, PSFC point labels.

### Added
- `core.layout.blade_clearance`, `mast_extension_kg`, `mast_extension_drag_m2`;
  `rotor_review.clearance_review` (Rev3.1 vs Rev3.2 and a hub scan); calm hover in the
  flapping sweep; clearance figure and slide; waterfall step "hub +0.50 m".
- ADR 0007.
- `deliverables/Team3_Ara_Sunum_Rev3.2.pptx`: the team's 57-slide deck updated in place to
  Rev3.2 (58 slides, clearance slide 35); shorter titles on slides that wrapped.

## 0.5.0 — 2026-12-01 (Rev3.1)

### Changed (breaking)
- Empty mass from the AFDD build-up (`core.airframe_weights`, `core.layout`, ADR 0004);
  `Design.mass_budget` selects `"afdd"` (default) or `"team"` (Rev3 budget). `mass.TEAM_GROUPS`
  replaces the private `_BASE_GROUPS`; the review's mass block moves to `core.mass_review`.
- One blade model for hub stiffness, rotor inertia and Lock number
  (`dynamics.blade_mass_moments`); `rotor.blade_flap_inertia` removed;
  `hub_stiffness_nm_rad` takes the first mass moment; `RotorDesign.tip_mass_kg` (7 kg per
  blade at 0.96R for the RFP 1-s droop). AFDD rotor weights use the mean geometric chord.
- Fuel law from the CT7 family's MCP fuel flow with the NDARC RPTEM shape (ADR 0006); the
  Rev3 law is `TEAM_FUEL_FLOW_*`. Power grid to 170 kt; a V_LRC above the grid raises
  `SizingError` instead of flying the grid limit.
- `RotorDesign.airfoils` (UH-60A SC1095 / SC1094 R8 layout with Bousman data, default) and
  `RotorDesign.tip` (sweep, anhedral); `section_polar` takes per-station `Sections`
  (ADR 0005). `RotorDesign.radial_stations` / `azimuth_stations` replace the
  `blade_mesh` arguments.
- `review.py` split: `core.rotor_review` (flapping, yaw, OEI, dynamics); `drive_scenario`
  replaced by `team_scenario`.

### Added
- `core.blade_study` (stepwise airfoil / planform / tip comparison, mesh convergence, azimuth
  trace), `core.reference_rotors` (Prouty App. A data cards), `units.m2_to_ft2`.
- Slides: AFDD inputs, blade inputs and Team 3 comparison, tip-family sources, blade check,
  reference rotors; drawings: inboard profile and plan, cabin section, exploded view with
  AFDD labels; engine-bay render on the powerplant slide.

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
