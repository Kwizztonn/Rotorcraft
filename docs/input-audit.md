# Input audit — Rev. 4.0 (30 December 2026)

One pass over every fixed input of the calculation, to find values that nobody had questioned (ADR 0033, first done for Rev. 3.8,
repeated for Rev. 3.9 and Rev. 4.0). An input is
listed here when `src/rotorcraft/core` uses it and `common/constants.py` gives no source from `docs/references.bib` for
it. Inputs with a source are in `docs/assumptions.md`. `tests/test_input_audit.py` fails when a new input has neither.

The effect of the uncertain inputs is calculated, not guessed: `scripts/input_audit.py` sizes the complete aircraft again
with one input at a time at an adverse value (`assets/input_audit.json`).

## Result

Rev. 4.0 has the wider engine cowling, 244 rpm and the stabiliser of 4.0 m² (ADR 0037). The OEI hover margin of mission 1 is
13.5 kW (0.6 %), so **9 of the 20 changed inputs break that requirement on their own**. In Rev. 3.9 there were 8 (margin 17 kW)
and in Rev. 3.8 3 of 21, because the low download hid 51 kW. The new one is the accessory power of 60 kW, which misses by 3 kW.
The fuel flow is the only input that also costs a passenger.

The yaw margin is the smallest one in calm air and in winds of 17.5 and 35 kt. A very light side wind (below 1 kt) is the worst
case of the full sweep: there the design has 6 %, and the change of side area and yaw volume does not alter it.

| Input at an adverse value | Take-off mass | Mission 2, 10 passengers | OEI hover margin, mission 1 | Yaw margin |
|---|---|---|---|---|
| Design | 9,669.5 kg | +59 kg | +14 kW | 13 % |
| **Hover induced factor +5 %** | 0 | +59 kg | **−72 kW** | 9 % |
| **Hover download 7 % (design 5 %)** | +0.2 kg | +59 kg | **−39 kW** | 11 % |
| **Driveline efficiency 0.95 (design 0.97)** | +18 kg | +50 kg | **−33 kW** | 13 % |
| **Profile drag C_D0 +10 %** | +24 kg | +47 kg | **−27 kW** | 11 % |
| **Fuel flow × 1.112 (GE part power)** | +168 kg | **−11 kg, so 9 passengers** | **−21 kW** | 11 % |
| **Empty mass +100 kg** | +120 kg | +56 kg | **−21 kW** | 12 % |
| **Fixed systems at the top of the NDARC range** | +120 kg | +56 kg | **−21 kW** | 12 % |
| **Tail-rotor figure of merit 0.63 (design 0.70)** | +8 kg | +55 kg | **−9 kW** | 13 % |
| **Accessories 60 kW (design 45 kW)** | +9 kg | +55 kg | **−3 kW** | 13 % |
| Profile drag C_D2 +10 % | +7 kg | +56 kg | +4 kW | 13 % |
| Drag area +10 % | +32 kg | +39 kg | +8 kW | 13 % |
| Vertical tail +50 % | +17 kg | +58 kg | +9 kW | 13 % |
| Tail-rotor C_D0 +50 % | +2 kg | +58 kg | +9 kW | 13 % |
| Forward induced factor +5 % | +12 kg | +55 kg | +11 kW | 10 % |
| Tank design capacity +10 % | +4 kg | +59 kg | +12 kW | 13 % |
| Climb power factor +10 % | +1 kg | +59 kg | +13 kW | 13 % |
| Inflow skew 0.88 (design 0.46) | 0 | +59 kg | +14 kW | 13 % |
| Side area × 2 and yaw volume × 3 | 0 | +59 kg | +14 kW | 12 % |
| Tail-rotor effectiveness 0.70 (design 0.75) | 0 | +59 kg | +14 kW | 6 % |
| Mast tilt 3° (design 4.5°) | 0 | +59 kg | +14 kW | 13 % |

The rating of 30 s after an engine failure is the one of the Brief. The errors can come together, and
then their effects add up. The OEI hover margin is therefore the weak point of the design. More margin needs less approach
mass, a larger rotor or a higher 30 s rating. The take-off mass never moves by more than 1.7 %. The fuel-flow row is 9,837 kg here and 9,830 kg in the
group report, because here the fuel pipes also grow with the flow.

## Findings

One error was corrected in Rev. 3.8: the runway take-off distance (see *Numbers inside the modules*). Findings 1 and 2
are applied in Rev. 3.9 (ADR 0034), findings 5 and 8 in Rev. 4.0 (ADR 0037). The others are open.

| # | Finding | Effect | Action |
|---|---|---|---|
| 1 | **Hover download 3 % was low.** Strips of the drawn plan area under the wake give 4.7 to 5.0 %, up to 7.1 % with a pessimistic drag coefficient [Prouty1990, Ch. 4; Leishman2006, §6.6.2]. The example of Prouty has 4.2 % | Hover power about +26 kW per 1 % at the M1 approach mass; requirement met at 5 %, not at 7 % | **Applied: 5 %** |
| 2 | **Heights of the mass groups were about 0.2 m too low** against the drawing (rotor 3.72 m, hub at 4.55 m) | CG height 2.01 → 2.20 m at take-off; overturn angle 57 → 59° (limit 63°); flapping 6.1 → 6.3° (stop 10°), values of Rev. 3.9 | **Applied: heights from the drawing** |
| 3 | **Fore-and-aft CG is uncertain**, because the mass of the skin is not distributed in detail. With the shell mass spread over the skin area (`app/cad_mass.zone_masses`) it lies 87 mm further aft (Design B 99 mm). The first version of this table gave a band of −13 to +117 mm; no stored calculation supports it, so it is withdrawn | At +87 mm the light CG is 44 mm behind the mast | Mass picture with structural parts |
| 4 | **Side area 9.0 m² and yaw volume 20.2 m³ are low** for a body of 17 m | Yaw margin 13 → 12 % with 2 × and 3 × the values; the worst case, a light side wind, stays at 6 % | Take them from the drawn side view |
| 5 | **Stabiliser 3.0 m²** left a pitch moment that grows with the angle of attack, up to 80 kN m/rad with the CG at the rear | With 4.0 m² it is at most 44 kN m/rad, for 13 kg of tail mass. The area is above that of the other fixed stabilisers and below that of the UH-60A (table below) | **Applied: 4.0 m²** (ADR 0037) |
| 6 | **Tail-rotor limit C_T/σ 0.12 and fin factor 0.75** had no source | Tail Rotor Design Guide [WiesnerKohler1974]: at σ 0.20 and 20 kt an isolated rotor stalls at 0.12 for a section C_l,max of 0.9 and at 0.16 for 1.2 (Fig. 14-3); the fin leaves 78 to 82 % of the thrust in calm air and 66 to 70 % in the worst wind (Fig. 8-1). With 10 % thrust margin the section must reach a C_l,max of about 1.05. A limit of 0.113 would leave no yaw margin in a light side wind, 0.106 none in calm air | **Source found; values kept** (`tests/test_tail_rotor_limit.py`) |
| 7 | **Mast bending** was not checked. By hand: tube 200 × 12 mm at the 10° stop 126 MPa bending and 183 MPa shear, 342 MPa equivalent, 513 MPa with the factor 1.5 | A high-strength steel carries it; no cited strength, no fatigue | Stress check with the real mast |
| 8 | **The drawn engine cowling was too small** for two CT7 engines beside the gearbox (engine envelope 1,181 × 660 × 635 mm, cowling half width 0.95 m) | Cowling 2.60 m wide with its top at 4.00 m: +0.09 m² of drag, +37 kg of cowling, and at 248 rpm only 2 kW of OEI margin | **Applied**, with 244 rpm instead of 248 rpm (ADR 0037) |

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
| **Design, 4.0 m²** | 4.00 | 1.89 % | 0.018 | fixed | ADR 0037 |
| Rev. 3.9, 3.0 m² | 3.00 | 1.42 % | 0.013 | fixed | |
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
| `REV31_HUB_HEIGHT_M`, `REV2_TAPER_RATIO`, `REV2_TWIST_DEG`, `REV39_RPM` | Older design, comparison only | No effect |

### Aerodynamic factors
| Input | Checked by | Verdict |
|---|---|---|
| `MR_HOVER_INDUCED_FACTOR` | Total factor 1.075 with tip loss; books give about 1.15 | **Optimistic**, see Result |
| `MR_FORWARD_INDUCED_FACTOR` | 1.15 to 1.25 [Leishman2006, §5.4] | Good |
| `MR_CD0`, `MR_CD2` | Closed-form power 4.5 % (sea level) and 5.8 % (1,830 m) below the model at most, so the model is on the safe side | Good |
| `MR_WAKE_SKEW` | Drees value 0.88 changes nothing | Good |
| `DOWNLOAD_FRACTION`, `DOWNLOAD_DECAY_SPEED_M_S` | Strip method, 4.7 to 5.0 % | Good since Rev. 3.9 |
| `REARWARD_DRAG_RATIO`, `SIDE_AREA_M2`, `YAW_MOMENT_VOLUME_M3`, `SIDE_FORCE_HEIGHT_M` | Hover in wind up to 35 kt | Finding 4 |
| `DRIVELINE_EFFICIENCY`, `ACCESSORY_POWER_KW` | Rotor power over installed power 0.859; Johnson gives 0.84 to 0.87 | Good |
| `CLIMB_POWER_FACTOR` | Climb efficiency 0.89; Prouty gives 0.91 | Good, safe side |
| `FUSELAGE_YAW_SLOPE_PER_RAD` | Chart of Prouty, source given with the pitch slope | Good |

### Tail rotor
| Input | Checked by | Verdict |
|---|---|---|
| `TAIL_ARM_M`, `TAIL_DIAMETER_M`, `TAIL_BLADES`, `TAIL_RPM`, `TAIL_CHORD_M`, `MIN_TIP_GAP_M`, `TAIL_LATERAL_OFFSET_M` | Yaw sweep, gap to rotor and boom; diameter 5 % below the trend of Prouty | Good |
| `TAIL_FIGURE_OF_MERIT`, `TAIL_REFERENCE_RADIUS_M`, `TAIL_PROFILE_CD0` | 10.6 % of the main rotor power in hover (9.1 % of the installed power); Seddon gives 10 to 15 % of the main rotor power | Good, low edge |
| `TAIL_WIND_EFFECTIVENESS` | Thrust loss at the fin of the Tail Rotor Design Guide (Fig. 8-1) | Good in calm air, optimistic in the worst wind; safe together with the limit below |
| `TAIL_CT_SIGMA_LIMIT` | Stall charts of the Tail Rotor Design Guide (Figs. 14-2 to 14-5) | Good for a section with C_l,max of 1.05 or more; finding 6 |
| `ENGINE_Z_M` | Height of the engine axis in the drawing, also the engine mass height since Rev. 3.9 (ADR 0034); ±0.1 m moves the CG by 7 mm | Good |
| `TAIL_HUB_HEIGHT_M`, `TAIL_BUMPER_X_M`, `TAIL_BUMPER_Z_M` | Ground angle 8.3°, at least 8° [Prouty1990, Ch. 10] | Good, rigid gear |
| `TAIL_SHAFT_RADIUS_M`, `TAIL_SHAFT_DEPTH_M`, `TAIL_SHAFT_MIN_GAP_M`, `TAIL_SHAFT_START_M`, `TAIL_GEARBOX_FORWARD_M` | Shaft stays inside the boom; no torsion or critical speed | Layout only |
| `REV2_TAIL_DIAMETER_M`, `REV2_TAIL_INCREMENT_KG` | Older design | No effect |
| `TAIL_THRUST_SEED_N` | Start value of an iteration | No effect |

### Mass and balance
| Input | Checked by | Verdict |
|---|---|---|
| `CREW_STATION_X_M`, `CREW_STATION_Z_M`, `SEAT_ROW_X_M`, `SEAT_COLUMN_Y_M`, `SEAT_WIDTH_M`, `SEAT_Z_M`, `BAGGAGE_X_M`, `BAGGAGE_Z_M`, `BAGGAGE_Y_ARM_M` | Drawing, aisle of CS 29.815, CG range | Good |
| `FUEL_X_M`, `FUEL_LATERAL_ARM_M`, `FUEL_Z_M` | Centre of the drawn fuel cell | Good |
| `DEFAULT_CG_X_M`, `DEFAULT_CG_Z_M` | Power calculation only; inside the loaded CG range 6.534 to 6.705 m | Good |
| `FUEL_IMBALANCE_LIMIT_KG` | Side CG and roll trim | Requirement for the fuel system |
| `GEAR_MASS_FRACTION`, `SIXTH_BLADE_INCREMENT_KG`, `TAIL_INCREMENT_KG` | Older mass budget; the design uses the AFDD equations | No effect on the take-off mass; stations see findings 2 and 3 |
| `TANK_DESIGN_CAPACITY_L`, `FUEL_TANK_COUNT`, `FUEL_CELL_USABLE_FRACTION` | Needs 2,367 L, the cells hold 2,404 L | Good, 2 % spare |

### Landing gear
| Input | Checked by | Verdict |
|---|---|---|
| `MAIN_GEAR_X_M`, `WHEELBASE_M`, `MAIN_GEAR_TRACK_M`, `LANDING_GEAR_COUNT` | Load on the nose wheel, overturn angle, tail strike | Good |
| `MAIN_GEAR_STROKE_M` | Drop check, load factor 1.43 | Good |
| `WHEEL_RADIUS_M`, `MAIN_GEAR_STRUT_RADIUS_M`, `MAIN_GEAR_TRUNNION_Z_M`, `NOSE_GEAR_TRUNNION_Z_M` | Fit of the retracted gear; 37.4 kN static on a 0.60 m wheel, no tyre selected | Layout only |
| `MAX_STATIC_PITCH_DEG` | Tail-wheel study only | No effect |

### Body, cabin, sponsons, floats and door
| Input | Checked by | Verdict |
|---|---|---|
| `FUSELAGE_STATIONS_M`, `BODY_BLEND_M`, `SECTION_CORNER_RATIO`, `COWLING_BOX_M`, `COWLING_SKIN_X_M`, `COWLING_SECTION_POWER`, `MGB_BOX_M` | Wetted and frontal area, blade gap, parts inside the skin | Good; cowling changed, finding 8 |
| `CABIN_X_M`, `CABIN_WIDTH_M`, `CABIN_HEIGHT_M`, `CABIN_FLOOR_Z_M`, `CABIN_FLOOR_DEPTH_M` | Seats, aisle and doors | Good |
| `SPONSON_BOX_M`, `SPONSON_SKIN_X_M`, `FUEL_TANK_BOX_M`, `FUEL_CELL_CORNER_RADIUS_M`, `FUEL_CELL_NOSE_TAPER` | Fuel volume and fit | Good |
| `BAGGAGE_BAY_M`, `BAG_VOLUME_M3`, `BAG_PACKING_FACTOR` | 16 bags fit | Good |
| `FLOAT_PRESSURE_PA`, `FLOAT_GAS_COLD_K`, `FLOAT_BOTTLE_X_M`, `FLOAT_BOTTLE_Y_M`, `FLOAT_BOTTLE_Z_M`, `FLOAT_BOTTLE_GAS_FRACTION`, `FLOAT_BOTTLE_WHEEL_GAP_M`, `NOSE_FLOAT_X_M`, `SPONSON_FLOAT_X_M` | Buoyancy with 25 % reserve, bay filled to 2 % | Tight; needs a supplier |
| `CABIN_DOOR_M`, `STRUCTURE_FRAMES_M`, `DOOR_EDGE_FRAME_X_M`, `DOOR_HEAD_GAP_M`, `DOOR_HEADER_Y_M`, `DOOR_FRAME_LEG_Y_M`, `MGB_MOUNT_Y_M`, `F4_ROOF_BEAM_Z_M`, `DOOR_AFT_BODY_KG`, `DOOR_AFT_BODY_X_M`, `DOOR_MEMBERS_MM` | Stress check of the door frame, smallest margin 0.08 | Good for static loads |

### Tail surfaces
| Input | Checked by | Verdict |
|---|---|---|
| `HORIZONTAL_TAIL_AREA_M2`, `HORIZONTAL_TAIL_ASPECT`, `HORIZONTAL_TAIL_LE_X_M`, `HORIZONTAL_TAIL_Z_M` | Static stability (ADR 0031), other helicopters | Finding 5 |
| `VERTICAL_TAIL_AREA_M2`, `VERTICAL_TAIL_ASPECT`, `FIN_OUTLINE_M`, `VENTRAL_FIN_OUTLINE_M` | Yaw stability 71 to 322 kN m/rad; no fleet comparison | Good |

### Numerical settings
`RADIAL_STATIONS`, `AZIMUTH_STATIONS`: half or twice the grid changes the results by less than 0.02 % (ADR 0005).
`CEILING_SEARCH_TOP_M`, `CEILING_TOLERANCE_M`, `GRID_MASS_MIN_KG`, `GRID_MASS_MAX_KG`, `GRID_MASS_STEP_KG`,
`GRID_SPEED_MIN_KT`, `GRID_SPEED_MAX_KT`, `GRID_SPEED_STEP_KT`, `VBE_SEARCH_KT`, `VBR_SEARCH_MIN_KT`, `SEGMENT_ITERATIONS`:
search limits and steps. `VBR_RESERVE_CAP_KT`: the reserve is flown at 145.0 kt, where the specific range is still at its best; it is
flat there. `REV2_CRUISE_CAP_KT`: comparison speed of 135 kt. **Good.**

## Numbers inside the modules

Some team choices are written in a module and not in `common/constants.py`. They were changed one at a time as well.

| Where | Numbers | Check |
|---|---|---|
| `core/mass.py` | Stations and heights of the mass groups | Heights from the drawing; stations see finding 3 |
| `core/oei.py`, `LandingProfile` | 24 m/s, sink 1.8 m/s, 9 s to slow down, 3 s flare, touchdown at 0.75 m/s | Speed 20 to 28 m/s, sink 2.5 m/s, 6 to 12 s, flare 2 to 4 s, touchdown at 0.5 m/s: lowest rotor speed 91.9 to 94.6 % with the Brief rating (limit 90 %) and 80.6 to 85.0 % with the certificate rating, which fails in the design as well |
| `core/cat_a_takeoff.py` | Accelerations, climb rates, speeds and heights of the two procedures | Fourteen changes, repeated for Rev. 4.0. With the Brief rating every helideck take-off meets the rules. The runway has little room: with an acceleration of 1.2 m/s², a TDP at 14 m, a run-on speed of 7.5 m/s or a sink rate of 3.0 m/s no TDP speed lets every earlier failure be rejected, because the rotor slows to 89.5 to 90.3 % (limit 90 % and 0.3 % for the time step). With the certificate rating a TDP at 6 or 8 m or a run-on speed of 7.5 m/s leaves no time to slow down |
| `core/weights.py`, `core/cost.py` | AFDD and NDARC coefficients | Sourced |
| `core/blade_design.py` | Airfoil data | Sourced; the 8 % section is an estimate |
| `core/rotor.py` | Surrogate airfoil of Rev2 | Not used by the design, which has the airfoil layout of ADR 0005 |
| Solvers, `body_flow.py` | Start values, tolerances, grids | No effect on the design |

**Error found here: take-off distance.** The runway take-off distance was 875 m, but 206 to 289 m after small changes of
the procedure. The code asked for a positive climb rate up to the end of the path. While the aircraft speeds up at 104 m,
its climb rate falls to −0.07 m/s for 0.5 s, and the distance was counted to that point. 14 CFR 29.61(a) asks that the
height and the speed *hold* and that a positive climb rate is *established*. In Rev. 3.8 the distance was **221 m** with
the Brief rating and **287 m** with the certificate rating (before: 1,039 m); in Rev. 3.9 it is 226 m and 288 m, in Rev. 4.0 229 m and 289 m. Fixed in `cat_a_takeoff.takeoff_distance_m`.

## Not covered

- Inputs with a source: the value was compared with the source in earlier rounds (`docs/chapter_audit.md`), not again here.
- The AFDD fixed weights are the middle of the NDARC ranges; the real equipment is not selected.
- Two or more errors at the same time, except the sum above.
- Dynamics: ground resonance, vibration, flutter, handling qualities.
