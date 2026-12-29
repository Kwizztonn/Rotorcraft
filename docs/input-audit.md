# Input audit — Rev. 3.9 (29 December 2026)

One pass over every fixed input of the calculation, to find values that nobody had questioned (ADR 0033, first done for Rev. 3.8). An input is
listed here when `src/rotorcraft/core` uses it and `common/constants.py` gives no source from `docs/references.bib` for
it. Inputs with a source are in `docs/assumptions.md`. `tests/test_input_audit.py` fails when a new input has neither.

The effect of the uncertain inputs is calculated, not guessed: `scripts/input_audit.py` sizes the complete aircraft again
with one input at a time at an adverse value (`assets/input_audit.json`).

## Result

Rev. 3.9 uses the 5 % download and the drawn heights that this audit found (ADR 0034). The more honest hover power leaves
only 17 kW (0.8 %) of the OEI hover margin, so **8 of the 20 changed inputs now break that requirement on their own**. In
Rev. 3.8 there were 3 of 21, because the low download hid 51 kW. The fuel flow is the only input that also costs a passenger.

The yaw margin is the smallest one in calm air and in winds of 17.5 and 35 kt. A very light side wind (below 1 kt) is the worst
case of the full sweep: there the design has 8 %, and the change of side area and yaw volume does not alter it.

| Input at an adverse value | Take-off mass | Mission 2, 10 passengers | OEI hover margin, mission 1 | Yaw margin |
|---|---|---|---|---|
| Design | 9,613.9 kg | +64 kg | +17 kW | 15 % |
| **Hover induced factor +5 %** | 0 | +64 kg | **−68 kW** | 11 % |
| **Hover download 7 % (design 5 %)** | +0.2 kg | +64 kg | **−34 kW** | 13 % |
| **Driveline efficiency 0.95 (design 0.97)** | +18 kg | +55 kg | **−30 kW** | 15 % |
| **Profile drag C_D0 +10 %** | +25 kg | +52 kg | **−26 kW** | 13 % |
| **Fuel flow × 1.112 (GE part power)** | +167 kg | **−6 kg, so 9 passengers** | **−18 kW** | 13 % |
| **Empty mass +100 kg** | +120 kg | +61 kg | **−17 kW** | 14 % |
| **Fixed systems at the top of the NDARC range** | +119 kg | +61 kg | **−17 kW** | 14 % |
| **Tail-rotor figure of merit 0.63 (design 0.70)** | +8 kg | +60 kg | **−5 kW** | 15 % |
| Accessories 60 kW (design 45 kW) | +9 kg | +60 kg | +0.1 kW | 15 % |
| Profile drag C_D2 +10 % | +7 kg | +61 kg | +7 kW | 15 % |
| Drag area +10 % | +31 kg | +45 kg | +11 kW | 15 % |
| Vertical tail +50 % | +17 kg | +63 kg | +12 kW | 15 % |
| Tail-rotor C_D0 +50 % | +2 kg | +63 kg | +13 kW | 15 % |
| Forward induced factor +5 % | +12 kg | +61 kg | +15 kW | 12 % |
| Tank design capacity +10 % | +4 kg | +64 kg | +16 kW | 15 % |
| Climb power factor +10 % | +1 kg | +64 kg | +17 kW | 15 % |
| Inflow skew 0.88 (design 0.46) | 0 | +64 kg | +17 kW | 15 % |
| Side area × 2 and yaw volume × 3 | 0 | +64 kg | +17 kW | 13 % |
| Tail-rotor effectiveness 0.70 (design 0.75) | 0 | +64 kg | +17 kW | 8 % |
| Mast tilt 3° (design 4.5°) | 0 | +64 kg | +17 kW | 15 % |

The rating of 30 s after an engine failure is the one of the Brief. The errors can come together, and
then their effects add up. The OEI hover margin is therefore the weak point of the design. More margin needs less approach
mass, a larger rotor or a higher 30 s rating. The take-off mass never moves by more than 1.7 %. The fuel-flow row is 9,781 kg here and 9,774 kg in the
group report, because here the fuel pipes also grow with the flow.

## Findings

One error was corrected in Rev. 3.8: the runway take-off distance (see *Numbers inside the modules*). Findings 1 and 2
are applied in Rev. 3.9 (ADR 0034). The others are open.

| # | Finding | Effect | Action |
|---|---|---|---|
| 1 | **Hover download 3 % was low.** Strips of the drawn plan area under the wake give 4.7 to 5.0 %, up to 7.1 % with a pessimistic drag coefficient [Prouty1990, Ch. 4; Leishman2006, §6.6.2]. The example of Prouty has 4.2 % | Hover power about +27 kW per 1 %; requirement met at 5 %, not at 7 % | **Applied: 5 %** |
| 2 | **Heights of the mass groups were about 0.2 m too low** against the drawing (rotor 3.72 m, hub at 4.55 m) | CG height 2.01 → 2.20 m at take-off; overturn angle 57 → 59° (limit 63°); flapping 6.1 → 6.3° (stop 10°) | **Applied: heights from the drawing** |
| 3 | **Fore-and-aft CG is uncertain** by −13 to +117 mm, because the mass of the skin is not distributed in detail | At +117 mm the light CG is 54 mm behind the mast; nose-wheel load still 20 % | Mass picture with structural parts |
| 4 | **Side area 9.0 m² and yaw volume 20.2 m³ are low** for a body of 17 m | Yaw margin 15 → 13 % with 2 × and 3 × the values; the worst case, a light side wind, stays at 8 % | Take them from the drawn side view |
| 5 | **Stabiliser 3.0 m²** is at the top of the range of fixed stabilisers (table below) | None | Keep 3.0 m²; ADR 0032 |
| 6 | **Tail-rotor limit C_T/σ 0.12** has no source | It scales the yaw margin directly: 0.111 would leave none in a light side wind, 0.104 none in calm air | Get data of a real tail rotor |
| 7 | **Mast bending** was not checked. By hand: tube 200 × 12 mm at the 10° stop 132 MPa bending and 183 MPa shear, 343 MPa equivalent, 515 MPa with the factor 1.5 | A high-strength steel carries it; no cited strength, no fatigue | Stress check with the real mast |

## Stabiliser against other helicopters

Tail volume = area × distance from hub to quarter chord / (disc area × rotor radius).

| Helicopter | Area m² | Area / disc | Tail volume | Type | Source |
|---|---|---|---|---|---|
| AH-1G | 1.37 | 0.97 % | 0.007 | moves with the stick; also a wing | [Heffley1979] |
| CH-53D | 3.71 | 0.97 % | 0.012 | fixed | [Heffley1979] |
| BO 105 C | 0.81 | 1.07 % | 0.010 | fixed | [Heffley1979] |
| UH-1H | 2.03 | 1.21 % | 0.010 | moves with the stick | [Heffley1979] |
| OH-6A | 0.68 | 1.34 % | 0.015 | fixed | [Heffley1979] |
| UH-60A | 4.18 | 1.99 % | 0.022 | turns automatically | [Hilbert1984] |
| **Design, 3.0 m²** | 3.00 | 1.42 % | 0.013 | fixed | |
| Study, 5.0 m² | 5.00 | 2.37 % | 0.022 | fixed | ADR 0032 |

A statistical trend gives 2.2 m² at our mass (S = 0.0021 W^0.758) [RandKhromov2004, read in the thesis of Teles].

## Every input without a source

"Checked by" names the calculation or test that would show a wrong value.

### Exact or standard values
`G_M_S2`, `R_AIR_J_KG_K`, `GAMMA_AIR`, `T0_ISA_K`, `P0_ISA_PA`, `LAPSE_ISA_K_M`, `KNOT_M_S`, `HOUR_S`: definitions of the
ISA and of units. `FUEL_DENSITY_KG_L`: inside the usual 0.775 to 0.840 kg/L of Jet A-1. `STEEL_DENSITY_KG_M3`,
`FRAME_MODULUS_PA`, `FRAME_POISSON_RATIO`, `FRAME_DENSITY_KG_M3`, `NITROGEN_Z_BOTTLE`: handbook values. **Good.**

### Engine
| Input | Checked by | Verdict |
|---|---|---|
| `ENGINE_COUNT` | The Brief asks for a safe flight after an engine failure; engine options in ADR 0023 | Good |
| `LAPSE_K_T2`, `LAPSE_K_H`, `LAPSE_K_H2` | Same lecture formula as `LAPSE_K_T` | Good up to 2 km; ceilings above are only indicative |
| `CT7_8A6_DRY_MASS_KG`, `CT7_8A6_MCP_OUTPUT_RPM` | EASA type certificate | Good |
| `FUEL_FLOW_SLOPE_KG_KWH` | S-92A fleet fuel flow, lecture law, GE part power (`core/fuel_audit.py`) | **Largest risk**, see Result |
| `TEAM_FUEL_FLOW_INTERCEPT_KG_H`, `TEAM_FUEL_FLOW_SLOPE_KG_KWH`, `LECTURE_RTM322_SFC_POINTS` | Used for comparison only | No effect |

### Main rotor
| Input | Checked by | Verdict |
|---|---|---|
| `MR_BLADES`, `MR_RADIUS_M`, `MR_RPM`, `MR_EQUIVALENT_CHORD_M` | Rotor sweeps, solidity, blade loading and tip Mach number inside the book ranges | Good |
| `MR_TWIST_DEG`, `MR_TAPER_RATIO`, `MR_TAPER_START`, `MR_ROOT_CUT` | Blade sweep (ADR 0003); a twist of −18° is outside the usual −5 to −16° [Prouty1990, Ch. 1], chosen for hover | Good |
| `MR_HUB_STATION_M`, `MR_HUB_HEIGHT_M`, `FLAPPING_STOP_DEG`, `MR_HINGE_OFFSET_M`, `MR_MAST_TILT_DEG` | Flapping trim, gap of blade and body, CG range | Good |
| `MAST_OUTER_DIAMETER_M`, `MAST_WALL_M` | Mass and drag of the mast; hand calculation above | Finding 7 |
| `REV31_HUB_HEIGHT_M`, `REV2_TAPER_RATIO`, `REV2_TWIST_DEG` | Older design, comparison only | No effect |

### Aerodynamic factors
| Input | Checked by | Verdict |
|---|---|---|
| `MR_HOVER_INDUCED_FACTOR` | Total factor 1.075 with tip loss; books give about 1.15 | **Optimistic**, see Result |
| `MR_FORWARD_INDUCED_FACTOR` | 1.15 to 1.25 [Leishman2006, §5.4] | Good |
| `MR_CD0`, `MR_CD2` | Closed-form power within 6 to 7 %, on the safe side | Good |
| `MR_WAKE_SKEW` | Drees value 0.88 changes nothing | Good |
| `DOWNLOAD_FRACTION`, `DOWNLOAD_DECAY_SPEED_M_S` | Strip method, 4.7 to 5.0 % | Good since Rev. 3.9 |
| `REARWARD_DRAG_RATIO`, `SIDE_AREA_M2`, `YAW_MOMENT_VOLUME_M3`, `SIDE_FORCE_HEIGHT_M` | Hover in wind up to 35 kt | Finding 4 |
| `DRIVELINE_EFFICIENCY`, `ACCESSORY_POWER_KW` | Rotor power over installed power 0.861; Johnson gives 0.84 to 0.87 | Good |
| `CLIMB_POWER_FACTOR` | Climb efficiency 0.89; Prouty gives 0.91 | Good, safe side |
| `FUSELAGE_YAW_SLOPE_PER_RAD` | Chart of Prouty, source given with the pitch slope | Good |

### Tail rotor
| Input | Checked by | Verdict |
|---|---|---|
| `TAIL_ARM_M`, `TAIL_DIAMETER_M`, `TAIL_BLADES`, `TAIL_RPM`, `TAIL_CHORD_M`, `MIN_TIP_GAP_M`, `TAIL_LATERAL_OFFSET_M` | Yaw sweep, gap to rotor and boom; diameter 5 % below the trend of Prouty | Good |
| `TAIL_FIGURE_OF_MERIT`, `TAIL_REFERENCE_RADIUS_M`, `TAIL_PROFILE_CD0` | Share of hover power 10.4 %; Seddon gives 10 to 15 % | Good, low edge |
| `TAIL_WIND_EFFECTIVENESS` | 0.70 leaves 8 % margin | Good |
| `TAIL_CT_SIGMA_LIMIT` | Not checked by any calculation | Finding 6 |
| `ENGINE_Z_M` | Height of the engine axis in the drawing, also the engine mass height since Rev3.9 (ADR 0034); ±0.1 m moves the CG by 7 mm | Good |
| `TAIL_HUB_HEIGHT_M`, `TAIL_BUMPER_X_M`, `TAIL_BUMPER_Z_M` | Ground angle 8.3°, at least 8° [Prouty1990, Ch. 10] | Good, rigid gear |
| `TAIL_SHAFT_RADIUS_M`, `TAIL_SHAFT_DEPTH_M`, `TAIL_SHAFT_MIN_GAP_M`, `TAIL_SHAFT_START_M`, `TAIL_GEARBOX_FORWARD_M` | Shaft stays inside the boom; no torsion or critical speed | Layout only |
| `REV2_TAIL_DIAMETER_M`, `REV2_TAIL_INCREMENT_KG` | Older design | No effect |
| `TAIL_THRUST_SEED_N` | Start value of an iteration | No effect |

### Mass and balance
| Input | Checked by | Verdict |
|---|---|---|
| `CREW_STATION_X_M`, `CREW_STATION_Z_M`, `SEAT_ROW_X_M`, `SEAT_COLUMN_Y_M`, `SEAT_WIDTH_M`, `SEAT_Z_M`, `BAGGAGE_X_M`, `BAGGAGE_Z_M`, `BAGGAGE_Y_ARM_M` | Drawing, aisle of CS 29.815, CG range | Good |
| `FUEL_X_M`, `FUEL_LATERAL_ARM_M`, `FUEL_Z_M` | Centre of the drawn fuel cell | Good |
| `DEFAULT_CG_X_M`, `DEFAULT_CG_Z_M` | Power calculation only; inside the loaded CG range 6.516 to 6.686 m | Good |
| `FUEL_IMBALANCE_LIMIT_KG` | Side CG and roll trim | Requirement for the fuel system |
| `GEAR_MASS_FRACTION`, `SIXTH_BLADE_INCREMENT_KG`, `TAIL_INCREMENT_KG` | Older mass budget; the design uses the AFDD equations | No effect on the take-off mass; stations see findings 2 and 3 |
| `TANK_DESIGN_CAPACITY_L`, `FUEL_TANK_COUNT`, `FUEL_CELL_USABLE_FRACTION` | Needs 2,359 L, the cells hold 2,404 L | Good, 2 % spare |

### Landing gear
| Input | Checked by | Verdict |
|---|---|---|
| `MAIN_GEAR_X_M`, `WHEELBASE_M`, `MAIN_GEAR_TRACK_M`, `LANDING_GEAR_COUNT` | Load on the nose wheel, overturn angle, tail strike | Good |
| `MAIN_GEAR_STROKE_M` | Drop check, load factor 1.43 | Good |
| `WHEEL_RADIUS_M`, `MAIN_GEAR_STRUT_RADIUS_M`, `MAIN_GEAR_TRUNNION_Z_M`, `NOSE_GEAR_TRUNNION_Z_M` | Fit of the retracted gear; 37 kN static on a 0.60 m wheel, no tyre selected | Layout only |
| `MAX_STATIC_PITCH_DEG` | Tail-wheel study only | No effect |

### Body, cabin, sponsons, floats and door
| Input | Checked by | Verdict |
|---|---|---|
| `FUSELAGE_STATIONS_M`, `BODY_BLEND_M`, `SECTION_CORNER_RATIO`, `COWLING_BOX_M`, `COWLING_SKIN_X_M`, `COWLING_SECTION_POWER`, `MGB_BOX_M` | Wetted and frontal area, blade gap, parts inside the skin | Good |
| `CABIN_X_M`, `CABIN_WIDTH_M`, `CABIN_HEIGHT_M`, `CABIN_FLOOR_Z_M`, `CABIN_FLOOR_DEPTH_M` | Seats, aisle and doors | Good |
| `SPONSON_BOX_M`, `SPONSON_SKIN_X_M`, `FUEL_TANK_BOX_M`, `FUEL_CELL_CORNER_RADIUS_M`, `FUEL_CELL_NOSE_TAPER` | Fuel volume and fit | Good |
| `BAGGAGE_BAY_M`, `BAG_VOLUME_M3`, `BAG_PACKING_FACTOR` | 16 bags fit | Good |
| `FLOAT_PRESSURE_PA`, `FLOAT_GAS_COLD_K`, `FLOAT_BOTTLE_X_M`, `FLOAT_BOTTLE_Y_M`, `FLOAT_BOTTLE_Z_M`, `FLOAT_BOTTLE_GAS_FRACTION`, `FLOAT_BOTTLE_WHEEL_GAP_M`, `NOSE_FLOAT_X_M`, `SPONSON_FLOAT_X_M` | Buoyancy with 25 % reserve, bay filled to 2 % | Tight; needs a supplier |
| `CABIN_DOOR_M`, `STRUCTURE_FRAMES_M`, `DOOR_EDGE_FRAME_X_M`, `DOOR_HEAD_GAP_M`, `DOOR_HEADER_Y_M`, `DOOR_FRAME_LEG_Y_M`, `MGB_MOUNT_Y_M`, `F4_ROOF_BEAM_Z_M`, `DOOR_AFT_BODY_KG`, `DOOR_AFT_BODY_X_M`, `DOOR_MEMBERS_MM` | Stress check of the door frame, smallest margin 0.08 | Good for static loads |

### Tail surfaces
| Input | Checked by | Verdict |
|---|---|---|
| `HORIZONTAL_TAIL_AREA_M2`, `HORIZONTAL_TAIL_ASPECT`, `HORIZONTAL_TAIL_LE_X_M`, `HORIZONTAL_TAIL_Z_M` | Static stability (ADR 0031), other helicopters | Finding 5 |
| `VERTICAL_TAIL_AREA_M2`, `VERTICAL_TAIL_ASPECT`, `FIN_OUTLINE_M`, `VENTRAL_FIN_OUTLINE_M` | Yaw stability 72 to 328 kN m/rad; no fleet comparison | Good |

### Numerical settings
`RADIAL_STATIONS`, `AZIMUTH_STATIONS`: half or twice the grid changes the results by less than 0.02 % (ADR 0005).
`CEILING_SEARCH_TOP_M`, `CEILING_TOLERANCE_M`, `GRID_MASS_MIN_KG`, `GRID_MASS_MAX_KG`, `GRID_MASS_STEP_KG`,
`GRID_SPEED_MIN_KT`, `GRID_SPEED_MAX_KT`, `GRID_SPEED_STEP_KT`, `VBE_SEARCH_KT`, `VBR_SEARCH_MIN_KT`, `SEGMENT_ITERATIONS`:
search limits and steps. `VBR_RESERVE_CAP_KT`: the reserve is flown at 145.0 kt instead of the best 147.5 kt; the specific range is
flat there. `REV2_CRUISE_CAP_KT`: comparison speed of 135 kt. **Good.**

## Numbers inside the modules

Some team choices are written in a module and not in `common/constants.py`. They were changed one at a time as well.

| Where | Numbers | Check |
|---|---|---|
| `core/mass.py` | Stations and heights of the mass groups | Heights from the drawing; stations see finding 3 |
| `core/oei.py`, `LandingProfile` | 24 m/s, sink 1.8 m/s, 9 s to slow down, 3 s flare, touchdown at 0.75 m/s | Speed 20 to 28 m/s, sink 2.5 m/s, 6 to 12 s, flare 2 to 4 s, touchdown at 0.5 m/s: lowest rotor speed 92.5 to 95.1 % with the Brief rating (limit 90 %) and 81.9 to 86.0 % with the certificate rating, which fails in the design as well |
| `core/cat_a_takeoff.py` | Accelerations, climb rates, speeds and heights of the two procedures | Twelve changes. With the Brief rating every take-off meets the rules. Only a runway TDP at 6 m is too low: the certificate rating then needs so much speed that the aircraft cannot slow down again |
| `core/weights.py`, `core/cost.py` | AFDD and NDARC coefficients | Sourced |
| `core/blade_design.py` | Airfoil data | Sourced; the 8 % section is an estimate |
| `core/rotor.py` | Surrogate airfoil of Rev2 | Not used by the design, which has the airfoil layout of ADR 0005 |
| Solvers, `body_flow.py` | Start values, tolerances, grids | No effect on the design |

**Error found here: take-off distance.** The runway take-off distance was 875 m, but 206 to 289 m after small changes of
the procedure. The code asked for a positive climb rate up to the end of the path. While the aircraft speeds up at 104 m,
its climb rate falls to −0.07 m/s for 0.5 s, and the distance was counted to that point. 14 CFR 29.61(a) asks that the
height and the speed *hold* and that a positive climb rate is *established*. In Rev. 3.8 the distance was **221 m** with
the Brief rating and **287 m** with the certificate rating (before: 1,039 m); in Rev. 3.9 it is 226 m and 288 m. Fixed in `cat_a_takeoff.takeoff_distance_m`.

## Not covered

- Inputs with a source: the value was compared with the source in earlier rounds (`docs/chapter_audit.md`), not again here.
- The AFDD fixed weights are the middle of the NDARC ranges; the real equipment is not selected.
- Two or more errors at the same time, except the sum above.
- Dynamics: ground resonance, vibration, flutter, handling qualities.
