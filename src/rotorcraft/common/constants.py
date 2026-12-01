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

from rotorcraft.common.units import W_PER_HP, sfc_lb_hp_h_to_kg_kw_h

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
TOP_TO_MCP = 1.10  # 5-min take-off power = 110 % MCP (DDN 6)
OEI30_TO_MCP = 1.37  # 30-s OEI power = 137 % MCP (DDN 6)
INSTALLATION_LOSS = 0.045  # 4.5 % of rated power (DDN 6)
D_VALUE_LIMIT_M = 20.88  # rotors-turning overall length (§2.2)
DECK_MASS_LIMIT_KG = 12_000.0  # FPSO helideck (§2.2)
OEI_SINK_LIMIT_M_S = 0.9144  # 3 ft/s at OEI touchdown (§2.4)
VLRC_SPECIFIC_RANGE_RATIO = 0.99  # V_LRC: 1 % less fuel efficiency than V_BR (§3)
DAILY_PAX_PER_MISSION = 200  # §2.4
OPERATING_DAY_S = 12.0 * 3600.0  # 12 h per aircraft per day (§2.4)
AIRPORT_TURN_S = 40.0 * 60.0  # refuel, unload, load (§2.4)
ROTOR_DROOP_LIMIT = 0.90  # NR may not fall below 90 % in the first second (§2.5)
OEI_RECOGNITION_S = 1.0  # controls frozen for 1 s after failure (§2.5)

# --- Fuel -----------------------------------------------------------------
FUEL_DENSITY_KG_L = 0.81482  # Jet A-1 at 15 °C, Rev2 value

# --- Powerplant (Rev2 team assumptions unless stated) ---------------------
ENGINE_COUNT = 2
HOT_DAY_FACTOR = 0.96  # extra ISA+15 lapse, team assumption
CRUISE_LAPSE_FACTOR = 0.92  # MCP ratio at 1830 m, team assumption
LAPSE_REFERENCE_ALTITUDE_M = 1830.0
FUEL_FLOW_INTERCEPT_KG_H = 95.0  # two-engine linear fuel model, team fit
FUEL_FLOW_SLOPE_KG_KWH = 0.29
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

# --- Main rotor (Rev3 baseline: Rev2 with the -18 deg / 0.68 planform) ------
MR_BLADES = 6
MR_RADIUS_M = 8.20
MR_RPM = 248.0
MR_TWIST_DEG = -18.0  # linear twist per unit radius (Rev3 sweep; Rev2 -14)
MR_EQUIVALENT_CHORD_M = 0.49  # thrust-weighted chord
MR_ROOT_CUT = 0.20  # aerodynamic root cut-out, r/R
MR_TAPER_RATIO = 0.68  # tip/root chord outboard of the taper start (Rev3; Rev2 0.82)
REV2_TAPER_RATIO = 0.82  # Rev2 planform (also the empty-mass budget reference)
REV2_TWIST_DEG = -14.0
MR_TAPER_START = 0.75
MR_CD0 = 0.0095
MR_CD2 = 0.011
MR_WAKE_SKEW = 0.46  # linear inflow skew factor (empirical)
MR_HOVER_INDUCED_FACTOR = 1.055  # BEMT induced-power correction
MR_FORWARD_INDUCED_FACTOR = 1.16  # forward-flight induced-power factor
MR_HUB_STATION_M = 6.85  # mast x from the nose
MR_HUB_HEIGHT_M = 4.05  # hub z above the ground line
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
DRAG_AREA_FORWARD_M2 = 3.4  # flat-plate area, team assumption
DRAG_AREA_REARWARD_M2 = 4.1
SIDE_AREA_M2 = 9.0
YAW_MOMENT_VOLUME_M3 = 9.0 * 1.8 + 4.0  # side area x arm + fin term
SIDE_FORCE_HEIGHT_M = 1.8
DOWNLOAD_FRACTION = 0.03  # hover download, fraction of weight
DOWNLOAD_DECAY_SPEED_M_S = 25.0
DRIVELINE_EFFICIENCY = 0.97
ACCESSORY_POWER_KW = 45.0
CLIMB_POWER_FACTOR = 1.12  # climb/descent work with anti-torque share
TAIL_ARM_M = 10.20  # main to tail hub distance
TAIL_DIAMETER_M = 3.38  # Rev3 (Rev2 3.30): positive light-wind yaw margin
MIN_TIP_GAP_M = 0.30  # team rule: main-rotor tip to tail-disc static gap
REV2_TAIL_DIAMETER_M = 3.30
REV2_TAIL_INCREMENT_KG = 25.0
REV2_MGW_KG = 10374.58  # Rev2 closure, old altitude-independent fuel law [Team3Rev2]
TAIL_HUB_HEIGHT_M = 2.68
TAIL_LATERAL_OFFSET_M = 0.25
TAIL_BLADES = 4
TAIL_RPM = 1200.0
TAIL_CHORD_M = 0.26
TAIL_FIGURE_OF_MERIT = 0.70  # calibrated at the reference radius
TAIL_REFERENCE_RADIUS_M = 1.55
TAIL_PROFILE_CD0 = 0.010
TAIL_CT_SIGMA_LIMIT = 0.12
TAIL_WIND_EFFECTIVENESS = 0.75  # fin blockage / interference, team assumption
TAIL_THRUST_SEED_N = 7800.0
DEFAULT_CG_X_M = 6.626
DEFAULT_CG_Z_M = 1.9

# --- Mass model (Rev2) ----------------------------------------------------
GEAR_MASS_FRACTION = 0.0325 * 1.08 * 1.14  # wheeled gear / MGW
GEAR_ALLOWANCE_KG = 410.0  # gear mass inside the 6 900 kg group sum
SIXTH_BLADE_INCREMENT_KG = 100.0
TAIL_INCREMENT_KG = 35.0  # vs the 3.10 m reference: +25 kg at 3.30 m, linear in diameter
CREW_STATION_X_M = 2.10
CREW_STATION_Z_M = 1.82
SEAT_ROW_X_M = (3.80, 4.69, 5.58, 6.47)
SEAT_COLUMN_Y_M = (-0.93, -0.47, 0.47, 0.93)
SEAT_Z_M = 1.84
BAGGAGE_X_M = 8.52
BAGGAGE_Z_M = 1.55
BAGGAGE_Y_ARM_M = 0.40
FUEL_X_M = 6.80
FUEL_Z_M = 1.04
FUEL_LATERAL_ARM_M = 0.51
MAIN_GEAR_X_M = 8.15
WHEELBASE_M = 6.20
MAIN_GEAR_TRACK_M = 3.70

# --- Power grid used for mission sizing (Rev2) ----------------------------
GRID_MASS_MIN_KG = 7000.0
GRID_MASS_MAX_KG = 12000.0
GRID_MASS_STEP_KG = 250.0
GRID_SPEED_MIN_KT = 60.0
GRID_SPEED_MAX_KT = 155.0
GRID_SPEED_STEP_KT = 2.5
VBE_SEARCH_KT = (65.0, 110.0)
VBR_SEARCH_MIN_KT = 90.0
VBR_RESERVE_CAP_KT = 145.0
REV2_CRUISE_CAP_KT = 135.0  # Rev2 stall cap; Rev3 flies V_LRC (blade clears stall there)
SEGMENT_ITERATIONS = 5
