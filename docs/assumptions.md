# Assumption register — Rev. 4.0 (cowling for the real engine, 244 rpm, stabiliser 4.0 m²; values checked 30 Dec 2026)

Every value the sizing uses, where it comes from and how much it matters. The code values live in
`src/rotorcraft/common/constants.py`; citation keys refer to `docs/references.bib`. The decision to
freeze the sizing is ADR 0008; the Rev3.4 tip and the closed open items are ADR 0012; the sponson
fuel cells are ADR 0019, the parasite-drag build-up ADR 0020, the freeze of Rev. 3.8 ADR 0021 and Rev. 4.0 ADR 0037. Mach, advance
ratio and engine alternatives are ADR 0023, the float pack ADR 0024, the door surround ADR 0025.
Inputs without a source are checked one by one in `docs/input-audit.md` (ADR 0033).

**Status**: **RFP** = fixed by the Bell/VFS 44th SDC RFP [BellVFS2026RFP];
**Source** = taken from a cited document; **Lecture** = UUM 527E course notes; **Team** = team
judgement (no source, change only with a reason); **Rev2** = team calibration carried over from the
25 Nov 2026 package and protected by golden tests.

## Baseline result

| Item | Rev. 4.0 |
|---|---|
| MGW / empty / usable fuel | 9,669.5 kg / 6,403.8 kg / 1,928.4 kg (2,367 L needed; the two sponson cells hold 2 × 1,202 L = 2,404 L, filled to 2 × 1,183 L) |
| M1 (16 pax, 193 km) | reserve margin 0.0 kg (sizing case), FPSO mass 9,238 kg |
| M2 (10 pax, 362 km) | reserve margin +59.2 kg, FPSO mass 8,907 kg |
| Speeds at 1,830 m ISA+15 | V_LRC 163.5 kt, V_BR 150.0 kt, V_BE 90.0 kt (f 2.92 m², ADR 0020 and 0037) |
| Installed ratings at SL ISA+15 | MCP 3,083 kW, TOP 3,391 kW, OEI 30 s 2,112 kW |
| OEI hover at the M1 FPSO mass | +13.5 kW margin (0.6 %) with the RFP rating rule (static limit 9,301 kg) — the tightest constraint; −214 kW with the type-certificate rating |

## 1. Mission and requirements

| Value | Status | Note |
|---|---|---|
| ISA+15 °C for every segment | RFP §2.3 | |
| Passenger 115.6 kg with baggage; crew 2 × 90.7 kg | RFP §2.3 | the Table XX footnote adds to 115.7 kg (102.1 + 13.6); we keep 115.6 and split it 102.0 + 13.6 |
| M1 16 pax, 193 km; M2 362 km, most pax that fit | RFP §2.3 | M2 flies 10 pax |
| Cruise 1,830 m, reserve 915 m; descent 120 KTAS at 152 m/min | RFP §2.3 | |
| 1 min TOP per take-off/landing; 15 min at 10 % MCP on the FPSO | RFP §2.3 | |
| Reserve: 50 km at V_BR + 30 min at V_BE | RFP §2.3 | |
| TOP = 1.10 MCP, OEI 30 s = 1.37 MCP, installation loss 4.5 % | RFP §6 (DDN) | overrides the lecture TOP ≈ MCP/0.86 |
| D-value ≤ 20.88 m; deck mass ≤ 12,000 kg; OEI touchdown ≤ 0.91 m/s | RFP §2.2, §2.4 | D-value 20.10 m (tail rotor 0.45 m to port, ADR 0017); 20.80 m study costs MGW (ADR 0016) |
| V_LRC at 99 % of the best specific range | RFP §3 | |
| Fleet: 200 pax/day, 12 h day, 40 min airport turn | RFP §2.4 | 9 aircraft |

## 2. Atmosphere, fuel and constants

| Value | Status | Note |
|---|---|---|
| g = 9.80665 m/s² | Source [NIST2008SP811] | exact |
| R = 287.05 J/(kg K), γ = 1.4, ISA SL 288.15 K / 101,325 Pa | Source / Rev2 | |
| Jet A-1 density 0.81482 kg/L | Rev2 | value at 15 °C |

## 3. Propulsion

| Value | Status | Note |
|---|---|---|
| 2 × GE CT7-8A6, MCP 1,736 kW, 245.9 kg | Source [EASA2023CT7] | only engine positive at 12 t under the RFP rating rule (+48 kW) |
| Power lapse P/P0 = (1 − 1.07Δθ − 5.4Δθ²)(1 + 1.14Δδ + 0.2Δδ²) | Lecture [UUM527E-Systems, p. 9] | 0.930 at SL, 0.772 at 1,830 m (Rev3.2 team values 0.96 / 0.883) |
| MCP SFC 0.452 lb/(shp h) | Source [GE2004T700T6A] | T700/T6A1 value used as CT7-family proxy; no CT7-8A6 SFC is published |
| Part-load shape w/w0 = 0.20 + 0.80 q, referred δ√θ | Source [Johnson2012NDARC, Fig. 18-1] | |
| Team linear law 95 kg/h + 0.29 kg/kWh | Team | sensitivity only |
| Driveline efficiency 0.97; accessories 45 kW | Rev2 | 45 kW = starter-generators on the engines and hydraulic pumps on the gearbox accessory pads (team estimate), 2 % of the hover power; about 65 hp = 48 kW is expected for the UH-60A [Bousman2001]; see sensitivities |

## 4. Main rotor and aerodynamics

| Value | Status | Note |
|---|---|---|
| 6 blades, R 8.20 m, 244 rpm (tip 210 m/s) | Team | Rev2 sizing choice; 248 rpm until Rev. 3.9, 244 rpm gives back the hover margin that the wider cowling costs (ADR 0037) |
| Twist −18°, c_e 0.49 m, taper 0.68 from 0.75R, root cut 0.20R | Team | Rev3 blade sweep (ADR 0003) |
| UH-60A airfoil layout, SC1095 / SC1094 R8 Clmax | Source [Bousman2003] | NACA 0012 [Leishman2006, Fig. 7.47] and a thin 8 % tip section (Prouty Figs. 6.18, 6.28, read again on 2026-12-30) evaluated and rejected (ADR 0012) |
| Tip: 20° sweep and 20° anhedral from 0.929R | Source [Guillet1984; Robinson2008BERPIV] | ADR 0012; M_n at V_LRC 163 kt 0.807 vs M_dd 0.814 (0.9 % below; ADR 0020) |
| Anhedral hover credit: induced power × (1.02)^-1.5 | Source [Sikorsky1987RD] | UH-60A flight test, +2 % GW; hover only (the NTRS record names no authors) |
| Drag-divergence Mach 0.814 (SC1095) / 0.798 (SC1094 R8) | Bousman (2003) | replaces the Rev2 value 0.85; with the swept tip M_n 0.807 at V_LRC |
| CD0 0.0095, CD2 0.011 | Rev2 | +10 % leaves every requirement met (section 10) |
| κ hover 1.055, κ forward 1.16, wake skew 0.46 | Rev2 | skew: more inflow aft [Leishman2006, Eq. 3.175]; published models give more (Drees 0.88 at V_LRC), small effect (ADR 0029) |
| Flap/lag hinge 0.382 m (UH-60A scaled), mast tilt 4.5° fwd | Team | |
| Hub 4.55 m above ground, flapping stop 10° | Team | ADR 0007, 0.27 m gap to the roof and cowling at the stop |
| No tip masses; blade inertia uniform from the hinge | Team | ADR 0008; J = 10,981 kg m², J/(mR²) 0.0169 |
| Flat-plate area 2.92 m² (rear × 4.1/3.4, side 9.0) | Source [Prouty1990, Ch. 4; Johnson2013, §8.6] | component build-up × 1.20, `core/drag.py` (ADR 0020); was 3.4 m² team value and 2.82 m² with the narrow cowling |
| Hover download 5 % of weight, gone by 25 m/s | Strips of the drawn plan area give 4.7–5.0 % [Prouty1990, Ch. 4] | adopted in Rev3.9 (ADR 0034; 3 % before); about 26 kW per 1 % at the M1 approach mass |
| Climb power factor 1.12 | Rev2 | climb efficiency 0.89 against 0.91 of Prouty; +10 % adds 1 kg |

## 5. Tail rotor

| Value | Status | Note |
|---|---|---|
| Ø3.38 m, 4 blades, 1,200 rpm, c 0.26 m | Team | Ø from the yaw sweep (ADR 0003) |
| FM 0.70 at R 1.55 m; fin effectiveness 0.75 | Team | 0.75 limits the calm hover at MGW to about 980 m; 0.85 gives 1,910 m (ADR 0029) |
| Tip gap to main rotor ≥ 0.30 m; tail arm 10.20 m | Team | |
| Hub z 3.10 m; bumper at x 17.30 m, z 1.33 m: first contact 8.3° ≥ 8°, disc 8.9° | Source | Prouty1990 Ch. 10 flare angle (ADR 0010) |
| Rigid gear: oleo stroke and tyre deflection not modelled | Team | stated on the clearance slide (ADR 0010) |
| Rotor plane 0.45 m to port: 0.10 m clear of the boom; stabiliser 0.16 m outside the disc | Team | geometric check `tail_rotor_gaps_m` (ADR 0017) |
| Tricycle gear kept; taildragger mains 16° ahead of the fwd CG would tilt the cabin 6.6° | Source | Gudmundsson2014 §13.3.2: 15 or 16° at the forward, 25° at the aft CG (ADR 0017) |

## 6. Weights and balance

| Value | Status | Note |
|---|---|---|
| Empty mass from the AFDD group equations | Source [Johnson2012NDARC, §19] | RSS equation error 121.2 kg |
| n_z 3.5, factor of safety 1.5 | Source [EASACS29] | CS 29.337, 29.303 |
| Crash 0.06, gear retraction 0.08 / crash 0.14, air induction 0.3, hydraulics 0.4 | Source [Johnson2012NDARC] | NDARC typical values |
| Fixed items at the middle of NDARC Table 19-20 ranges | Team | cockpit controls 112.5 lb, AFCS 117.5 lb, hydraulic equipment 175 lb |
| Plumbing K0 150 lb (pressure refuelling) | Team | offshore |
| Fuel tank design capacity 2,430 L | Team | weight-equation input; needs 2,367 L, the cells hold 2,404 L usable (ADR 0024) |
| Body, cabin and seat stations | Team | loaded CG band 6.534–6.705 m; 6.807 m at minimum weight |
| Seat 0.44 × 0.46 m, 0.89 m pitch, aisle ≥ 0.51 m | Team; CS 29.815 [EASACS29] | aisle 0.52 m, 4 seats 2.32 m of 2.55 m (ADR 0016) |
| Empty/MGW 0.66 vs fleet | Web (manufacturer) | H175 O&G 4,701/7,800 kg = 0.60; S-92A 0.57–0.60 (7,104 kg base empty on 12,564 kg GW-kit MTOW; 7,212 kg offshore on 12,020 kg); heavier than the fleet |
| Materials: AFDD technology factor 1 | Source [Johnson2012NDARC, §19] | fleet-average (metal, early composite) structure, no composite credit; Systems lecture asks for proven technology [UUM527E-Systems] |
| Blade 77.9 kg vs UH-60A ≈ 96 kg | Source [Hamade1990TM4239] | 18 % lighter per area; Lock number 9.3 and KE/P checks pass |
| Drive train (NDARC) 1,033.2 kg = 10.7 % MGW | Source [Johnson2012NDARC, §19-7] | lecture transmission formula 974.7 kg: not underestimated |

## 7. OEI and safety

| Value | Status | Note |
|---|---|---|
| Static OEI hover limit | RFP §2.4 | 9,301 kg at 0 kt vs M1 approach 9,254 kg (DDN 6 rating); 8,504 kg with the type-certificate rating |
| Pilot recognition 1.0 s; NR floor 0.90 (CAT A energy screen) | Team | values from the struck §2.5; landing NR min 0.941 (M1) and 0.976 (M2) with the DDN 6 rating, 0.833 and 0.890 with the certificate rating (ADR 0028, Rev. 4.0 values) |
| Category A take-off: V_TOSS 24 m/s, forward acceleration 1.5 m/s² (1.2 m/s² on the 200 ft segment), climb-rate change ≤ 1.5 m/s², runway TDP height 10 m, vertical climb 1.5 m/s, rejected sink ≤ 2.5 m/s, run-on ≤ 10 m/s | Team | `core/cat_a_takeoff.py`; the TDP is the lowest one that meets 14 CFR 29.59-29.62; on the runway its speed also allows a stop after every earlier failure (ADR 0034) |
| Power after the 30 s: 110 % MCP of one engine | Team | below the 2-min rating of 126.3 % MCP (DDN 6, Brief Rev. 2), so conservative; the course copy of the Brief gives no 2-min rating |
| No wind, no ground effect, no gear drag, point mass, controls held for 1.0 s | Team | H-V diagram not calculated |

## 8. Out of scope (ADR 0008)

Course brief strikes §2.5 (graduate rotor task) and §2.6: 1-s rotor droop, tip masses, elastic
modes and the fan plot are not part of the sizing. The lag whirl frequencies for ground resonance
are computed (ADR 0012); the gear/damper check is not. Mast bending has a hand check only (`docs/input-audit.md`, finding 7).

## 9. Lecture cross-checks

The tables were first run on Rev. 3.3 (straight tip); that column is kept as the record of the check.
The Rev. 3.4 tip lowers MGW hover power by 2.4 % (κ_eff 1.107 → 1.075). Rows that carry a Rev. 3.8
value say so, and `output/review.json` holds the current results.

Rev. 4.0 changes no result in the last column. Its values: tip speed 209.5 m/s (book minimum about 207 m/s), rotor energy 3.58 MJ or
1.61 s of hover power, figure of merit 0.745, f 2.92 m², V_LRC 163.5 kt, power-limited V_max 194 kt at sea level and 188 kt at 1,830 m
(rotor limit 173 kt), hover ceilings 2,912 m (TOP) and 2,309 m (MCP), best climb 16.9 and 11.9 m/s, tail rotor 10.6 % of the main
rotor power in hover. Stall-free load factor at V_LRC, 1,830 m: 1.05, a bank of 17°; 1.15 g is stall-free to 140 kt.

Role-table coverage (course roles and Design Brief): concept and cost, rotor sizing and power, layout and CG, engine/transmission/fuel, point and mission performance with OEI and autorotation, GA and interfaces, and systems (landing gear in our deck; fuel, hydraulics, flotation and avionics on the team deck slides 44-47). Stability is kept at trim and CG level, not dynamic modes.

| Check | Lecture | Rev. 3.3 | Result |
|---|---|---|---|
| Power lapse | Systems p. 9 | used in the model | adopted |
| Installation loss | 3–5 % | 4.5 % (RFP) | consistent |
| Fuel flow at V_LRC cruise | K_lin 0.157 kg/(h hp), idle 125 kg/h per engine | CT7 law | lecture +1.4 % fuel flow |
| Drive train | up to 30 % MTOW, avoid underestimation | 10.6 % | above the lecture formula |

Book cross-checks (ADR 0009). Values at 248 rpm; KE = ½ I Ω²
= ½ × 11,101 × (212.96 / 8.2)² = 3.74 MJ (Rev. 4.0: ½ × 10,981 × (209.52 / 8.2)² = 3.58 MJ).

| Check | Book | Rev. 3.3 | Result |
|---|---|---|---|
| Tip speed, noise limit | ≤ 750 ft/s (229 m/s) [Prouty1990, Ch. 10] | 213 m/s (699 ft/s) | pass |
| Advancing-tip Mach | ≤ 0.92, the upper book value [Prouty1990, Ch. 10]; 5–10 % above section M_crit tolerable [Johnson2013, §8.4] | 0.87 at V_LRC, 1,830 m ISA+15; 1.07 × tip M_dd 0.814 before sweep | pass |
| Advance ratio | μ ≤ 0.5 [Johnson2013, §8.4; Prouty1990]; μ 0.40 is a guide for the maximum speed [Seddon2011, §6.8] | 0.40 at V_LRC, 0.46 at V_max 190 kt (1,830 m), 0.47 at V_max 195 kt (SL) (ADR 0023) | below 0.5; V_max is above the guide, so vibratory loads are open |
| Drag area f | 0.93–4.65 m² [Leishman2006, §5.4]; f = k (W/1000 lb)^⅔ ft², k 2.5 low-drag to 9 old [Johnson2013, §8.6]; hub 25–50 % of f | 2.82 m² from the Prouty Ch. 4 build-up (k = 3.96; f/A = 0.013; hub 43 %) | adopted in Rev3.8 (ADR 0020) |
| Forward induced factor κ | 1.15–1.25 [Leishman2006, §5.4] | 1.16 | pass |
| Stored energy, hover time KE/P_hover | ≥ 0.75 s twin, ≥ 1.5 s single [Prouty1990, Ch. 10] | 1.68 s (P = 2,225 kW) | pass without tip masses |
| KE/P level flight | 2–3 s [Johnson2013, §8.5] | 2.30 s (P = 1,627 kW at 135 kt) | pass |
| Rotor time constant 2 KE/P | 1.5 s (heavy) to 4 s (light) [Leishman2006, §5.6] | 3.37 s (hover) | pass |
| Flap frequency, articulated | 1.02–1.04/rev [Johnson2013, §8.1] | 1.036/rev | pass |
| Tail arm | slightly more than R [Johnson2013, §8.1] | 10.2 m vs R 8.2 m | pass |
| Blade aspect ratio outboard of hinge | ≥ 12 [Prouty1990, Ch. 10] | (8.2 − 0.38) / 0.52 = 15.0 | pass |
| Twist | −8° to −14° typical in 1990 [Prouty1990, Ch. 10] | −18° | outside; kept: modern UH-60A-type layout, Rev3 twist sweep |
| Tail-rotor diameter trend | D_TR/D_MR = 1/(7.15 − 0.27 DL) [Prouty1990, Fig. 10.8] | 0.206 vs 0.217 | 5 % small; yaw sweep sizes it |
| Tail-down (flare) angle | ≥ 8° [Prouty1990, Ch. 10] | bumper 8.3°, tail-rotor disc 8.9° (was 6.4°), rigid gear | fixed, ADR 0009/0010 |
| Tail-rotor power share | 3–5 % cruise, up to 20 % at the envelope edge [Leishman2006, §5.4.7] | 10.4 % in hover | pass |

Performance cross-check (ADR 0010). Independent closed-form recomputation; hover at MGW,
SL ISA+15 (ρ 1.1644); power curve at the cruise mid-mass 9,455 kg, 1,830 m ISA+15.

| Check | Book | Rev. 3.3 | Result |
|---|---|---|---|
| Ideal hover power T^1.5/√(2ρA) | [Leishman2006, Ch. 2] | 1,377.9 kW, same as the model (Rev. 3.9: 1,410 kW) | pass |
| Hover κ_eff = P_i / P_ideal | ≈ 1.15 [Seddon2011, Ch. 7; Leishman2006] | 1.107 (BEMT with tip loss × 1.055); Rev. 3.9: 1.075 | 4 % optimistic vs generic κ, but 4.3 to 7.6 % more power than UH-60A flight tests at our C_T/σ (`core/hover_validation.py`, ADR 0035); OEI hover is the only sensitive margin |
| Figure of merit | 0.7–0.8 good rotors [Leishman2006, Ch. 2] | 0.72 (0.70 with κ 1.15); Rev. 3.9: 0.739 | pass |
| Overall efficiency P_MR / P_installed in hover | 0.84–0.87 [Johnson2013, §7.1.1] | 0.861 | pass |
| Tail power share in hover | 10–15 % [Seddon2011, Ch. 7] | 10.4 % | pass, low edge |
| Tail power share in cruise | 3–5 % [Leishman2006, §5.4.7] | 8.8 % at V_mp, 9.3 % at 120 kt | above: conservative |
| Level-flight power P_i + P_0 (1 + 4.65 μ²) + ½ ρ f V³ | [Seddon2011, eq. 7.9] with κ 1.16, C_D0 0.0095, f 2.82 m² | model 6–7 % above the closed form at 40–160 kt (BEMT profile drag higher) | consistent, conservative |
| V_mp, V_BR (tangent), V_LRC (99 % SR) | [Johnson2013, §7.2; Leishman2006, Ch. 5] | 86 / 144 / 155 kt from an independent sweep vs model 87.5 / 142.5 / 155.9 kt (Rev3.3, f 3.4 m²; Rev3.8 model 90 / 152.5 / 165.4 kt) | pass |
| Forward climb ΔP/W at V_mp | [Johnson2013, eq. 5.19]; climb efficiency 91 % [Prouty1990, Ch. 3] | factor 1.12 (efficiency 0.89); mission climb 14.2 m/s at 915 m, MCP | pass |
| Descent relief W V_d | same energy relation, climb and descent alike [Johnson2013, §7.2.3] | same factor 1.12 | consistent |
| Vertical climb ΔP ≈ T V_c/2 at low rates | [Johnson2013, eq. 4.28; Leishman2006, Ch. 5] | not used in the mission | — |
| Max rate of climb, MGW, MCP | ΔP/W at V_mp (`point_performance`) | 17.0 m/s at 85 kt SL, 12.0 m/s at 90 kt at 1,830 m (ISA+15) | engines sized by OEI: large AEO excess |
| HOGE ceiling, MGW ISA+15 | P_av = P_hover [Johnson2013, §7.2.5] | 2,960 m TOP, 2,350 m MCP | indicative (lapse law fitted below 2 km) |
| Service ceiling, MGW ISA+15 | ROC 0.3 m/s [UUM527E-8] | above the 6,000 m search top (5,990 m at 100 ft/min) | lapse extrapolated; not a design claim |
| Forward autorotation R/D | V_d = P_level/W at V_mp [Johnson2013, §7.2.3; Prouty1990, Ch. 3] | 12.2–12.5 m/s (2,400–2,450 ft/min) | high, as DL 45.5 kg/m² implies |
| V_max, MGW, MCP (power limit) | P_req = P_MCP | 195 kt SL, 190 kt at 1,830 m | power limit only; at 1,830 m the rotor reaches its stall limit first, at 184 kt (ADR 0023) |
| Vertical autorotation R/D | ≈ 1.97 v_h [Prouty1990, Ch. 2] | 28 m/s (v_h 14.2 m/s) | reference only |
| Lowest tip speed | ≈ 207 m/s (680 ft/s) [Leishman2006, §6.4.2] | 213 m/s | pass |
| Solidity | 0.06–0.12 [Leishman2006, §6.4.3] | 0.097 geometric, 0.114 thrust-weighted | pass |
| Mean lift coefficient 6 C_T/σ | 0.4–0.7 [Leishman2006, §6.4.3] | 0.47 (σ_e), 0.55 (σ_geo), MGW hover | pass |
| No stall at 1.15 g (30° bank), MGW | civil minimum [Leishman2006, §6.4.3] | stall-free to 152 kt at 1,830 m ISA+15; at V_LRC 165 kt the stall-free limit is 1.09 g (24° bank) | bank limit 24° at V_LRC, 1,830 m (ADR 0012) |
| Advancing-tip Mach limit 0.92 | upper book value [Prouty1990, Ch. 10] | V = 0.92 a − ΩR at ISA+15: 210 kt SL, 198 kt at 1,830 m, above the power-limited V_max 195 / 190 kt; −40 °C at SL: 133 kt | pass on the design day; a cold day needs a speed limit (ADR 0023) |
| Ground resonance | lag modes [Seddon2011, §4.4.6] | regressive 3.0 Hz, progressive 5.3 Hz (ν_ζ 0.27/rev, 4.13 Hz rotor) | gear and dampers must keep body modes off 3 Hz (not analysed) |

## 10. Sensitivities (Rev. 4.0, sized again for each change)

| Change | ΔMGW (kg) | OEI M1 hover (kW) | M2 margin (kg) |
|---|---|---|---|
| Base | 0 | +13.5 | +59.2 |
| Flat-plate area +10 % | +31.9 | +7.7 | +39.5 |
| CD0 +10 % | +24.4 | −27.4 | +47.4 |
| Driveline efficiency 0.95 | +18.0 | −33.2 | +50.3 |
| κ forward +5 % | +11.9 | +11.2 | +55.2 |
| Accessories 60 kW | +9.0 | −3.3 | +54.9 |
| Hover download 7 % | +0.2 | −38.6 | +59.1 |
| κ hover +5 % | 0.0 | −72.0 | +59.2 |
| Tail-rotor figure of merit 0.63 | +7.7 | −8.5 | +55.2 |
| Empty mass +100 kg | +119.8 | −21.1 | +56.3 |
| Fixed systems at the top of the NDARC range | +119.5 | −21.0 | +56.3 |
| Fuel flow at GE part-power SFC (× 1.112) | +167.9 | −21.3 | −11.2, so 9 pax |

`scripts/input_audit.py` gives these rows and the rest of the 20 changes (`docs/input-audit.md`). The sizing is robust: except
for the fuel flow, the empty mass and the fixed systems, no single change moves MGW by more than 0.4 %. The OEI hover margin at the M1 FPSO mass is
not robust: nine of the 20 changes make it negative. The GE part-power SFC is the largest
single risk: MGW +1.7 % (9,837 kg) and M2 loses a passenger. `core/fuel_audit.py` gives 9,830 kg for the same case,
because there the fuel pipes keep the size of the design flow.

## 11. Open items

- OEI hover margin +13.5 kW (RFP rating rule) rests on the anhedral credit (one flight test on another rotor);
  nine single input changes make it negative (section 10). With the type-certificate 30 s rating it is −214 kW.
- At V_LRC, 1,830 m ISA+15 the stall-free limit is 1.05 g (17° bank); 1.15 g is stall-free to
  140 kt. Flight-manual bank limit, or more solidity.
- Static stability (`core/static_stability.py`, ADR 0031): fixed controls, constant speed, 1,830 m ISA+15. Without
  help the aircraft is unstable in pitch at most speeds; neutral stability needs up to 7.5 m² of stabiliser at a
  fixed CG. A heavier tail moves the CG aft; the re-sized study (ADR 0032) gives +80 kN m/rad at 3.0 m², +44 at
  4.0 m² and +17 at 5.0 m². The design uses 4.0 m² (ADR 0037), and the flight control system must survive a failure.
- Dollar estimate (`core/cost.py`): 10 % optional equipment [HarrisScully1998], prices × 2.17 from 1994 to 2025
  [BLSCPIU2025], fuel 2.114 US$/gal [EIAJetFuel2025]; an extra, not the cost result of the Brief.
- Gear drop (`core/gear_drop.py`): stroke 0.25 m (team), strut efficiency 0.80 [PolyULandingGear], rigid tyre.
- Gear is rigid in the clearance check: the tail-bumper margins (0.3° above 8°, 0.6° to the tail-rotor disc) need
  the real oleo stroke.
- Swept tip: M_n at V_LRC 0.807 is 0.007 below M_dd 0.814 (section 4, ADR 0020); over the whole disc the
  largest excess is 0.001 (ADR 0023). The aerodynamic-centre shift and pitch-link loads need C_m
  data (not modelled).
- V_max is above the μ 0.40 guide for the maximum speed; vibratory loads there are not computed (ADR 0023).
- CT7-8A6 SFC is a T700 proxy; GE's part-power value for the class is 11.2 % above the model's
  cruise SFC [Donohie1986ERF]. Re-closed at that SFC: MGW 9,670 to 9,838 kg, M2 9 pax (section 10).
- Maintenance: CTM model gives $934 per flight hour (1994 $, a parts-and-labour cost index)
  [Johnson2012NDARC; HarrisScully1998];
  MH/FH from comparable types: H175 1.2, scheduled tasks only [AirbusH175Brochure, p. 11]; S-92 fleet
  average 2.5, wider scope [Sikorsky2006CSARX]. Neither is a figure for our design.
- Ground resonance: regressive lag mode 3.0 Hz computed, the gear/damper check is not done; mast
  bending has a hand check only (`docs/input-audit.md`).
- Ditching: float volumes from `core/ditching.py`, in fresh water with 25 % excess buoyancy [FAAAC29-2C];
  raft mass 48 kg [SurvitecHeliraft]; anti-inversion floats (40 kg) are a team allowance without a
  published value (whole S-76 float system: 52 kg [FAA1996Ditching]). The float pack (34:1, one 1981
  system) fills its bay to about 2 % and needs a supplier quote (ADR 0024).
- Door: the surround at frame F4 (111.5 kg, inside the maturity allowance) has no check of joints, fatigue,
  lateral-torsional buckling or crash loads. The sill is 190 mm below the sponson top, so an outside sliding
  door cannot run aft; the door type is open (ADR 0025).
