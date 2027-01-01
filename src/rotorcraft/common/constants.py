"""Named constants for the Team 3 sizing model.

Unit system: SI (kg, m, s, N, W) unless a name says otherwise (``_KW``,
``_KM``, ``_MIN``, ``_RPM``, ``_DEG``, ``_KG_H``). Constants fall into three
groups:

* physical constants and the ISA definition,
* requirements fixed by the Bell/VFS 44th SDC RFP [BellVFS2026RFP],
* Team 3 Rev2 model assumptions (team judgement, flagged as such).

The Rev2 assumptions reproduce the 25 Nov 2026 calculation package; changing
one changes the baseline that the golden-regression tests protect.
"""

import math

from rotorcraft.common.units import KG_PER_LB, W_PER_HP, ft2_to_m2, sfc_lb_hp_h_to_kg_kw_h

__all__: list[str] = []  # module of constants; import names explicitly

# --- Physical constants and ISA -------------------------------------------
G_M_S2 = 9.80665  # standard gravity, exact [NIST SP 811]
R_AIR_J_KG_K = 287.05  # gas constant for dry air used by the Rev2 package
GAMMA_AIR = 1.4  # ratio of specific heats, dry air
T0_ISA_K = 288.15  # ISA sea-level temperature
P0_ISA_PA = 101_325.0  # ISA sea-level pressure
LAPSE_ISA_K_M = 0.0065  # ISA troposphere lapse rate
KNOT_M_S = 1852.0 / 3600.0  # 1 international knot, exact
HOUR_S = 3600.0

# --- RFP requirements [BellVFS2026RFP] ------------------------------------
DELTA_ISA_K = 15.0  # ISA+15 °C for every mission segment (§2.3)
PAX_MASS_KG = 115.6  # passenger including baggage (§2.3)
PAX_BAGGAGE_MASS_KG = 13.6  # baggage share (Table XX footnote)
CREW_MEMBER_MASS_KG = 90.7  # pilot or copilot, no baggage (§2.3)
CREW_COUNT = 2
M1_PAX = 16
M1_RADIUS_M = 193_000.0
M2_RADIUS_M = 362_000.0
CRUISE_ALTITUDE_M = 1830.0  # 6000 ft (§2.3 items 2-3, 8-9)
RESERVE_ALTITUDE_M = 915.0  # 3000 ft (§2.3 item 12)
DESCENT_TAS_M_S = 222_000.0 / 3600.0  # 222 km/h = 120 KTAS (§2.3 item 4)
DESCENT_RATE_M_S = 152.0 / 60.0  # 152 m/min = 500 ft/min
TOP_SEGMENT_S = 60.0  # 1 min AEO take-off power per take-off / landing
FPSO_IDLE_S = 15.0 * 60.0  # 15 min at 10 % MCP on the FPSO
FPSO_IDLE_MCP_FRACTION = 0.10
ALTERNATE_DISTANCE_M = 50_000.0  # reserve cruise at V_BR (§2.3 item 12)
FINAL_RESERVE_S = 30.0 * 60.0  # reserve hold at V_BE
# CTM maintenance cost per flight hour, 1994 $: c = k W_E^a P^b (W_E lb, P take-off hp,
# all engines) [Johnson2012NDARC, §6-1; HarrisScully1998]
CTM_MAINTENANCE_COEFF = 0.49885
CTM_MAINTENANCE_EMPTY_EXP = 0.3746
CTM_MAINTENANCE_POWER_EXP = 0.4635
# Helicopter base price, 1994 $: H W_E^a P^b N_blade^c, H = 269 x type factors (W_E lb, P hp),
# within 20 % for 106 of 121 helicopters [HarrisScully1998, eqs. (7)-(8)]
BASE_PRICE_COEFF = 269.0
BASE_PRICE_EMPTY_EXP = 0.4638
BASE_PRICE_POWER_EXP = 0.5945
BASE_PRICE_BLADE_EXP = 0.1643
# gas turbine x multi-engine x US commercial x single main rotor x retractable gear
BASE_PRICE_TYPE_FACTOR = 1.794 * 1.344 * 1.000 * 1.000 * 1.115
BASE_PRICE_SCATTER = 0.20
OPTIONAL_EQUIPMENT_FACTOR = 1.10  # average addition to the base price [HarrisScully1998]
CPI_1994 = 148.2  # CPI-U, US city average, 1982-84 = 100, annual average [BLSCPIU2025]
CPI_2025 = 321.943  # the same index; the 2025 average has no October value [BLSCPIU2025]
JET_FUEL_USD_2025_PER_GAL = 2.114  # US Gulf Coast spot, annual average [EIAJetFuel2025]
# Break-even of the manufacturer (design review: profit of 10 to 20 %). Team assumptions: no
# published development cost of a helicopter of this size could be checked in its source.
DEVELOPMENT_COST_USD_2025 = 1.0e9
DEVELOPMENT_COST_RANGE_USD_2025 = (0.6e9, 1.5e9)
PROFIT_MARKUPS = (0.10, 0.20)  # profit as a share of the production cost of one aircraft
H175_SCHEDULED_MH_PER_FH = 1.2  # comparable type, scheduled tasks only [AirbusH175Brochure, p. 11]
PLANNED_MH_PER_FH = 1.5 * H175_SCHEDULED_MH_PER_FH  # team value: 50 % more for repairs
TOP_TO_MCP = 1.10  # 5-min take-off power = 110 % MCP (DDN 6)
OEI2_TO_MCP = 1.263  # 2-min OEI power = 126.3 % MCP (DDN 6, Brief Rev. 2 only)
OEI30_TO_MCP = 1.37  # 30-s OEI power = 137 % MCP (DDN 6)
INSTALLATION_LOSS = 0.045  # 4.5 % of rated power (DDN 6)
D_VALUE_LIMIT_M = 20.88  # rotors-turning overall length (§2.2)
DECK_MASS_LIMIT_KG = 12_000.0  # FPSO helideck (§2.2)
HELIDECK_HEIGHT_M = 35.0  # FPSO helideck above the water (§2.2)
OEI_SINK_LIMIT_M_S = 0.9144  # 3 ft/s at OEI touchdown (§2.4)
VLRC_SPECIFIC_RANGE_RATIO = 0.99  # V_LRC: 1 % less fuel efficiency than V_BR (§3)
DAILY_PAX_PER_MISSION = 200  # §2.4
OPERATING_DAY_S = 12.0 * 3600.0  # 12 h per aircraft per day (§2.4)
AIRPORT_TURN_S = 40.0 * 60.0  # refuel, unload, load (§2.4)
OEI_RECOGNITION_S = 1.0  # pilot recognition after failure, team (struck §2.5 value)
CAT_A_NR_FLOOR = 0.90  # lowest NR in the CAT A energy screen, team (struck §2.5 value)

# --- Fuel -----------------------------------------------------------------
FUEL_DENSITY_KG_L = 0.81482  # Jet A-1 at 15 °C, Rev2 value

# --- Powerplant (Rev2 team assumptions unless stated) ---------------------
ENGINE_COUNT = 2
# Power lapse without manufacturer data, 500-4000 hp class [UUM527E-Systems, p. 9]
LAPSE_K_T = 1.07  # temperature term of (theta - 1)
LAPSE_K_T2 = 5.4  # temperature term of (theta - 1)^2
LAPSE_K_H = 1.14  # pressure term of (delta - 1)
LAPSE_K_H2 = 0.2  # pressure term of (delta - 1)^2
TEAM_FUEL_FLOW_INTERCEPT_KG_H = 95.0  # Rev2/Rev3 two-engine linear law, team fit (sensitivity)
TEAM_FUEL_FLOW_SLOPE_KG_KWH = 0.29
# Fuel-law cross-checks (Phase 7 audit)
LECTURE_RTM322_SFC_POINTS = ((550.0, 0.335), (1200.0, 0.300))  # kW, kg/(kW h), one engine,
# read off the RTM322 SFC-Ngg chart [UUM527E-Propulsion, slide 63]
NDARC_SFC0_POINTS = (  # MCP kW, sfc0C kg/(kW h): typical engines [Johnson2012NDARC, Tab. 18-3]
    (2000.0 * W_PER_HP / 1000.0, sfc_lb_hp_h_to_kg_kw_h(0.44)),
    (4000.0 * W_PER_HP / 1000.0, sfc_lb_hp_h_to_kg_kw_h(0.40)),
)
NDARC_WILLANS_INTERCEPT = 0.20  # w/w0C = 0.20 + 0.80 q, read off [Johnson2012NDARC, Fig. 18-1]
S92A_AVERAGE_FUEL_FLOW_KG_H = 576.0  # 1270 lb/h, S-92A+ offshore TI [LockheedS92A2023]
CT7_8A6_MCP_KW = 1736.0  # EASA TCDS IM.E.010 [EASA2023CT7]
CT7_8A6_DRY_MASS_KG = 245.9  # EASA TCDS IM.E.010
CT7_8A6_MCP_OUTPUT_RPM = 21_945.0  # AEO MCP output shaft speed, TCDS
# Selected-engine fuel flow at MCP (RFP §6 allows the known engine's MCP fuel flow). GE publishes
# no CT7-8A6 SFC; the closest CT7-family value is the T700/T6A1 (military CT7-6) MCP SFC,
# 0.452 lb/(shp h), SLS standard day [GE2004T700T6A].
CT7_FAMILY_MCP_SFC_KG_KWH = sfc_lb_hp_h_to_kg_kw_h(0.452)
CT7_PART_POWER_SFC_KG_KWH = 0.328  # GE derivative 1,200-2,000 shp class, cruise [Donohie1986ERF]
# Adopted two-engine law: NDARC RPTEM Willans line w = w0C delta sqrt(theta) (f0 + (1 - f0) q) with
# w0C = sfc_MCP P_MCP per engine and shaft power = installed / (1 - loss) [Johnson2012NDARC, §18-7]:
# m_dot = N f0 sfc P_MCP delta sqrt(theta) + (1 - f0) sfc / (1 - loss) P_installed.
FUEL_FLOW_INTERCEPT_KG_H = (
    ENGINE_COUNT * NDARC_WILLANS_INTERCEPT * CT7_FAMILY_MCP_SFC_KG_KWH * CT7_8A6_MCP_KW
)
FUEL_FLOW_SLOPE_KG_KWH = (
    (1.0 - NDARC_WILLANS_INTERCEPT) * CT7_FAMILY_MCP_SFC_KG_KWH / (1.0 - INSTALLATION_LOSS)
)

# --- Main rotor (Rev3 baseline: Rev2 with the -18 deg / 0.68 planform) ------
MR_BLADES = 6
MR_RADIUS_M = 8.20
MR_RPM = 244.0  # Rev4.0 (was 248): recovers the OEI hover margin that the cowling costs (ADR 0037)
MR_TWIST_DEG = -18.0  # linear twist per unit radius (Rev3 sweep; Rev2 -14)
MR_EQUIVALENT_CHORD_M = 0.49  # thrust-weighted chord
MR_ROOT_CUT = 0.20  # aerodynamic root cut-out, r/R
MR_TAPER_RATIO = 0.68  # tip/root chord outboard of the taper start (Rev3; Rev2 0.82)
REV2_TAPER_RATIO = 0.82  # Rev2 planform (also the empty-mass budget reference)
REV2_TWIST_DEG = -14.0
REV39_RPM = 248.0  # rotor speed of Rev2 to Rev3.9
MR_TAPER_START = 0.75
MR_CD0 = 0.0095
MR_CD2 = 0.011
MR_WAKE_SKEW = 0.46  # linear inflow skew factor (empirical)
MR_HOVER_INDUCED_FACTOR = 1.055  # BEMT induced-power correction
MR_FORWARD_INDUCED_FACTOR = 1.16  # forward-flight induced-power factor
MR_HUB_STATION_M = 6.85  # mast x from the nose
MR_HUB_HEIGHT_M = 4.55  # hub z above the ground line; Rev3.2 +0.50 m for blade clearance (ADR 0007)
REV31_HUB_HEIGHT_M = 4.05  # Rev3.1 hub: a blade at the flapping stop reached the cockpit roof
FLAPPING_STOP_DEG = 10.0  # proposed flapping stops, up and down (team)
MAST_OUTER_DIAMETER_M = 0.20  # mast extension tube, team assumption
MAST_WALL_M = 0.012  # mast extension wall, team assumption
STEEL_DENSITY_KG_M3 = 7850.0  # alloy steel, mast extension
# Exposed mast, subcritical cylinder [Hoerner1965, Ch. III]; high at Re 1e6, where the measured
# value falls to about 0.3 [Gowen1953]
MAST_DRAG_COEFFICIENT = 1.0
MR_TIP_START = 299.0 / 322.0  # tip cap start, r/R: UH-60A swept tip station [Bousman2003, Table 3]
MR_TIP_SWEEP_DEG = 20.0  # quarter-chord sweep of the tip cap (UH-60A) [Bousman2003, Table 3]
MR_TIP_ANHEDRAL_DEG = 20.0  # BERP III anhedral (BERP IV went to 25) [Robinson2008BERPIV]
# Hover thrust gain at constant main-rotor power of the UH-60A anhedral tip,
# YEH-60B flight test 1981 (whirlstand > 1.8 %; level flight: no difference) [Sikorsky1987RD]
TIP_ANHEDRAL_HOVER_THRUST_GAIN = 0.02
ADVANCING_TIP_MACH_LIMIT = 0.92  # Mach tuck and blade loads above this [Prouty1990, Ch. 10]
MR_HINGE_OFFSET_M = 0.382  # UH-60A scaled flap/lag hinge offset
MR_MAST_TILT_DEG = 4.5  # forward shaft tilt (balances hover and cruise attitude)
RADIAL_STATIONS = 42  # Gauss-Legendre stations
AZIMUTH_STATIONS = 96

# --- Section polar surrogate (Rev2), anchored to [Bousman2003] ------------
POLAR_LIFT_SLOPE_PER_RAD = 5.72
POLAR_PG_MACH_CAP = 0.62  # Prandtl-Glauert factor frozen above this Mach
POLAR_ZERO_LIFT_DEG = -0.5
POLAR_CLMAX_MACH = (0.0, 0.25, 0.40, 0.55, 0.70, 0.85, 1.0)
POLAR_CLMAX = (1.44, 1.42, 1.19, 1.05, 0.88, 0.68, 0.55)  # SC1095 1.19 at M 0.4
POLAR_MIDSPAN_CLMAX_BONUS = 0.11  # SC1094 R8 inboard: 1.30 at M 0.4
POLAR_NEGATIVE_STALL_RATIO = 0.74
POLAR_POST_STALL_LIFT_LOSS = 0.18
POLAR_POST_STALL_DRAG = 0.09
POLAR_DRAG_DIVERGENCE_MACH = 0.85
POLAR_WAVE_DRAG_COEFF = 0.62
POLAR_WAVE_DRAG_EXPONENT = 1.35
REVERSE_FLOW_DRAG_COEFF = 0.04

# --- Airframe and tail rotor (Rev2) ---------------------------------------
REARWARD_DRAG_RATIO = 4.1 / 3.4  # rearward / forward flat-plate area, Rev2 team areas
SIDE_AREA_M2 = 9.0
YAW_MOMENT_VOLUME_M3 = 9.0 * 1.8 + 4.0  # side area x arm + fin term
SIDE_FORCE_HEIGHT_M = 1.8
# Rev3.9 (was 0.03): strips of the drawn plan area in the wake give 4.7 to 5.0 % of the weight
# [Prouty1990, Ch. 4; Leishman2006, §6.6.2] (ADR 0034)
DOWNLOAD_FRACTION = 0.05
DOWNLOAD_DECAY_SPEED_M_S = 25.0
DRIVELINE_EFFICIENCY = 0.97
# Team estimate; about 65 hp (48 kW) is expected for the UH-60A [Bousman2001, p. 8]
ACCESSORY_POWER_KW = 45.0
CLIMB_POWER_FACTOR = 1.12  # climb/descent work with anti-torque share
SERVICE_CEILING_CLIMB_M_S = 0.3  # climb rate that defines the service ceiling [UUM527E-8]
CEILING_SEARCH_TOP_M = 6000.0  # upper bound of the ceiling search
CEILING_TOLERANCE_M = 10.0  # bisection stop width
TURN_LOAD_FACTOR = 1.15  # 30 deg bank, civil no-stall check [Leishman2006, §6.4.3]
TAIL_ARM_M = 10.20  # main to tail hub distance
TAIL_DIAMETER_M = 3.38  # Rev3 (Rev2 3.30): positive light-wind yaw margin
MIN_TIP_GAP_M = 0.30  # team rule: main-rotor tip to tail-disc static gap
REV2_TAIL_DIAMETER_M = 3.30
REV2_TAIL_INCREMENT_KG = 25.0
REV2_MGW_KG = 10374.58  # Rev2 closure, old altitude-independent fuel law [Team3Rev2]
REV31_MGW_KG = 9419.87  # Rev3.1 closure as presented (c2668db), before the Rev3.2 model fixes
TAIL_HUB_HEIGHT_M = 3.10  # Rev3.3 (was 2.68): disc strikes after the bumper (ADR 0010)
MIN_TAIL_DOWN_ANGLE_DEG = 8.0  # flare pitch, main gear and tail down [Prouty1990, Ch. 10]
TAIL_BUMPER_X_M = 17.30  # tail bumper at the ventral-fin heel, x from the nose
TAIL_BUMPER_Z_M = 1.33  # bumper heel above the ground line: first contact at 8.3 deg
TAIL_LATERAL_OFFSET_M = 0.45  # rotor plane to port of the centreline; was 0.25 (inside the boom)
TAIL_BLADES = 4
TAIL_RPM = 1200.0
VRS_ONSET_VH = 0.23  # vortex-ring roughness starts at descent 0.23 v_h [Prouty1990, Ch. 2]
VRS_END_VH = 1.25  # and ends near 1.25 v_h (windmill-brake state) [Prouty1990, Ch. 2]
VERTICAL_AUTOROTATION_VH = 2.0  # R/D ~ 2 v_h, Castles & Gray via [Prouty1990, Fig. 2.13]
TAIL_DRIVE_TORQUE_FACTOR = 2.0  # TR drive sized for ~2x max hover TR torque [Prouty1990, p. 116]
TAIL_CHORD_M = 0.26
TAIL_FIGURE_OF_MERIT = 0.70  # calibrated at the reference radius
TAIL_REFERENCE_RADIUS_M = 1.55
TAIL_PROFILE_CD0 = 0.010
# Team values, supported by the Tail Rotor Design Guide [WiesnerKohler1974]: stall at sigma 0.20
# and 20 kt for a section C_l,max of 0.9 (Fig. 14-3); the fin leaves 0.78-0.82 of the thrust in
# calm air and 0.66-0.70 in the worst wind (Fig. 8-1)
TAIL_CT_SIGMA_LIMIT = 0.12
TAIL_WIND_EFFECTIVENESS = 0.75
TAIL_THRUST_SEED_N = 7800.0
DEFAULT_CG_X_M = 6.626
DEFAULT_CG_Z_M = 2.2  # take-off CG height, Rev3.9 (ADR 0034)

# --- Mass model (Rev2) ----------------------------------------------------
GEAR_MASS_FRACTION = 0.0325 * 1.08 * 1.14  # wheeled gear / MGW
SIXTH_BLADE_INCREMENT_KG = 100.0
TAIL_INCREMENT_KG = 35.0  # vs the 3.10 m reference: +25 kg at 3.30 m, linear in diameter
CREW_STATION_X_M = 2.10
CREW_STATION_Z_M = 1.82
SEAT_ROW_X_M = (3.80, 4.69, 5.58, 6.47)
# Seat pairs 0.46 m apart; inner columns at +-0.48 m leave a 0.52 m aisle between 0.44 m seats.
SEAT_COLUMN_Y_M = (-0.94, -0.48, 0.48, 0.94)
SEAT_WIDTH_M = 0.44  # 17.3 in, crashworthy offshore seat envelope (team)
SEAT_DEPTH_M = 0.46
CAT_A_CLEARANCE_M = 4.572  # 15 ft: lowest continued take-off, deck edge [CFR14Part29, 29.59-60]
CAT_A_SCREEN_M = 10.668  # 35 ft: end of the runway take-off distance [CFR14Part29, 29.61(a)]
CAT_A_CLIMB_200FT_M_S = 0.508  # 100 ft/min at V_TOSS [CFR14Part29, 29.67(a)(1)]
CAT_A_CLIMB_1000FT_M_S = 0.762  # 150 ft/min at 1,000 ft, MCP [CFR14Part29, 29.67(a)(2)]
MIN_AISLE_WIDTH_M = 0.51  # 20 in at >= 25 in above the floor, 11-19 seats [EASACS29, CS 29.815]
SEAT_Z_M = 1.84
SEAT_CUSHION_HEIGHT_M = 0.40  # cushion top above the cabin floor (drawing concept)
SEAT_BACK_HEIGHT_M = 1.26  # headrest top above the cabin floor (drawing concept)
BAGGAGE_X_M = 8.52
BAGGAGE_Z_M = 1.55
BAGGAGE_Y_ARM_M = 0.40
MAIN_GEAR_X_M = 8.15
WHEELBASE_M = 6.20
MAIN_GEAR_TRACK_M = 3.70

# --- Airframe geometry (Rev3.1 layout, team) -------------------------------
# Body sections (x, half-width, z_bottom, z_top), m: nose at x = 0, ground line z = 0. The cabin
# (4.40 x 2.55 x 1.78 m inside, floor at z = 1.33 m) sits between x = 3.30 and 7.70 m.
FUSELAGE_STATIONS_M = (
    (0.00, 0.08, 1.45, 1.60),
    (0.35, 0.62, 1.00, 2.05),
    (0.90, 0.95, 0.80, 2.50),
    (1.70, 1.22, 0.65, 3.05),
    (2.60, 1.40, 0.62, 3.20),
    (7.70, 1.40, 0.62, 3.20),
    (8.70, 1.18, 0.80, 3.10),
    (10.20, 0.84, 1.12, 3.02),
    (11.70, 0.60, 1.44, 2.97),
    (15.90, 0.32, 2.35, 2.90),
    (17.30, 0.12, 2.50, 2.75),
)
BODY_BLEND_M = 0.40  # each knuckle of the body lines is blended over +- this length (ADR 0027)
# Aft-body upsweep: flow stays attached while the belly is inclined less than 20 deg to the flight
# direction, phi - alpha < 20 deg [Seddon2011, §6.6]; alpha is the trimmed cruise attitude.
UPSWEEP_ATTACHED_LIMIT_DEG = 20.0
SECTION_CORNER_RATIO = 0.35  # body sections: rounded rectangles, corner radius / min(a, b)
CABIN_X_M = (3.30, 7.70)
CABIN_WIDTH_M = 2.55
CABIN_HEIGHT_M = 1.78
CABIN_FLOOR_Z_M = 1.33
# Emergency floats (notional, team layout): inflated cylinders stowed in the nose fairing and in
# the sponson between the fuel cell and the gear strut (only 30 mm is free above the cell).
# The floats carry MGW plus a reserve, the hull buoyancy comes on top.
FRESH_WATER_DENSITY_KG_M3 = 1000.0  # 62.42 lb/ft^3 in [FAAAC29-2C, MG 10-4, item 5]
# Stowed float pack over inflated volume: pod envelope 3 x 23 x 100 in for the 136 ft^3 float of
# the CH-46 emergency flotation system, detailed design (34:1) [Boeing1981HEFS]; bottles separate.
FLOAT_PACK_RATIO = (3.0 * 23.0 * 100.0) / (136.0 * 12.0**3)
FLOAT_PRESSURE_PA = 1.2e5  # inflated, absolute (team assumption)
FLOAT_BOTTLE_PRESSURE_PA = 207.0e5  # 3,000 psi class, as on the S-76 [FAA1996Ditching]
# Nitrogen, filled at 21 degC; compressibility factor at 207 bar and 21 degC [Bell2014]
FLOAT_BOTTLE_FILL_K = 294.15
NITROGEN_Z_BOTTLE = 1.058
FLOAT_GAS_COLD_K = 263.15  # the float must still fill at -10 degC (team choice)
# One gas bottle across each sponson above the gear strut (ADR 0024): envelope in x (diameter),
# y (length) and z, m; gas share of the envelope (wall, domes: team)
FLOAT_BOTTLE_X_M = (8.10, 8.43)
FLOAT_BOTTLE_Y_M = (1.46, 2.09)
FLOAT_BOTTLE_Z_M = (1.13, 1.46)
FLOAT_BOTTLE_GAS_FRACTION = 0.70
FLOAT_BOTTLE_WHEEL_GAP_M = 0.05  # least gap to the swinging wheel (team)
LIFE_RAFT_PACKED_KG = 48.0  # Heliraft 18R, 18 persons, packed [SurvitecHeliraft]
# Two roof-edge inversion-prevention floats: team allowance booked inside the 165 kg maturity
# allowance, so MGW does not change. No float mass of this type is published; for scale, the whole
# S-76 flotation system weighs 114 lb = 52 kg [FAA1996Ditching, Table 6].
ANTI_INVERSION_FLOAT_KG = 40.0
# Excess buoyancy at maximum weight for emergency flotation [FAAAC29-2C, MG 10-4, item 5]
FLOAT_RESERVE_BUOYANCY = 0.25
NOSE_FLOAT_X_M = (0.90, 2.60)  # x0, x1 of each nose float
# Sponsons (S-92-like, ADR 0019): fuel cell forward, float pack, main gear bay aft
SPONSON_BOX_M = (5.40, 9.30, 1.40, 2.15, 0.62, 1.52)  # x0, x1, y_in, y_out, z0, z1 (each side)
# Outer skin of the sponson, x of the nose tip, full section (from, to), tail edge (ADR 0027): an
# elliptic nose and a parabolic tail around the box above. The section is symmetric about
# mid-height (no camber, so no lift at zero incidence).
SPONSON_SKIN_X_M = (4.70, 5.60, 8.10, 10.00)
# Front taper of the fuel cell: length (m), width and height of the end face over the full section.
# Kept from the earlier sponson nose, so the frozen fuel volume does not change (ADR 0022, 0027).
FUEL_CELL_NOSE_TAPER = (0.20, 0.70, 0.75)
SPONSON_FLOAT_X_M = (SPONSON_BOX_M[0], SPONSON_BOX_M[1])  # each sponson float spans the sponson
NOSE_FLOAT_Y_M = 1.00  # lateral station of the inflated nose float (drawing, notional)
NOSE_FLOAT_Z_M = 0.55  # centre of the inflated nose float (drawing, notional)
SPONSON_FLOAT_Z_M = 0.30  # centre of the inflated sponson float (drawing, notional)
SPONSON_FLOAT_Y_M = 2.10  # lateral station of the inflated sponson float (drawing, notional)
# x0, x1, half-width, z_roof, z_top; Rev4.0 (was 0.95 and 3.85 m): the engines have the size of
# their type certificate and stand beside the gearbox mounts (ADR 0037)
COWLING_BOX_M = (5.70, 9.40, 1.30, 3.20, 4.00)
COWLING_SKIN_X_M = (5.30, 6.40, 7.95, 10.30)  # outer skin stations, as SPONSON_SKIN_X_M
# Section |y/a|^n + |z/b|^n = 1 above the roof; the plain ellipse (n = 2) cuts the upper outer edge
# of the engines and the gearbox corners (ADR 0027)
COWLING_SECTION_POWER = 3
# x0, x1, half-width, z0, z1 (1.49 m^3); sized to fit inside the tapering tail-cone section,
# centroid within 5 cm of BAGGAGE_X_M / BAGGAGE_Z_M
BAGGAGE_BAY_M = (7.85, 9.10, 0.85, 1.24, 1.94)
BAG_VOLUME_M3 = 0.08  # one passenger bag (team allowance)
BAG_PACKING_FACTOR = 1.15  # +15 % for packing losses (team allowance)
# Crash-resistant fuel cell in each sponson, x0, x1, y_in, y_out, z0, z1 (ADR 0019), m
FUEL_TANK_BOX_M = (5.45, 7.82, 1.43, 2.12, 0.65, 1.49)
FUEL_CELL_CORNER_RADIUS_M = 0.10  # rounded section edges of the bladder cell (team layout)
# Usable share of the cell envelope: 2 % expansion space (14 CFR 29.969) plus
# bladder, baffles and unusable fuel (team allowance)
FUEL_CELL_USABLE_FRACTION = 0.90
FUEL_X_M = 0.5 * (FUEL_TANK_BOX_M[0] + FUEL_TANK_BOX_M[1])
FUEL_LATERAL_ARM_M = 0.5 * (FUEL_TANK_BOX_M[2] + FUEL_TANK_BOX_M[3])
FUEL_Z_M = 0.5 * (FUEL_TANK_BOX_M[4] + FUEL_TANK_BOX_M[5])
# Largest left-right fuel difference: a limit the team sets for the automatic cross-feed
FUEL_IMBALANCE_LIMIT_KG = 100.0
# Main gear retracts aft about a trunnion in the sponson, behind the fuel cell (ADR 0019)
MAIN_GEAR_TRUNNION_Z_M = 1.05
MAIN_GEAR_STRUT_RADIUS_M = 0.06  # strut tube as drawn
# Nose gear retracts aft into the bay under the cockpit floor: forward, the wheel would cut the
# rising nose belly (ADR 0022)
NOSE_GEAR_TRUNNION_Z_M = 0.95
CABIN_FLOOR_DEPTH_M = 0.05  # floor panel and beam caps (drawing concept)
# Tail drive shaft, team layout (ADR 0022): tube radius, centreline depth below the boom top and
# the gap the tube surface must keep to the skin for couplings, hangers and frames
TAIL_SHAFT_RADIUS_M = 0.05
TAIL_SHAFT_DEPTH_M = 0.15
TAIL_SHAFT_MIN_GAP_M = 0.08
TAIL_SHAFT_START_M = (7.30, 3.28)  # MGB aft face (x, z)
TAIL_GEARBOX_FORWARD_M = 0.20  # tail-gearbox input flange ahead of the tail-rotor hub
HORIZONTAL_TAIL_AREA_M2 = 4.0  # Rev4.0 (was 3.0), halves the pitch instability (ADR 0032, 0037)
HORIZONTAL_TAIL_ASPECT = 4.0
VERTICAL_TAIL_AREA_M2 = 3.2  # tail rotor mounted on the fin, AR 1.5
VERTICAL_TAIL_ASPECT = 1.5
# Tail surfaces as drawn (x, z), m. The stabiliser chord and span follow from its area and
# aspect ratio; it sits ahead of the tail-rotor disc. The upper fin plus the ventral fin make up
# VERTICAL_TAIL_AREA_M2 (3.21 m^2 drawn); the ventral heel carries the tail bumper.
HORIZONTAL_TAIL_LE_X_M = 14.266  # trailing edge at 15.266 m, 0.16 m ahead of the tail rotor
HORIZONTAL_TAIL_Z_M = 2.62
FIN_OUTLINE_M = ((15.90, 2.80), (16.40, 4.70), (17.50, 4.70), (17.50, 2.645))
VENTRAL_FIN_OUTLINE_M = ((16.70, 2.47), (17.40, 2.58), (17.36, 1.39), (17.16, 1.39))
# Installed equipment envelopes (team layout), m
ENGINE_X_M = (6.75, 7.95)  # each engine, fore and aft face
ENGINE_Y_M = 0.80  # engine axes at +-y
ENGINE_Z_M = 3.55
ENGINE_DIAMETER_M = 0.65  # certificate envelope 660 x 635 mm, mean [EASA2023CT7]
MGB_BOX_M = (6.35, 7.30, 3.20, 3.80)  # main gearbox x0, x1, z0, z1
CABIN_DOOR_M = (6.80, 7.55, 1.62)  # door each side, aft of row 4: x0, x1, clear height
# Airframe zones for the mass picture (name, x0, x1), m from the nose (team choice)
MASS_ZONES_M = (
    ("Nose and cockpit", 0.0, 3.30),
    ("Passenger cabin", 3.30, 7.70),
    ("Aft body and baggage", 7.70, 9.70),
    ("Tail boom", 9.70, 15.90),
    ("Fin and tail rotor", 15.90, 18.80),
)
# Concept frames where a concentrated load enters the shell (x, load), m; not sized
STRUCTURE_FRAMES_M = (
    (1.95, "nose gear trunnion"),
    (3.30, "cockpit / cabin bulkhead"),
    (6.35, "MGB forward mount, main lift frame"),
    (7.30, "MGB aft mount, main lift frame"),
    (7.70, "cabin aft bulkhead"),
    (8.15, "main gear trunnion"),
    (9.70, "tail-boom attachment frame"),
    (14.52, "stabiliser spar"),  # quarter chord of the stabiliser
    (15.90, "fin front spar"),
    (17.05, "tail gearbox frame"),
)
# Aft-door surround (ADR 0025): the door cuts both side legs of F4, so a header over each door
# carries the F4 load to a new edge frame F4A and to F5. Team layout, preliminary sizes.
DOOR_EDGE_FRAME_X_M = 6.75  # F4A, 50 mm ahead of the opening, behind seat row 4
DOOR_HEAD_GAP_M = 0.01  # opening head to the underside of the header
DOOR_HEADER_Y_M = 1.10  # header web at +-y, inside the rounded roof corner
DOOR_FRAME_LEG_Y_M = 1.33  # frame-leg centreline between cabin lining and skin
MGB_MOUNT_Y_M = 0.45  # gearbox mounts at +-y (team assumption, no gearbox drawing)
F4_ROOF_BEAM_Z_M = (2.97, 3.17)  # inside the rounded skin at the headers; 1.64 m free under it
# Mass aft of F5 at M1 take-off and its centroid, from the mass picture (aft body 647 kg,
# tail boom 363 kg, fin and tail rotor 118 kg), kg and m
DOOR_AFT_BODY_KG = 1128.0
DOOR_AFT_BODY_X_M = 10.7
# I-sections, mm: depth, cap width, cap thickness, web thickness. The depth of the edge-frame
# legs lies along x, because the door panel shear bends them in the x-z plane.
DOOR_MEMBERS_MM = {
    "header": (180.0, 60.0, 18.0, 5.0),
    "sill": (150.0, 40.0, 6.0, 3.0),
    "f4_roof": (200.0, 90.0, 26.0, 7.0),
    "edge_roof": (120.0, 60.0, 14.0, 6.0),
    "edge_leg": (80.0, 60.0, 7.0, 3.0),
}
# 7050-T7451 plate, 2-3 in: yield 63 ksi minimum, longitudinal [Alro7050]; nu and density
# [ASM7050]. E is 1 % below the 71.7 GPa of the same sheet, so the buckling loads are low
FRAME_YIELD_PA = 63.0 * 6.894757e6
FRAME_MODULUS_PA = 71.0e9
FRAME_POISSON_RATIO = 0.33
FRAME_DENSITY_KG_M3 = 2830.0
INSTRUMENT_PANEL_X_M = 1.30
INSTRUMENT_PANEL_Z_M = (1.78, 2.15)  # bottom and top, as in viz/team3 (drawing concept)
INSTRUMENT_PANEL_HALF_WIDTH_M = 0.95
PILOT_SEAT_Y_M = 0.55  # pilot and copilot seats at +-y
WHEEL_RADIUS_M = 0.30
TANK_DESIGN_CAPACITY_L = 2430.0  # 2 x 1215 L, Rev3 tank (fuel-system weight input)
FUEL_TANK_COUNT = 2
LANDING_GEAR_COUNT = 3  # tricycle
# Tail-wheel (taildragger) alternative, ADR 0017: mains ahead of the forward CG by the angle
# from the vertical; fwd CG 15-16 deg, aft CG 25 deg behind the mains [Gudmundsson2014, §13.3.2]
TAILDRAGGER_MAIN_ANGLE_DEG = 16.0
MAX_STATIC_PITCH_DEG = 3.0  # nose-up ground attitude accepted for boarding (team assumption)
# --- AFDD weight-model inputs [Johnson2012NDARC, §19] -----------------------
LIMIT_MANOEUVRE_LOAD_FACTOR = 3.5  # CS 29.337(a) [EASACS29]
ULTIMATE_FACTOR_OF_SAFETY = 1.5  # CS 29.303 [EASACS29]
AFDD_CRASHWORTHINESS_FRACTION = 0.06  # body, NDARC typical f_cw
AFDD_GEAR_RETRACTION_FRACTION = 0.08  # NDARC typical f_LGret
AFDD_GEAR_CRASH_FRACTION = 0.14  # NDARC typical f_LGcw
AFDD_AIR_INDUCTION_FRACTION = 0.3  # NDARC typical f_airind
AFDD_PLUMBING_K0_LB = 150.0  # pressure refuelling (NDARC: up to 150 lb), offshore
AFDD_PLUMBING_K1 = 2.0  # NDARC typical crashworthiness/survivability factor
AFDD_HYDRAULIC_FRACTION = 0.4  # NDARC typical f_RWhyd
AFDD_REDUNDANCY_FACTOR = 1.0  # f_RWred, single redundancy level (range 1-3)
# Fixed weights, lb: middle of NDARC Table 19-20 ranges (medium/heavy rotorcraft)
AFDD_COCKPIT_CONTROLS_LB = 112.5  # 100-125
AFDD_AFCS_LB = 117.5  # 35-200
AFDD_HYDRAULIC_EQUIPMENT_LB = 175.0  # 50-300
# Table 19-20 ranges (lb) used to bound the team's fixed groups
AFDD_SYSTEMS_RANGE_LB = (130.0 + 150.0 + 400.0 + 400.0, 300.0 + 250.0 + 1000.0 + 1500.0)
# APU + instruments + electrical + avionics
AFDD_FURNISHING_RANGE_LB = (600.0 + 50.0 + 200.0, 1000.0 + 250.0 + 400.0)
# furnishings & equipment + environmental control + internal load & handling

# --- Power grid used for mission sizing (Rev2) ----------------------------
GRID_MASS_MIN_KG = 6500.0  # below empty + crew + reserve (radius-payload, 0 pax)
GRID_MASS_MAX_KG = 12000.0
GRID_MASS_STEP_KG = 250.0
GRID_SPEED_MIN_KT = 60.0
GRID_SPEED_MAX_KT = 195.0  # V_LRC of the CT7 law can pass 155 kt (Rev3.1)
GRID_SPEED_STEP_KT = 2.5
VBE_SEARCH_KT = (65.0, 110.0)
VBR_SEARCH_MIN_KT = 90.0
VBR_RESERVE_CAP_KT = 145.0
REV2_CRUISE_CAP_KT = 135.0  # Rev2 stall cap; Rev3 flies V_LRC (blade clears stall there)
SEGMENT_ITERATIONS = 5

# --- Parasite drag build-up f = sum(C_D S) [Prouty1990, Ch. 4; Johnson2013, eq. 8.20], ADR 0020
FUSELAGE_DRAG_COEFF = 0.080  # on frontal area; Bell UH-1 at l/d 5 [Prouty1990, Fig. 4.17]
COOLING_LEAKAGE_FRACTION = 0.15  # of fuselage drag; 10-20 % in preliminary design [Prouty1990]
SPONSON_DRAG_COEFF = 0.18  # frontal area; nacelle touching the body, y/D 0 [Prouty1990, Fig. 4.19]
# Hub and shaft f = k sqrt(W_MTO), k = 0.074 ft^2/sqrt(lb) for single main rotors
# [Johnson2013, §8.6, after Keys and Rosenstein 1978]; k converted to m^2/sqrt(kg).
HUB_DRAG_K_M2_PER_SQRT_KG = ft2_to_m2(0.074) / math.sqrt(KG_PER_LB)
HUB_DRAG_DESIGN_MASS_KG = 9600.0  # closed MGW, rounded; test_sizing keeps it within 1 %
TAIL_ROTOR_HUB_DRAG_M2 = ft2_to_m2(0.7)  # 20 000 lb example helicopter [Prouty1990, Ch. 4]
STABILISER_DYNAMIC_PRESSURE_RATIO = 0.75  # 0.5-0.8 behind the fuselage wake [Prouty1990, Ch. 4]
HORIZONTAL_TAIL_DRAG_COEFF = 0.019  # profile + induced + junction, example helicopter [Prouty1990]
VERTICAL_TAIL_DRAG_COEFF = 0.010  # profile, example helicopter [Prouty1990, Ch. 4]
ROTOR_FUSELAGE_INTERFERENCE_DCD = 0.018  # on frontal area, alpha 0 [Prouty1990, Fig. 4.25]
EXHAUST_AND_MISC_DRAG_M2 = ft2_to_m2(0.5 + 0.5)  # exhaust + antennas, steps, gaps [Prouty1990]
DRAG_GROWTH_FACTOR = 1.20  # "at least another 20 %" on the build-up total [Prouty1990, Ch. 4]

# --- Static stability (check only, nothing is sized with it), ADR 0031 ------------------------
# Fuselage moments per (width or height x length^2 x q), 1/rad: slopes of the wind-tunnel charts
# as used for the example helicopter, 1780 and 820 ft^3 [Prouty1990, Ch. 8]
FUSELAGE_PITCH_SLOPE_PER_RAD = 1780.0 / (8.0 * 57.0**2)
FUSELAGE_YAW_SLOPE_PER_RAD = 820.0 / (10.0 * 57.0**2)
ROTOR_DOWNWASH_AT_TAIL = (
    1.5  # rotor wake at the stabiliser over the disc inflow [Prouty1990, Ch. 8]
)
FUSELAGE_DOWNWASH_SLOPE = 0.23  # d(eps_F)/d(alpha) at the stabiliser [Prouty1990, Ch. 8]

# --- Landing-gear drop check -------------------------------------------------------------------
DROP_HEIGHT_M = 0.2032  # limit drop, at least 8 in [CFR14Part29, 29.725]
DROP_ROTOR_LIFT_RATIO = 2.0 / 3.0  # largest rotor lift over weight [CFR14Part29, 29.473]
RESERVE_DROP_FACTOR = 1.5  # on the drop height and on the rotor lift [CFR14Part29, 29.727]
OLEO_EFFICIENCY = 0.80  # low end of 80-90 % for oleo struts [PolyULandingGear]
MAIN_GEAR_STROKE_M = 0.25  # vertical axle travel, team target
