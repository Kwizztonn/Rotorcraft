# Assumption register — Rev. 3.3 (sizing frozen, 7 Dec 2026)

Every value the sizing uses, where it comes from and how much it matters. The code values live in
`src/rotorcraft/common/constants.py`; citation keys refer to `docs/references.bib`. The decision to
freeze the sizing is ADR 0008.

**Status**: **RFP** = fixed by the Bell/VFS 44th SDC RFP [BellVFS2026RFP];
**Source** = taken from a cited document; **Lecture** = UUM 527E course notes; **Team** = team
judgement (no source, change only with a reason); **Rev2** = team calibration carried over from the
25 Nov 2026 package and protected by golden tests.

## Baseline result

| Item | Rev. 3.3 |
|---|---|
| MGW / empty / usable fuel | 9,650.8 kg / 6,336.5 kg / 1,976.9 kg (2 × 1,213 L) |
| M1 (16 pax, 193 km) | reserve margin 0.0 kg (sizing case), FPSO mass 9,199 kg |
| M2 (10 pax, 362 km) | reserve margin +26.0 kg, FPSO mass 8,849 kg |
| Speeds at 1,830 m ISA+15 | V_LRC 155.9 kt, V_BR 142.5 kt, V_BE 87.5 kt |
| Installed ratings at SL ISA+15 | MCP 3,083 kW, TOP 3,391 kW, OEI 30 s 2,112 kW |
| OEI hover at the M1 FPSO mass | +14.5 kW margin (static limit 9,265 kg) — the tightest constraint |

## 1. Mission and requirements

| Value | Status | Note |
|---|---|---|
| ISA+15 °C for every segment | RFP §2.3 | |
| Passenger 115.6 kg with baggage; crew 2 × 90.7 kg | RFP §2.3 | |
| M1 16 pax, 193 km; M2 362 km, most pax that fit | RFP §2.3 | M2 flies 10 pax |
| Cruise 1,830 m, reserve 915 m; descent 120 KTAS at 152 m/min | RFP §2.3 | |
| 1 min TOP per take-off/landing; 15 min at 10 % MCP on the FPSO | RFP §2.3 | |
| Reserve: 50 km at V_BR + 30 min at V_BE | RFP §2.3 | |
| TOP = 1.10 MCP, OEI 30 s = 1.37 MCP, installation loss 4.5 % | RFP §6 (DDN) | overrides the lecture TOP ≈ MCP/0.86 |
| D-value ≤ 20.88 m; deck mass ≤ 12,000 kg; OEI touchdown ≤ 0.91 m/s | RFP §2.2, §2.4 | D-value 20.09 m |
| V_LRC at 99 % of the best specific range | RFP §3 | |
| Fleet: 200 pax/day, 12 h day, 40 min airport turn | RFP §2.4 | 10 aircraft |

## 2. Atmosphere, fuel and constants

| Value | Status | Note |
|---|---|---|
| g = 9.80665 m/s² | Source [NIST2008SP811] | exact |
| R = 287.05 J/(kg K), γ = 1.4, ISA SL 288.15 K / 101,325 Pa | Source / Rev2 | |
| Jet A-1 density 0.81482 kg/L | Rev2 | value at 15 °C |

## 3. Propulsion

| Value | Status | Note |
|---|---|---|
| 2 × GE CT7-8A6, MCP 1,736 kW, 245.9 kg | Source [EASA2023CT7] | only engine positive at 12 t under the RFP rating rule (+57 kW) |
| Power lapse P/P0 = (1 − 1.07Δθ − 5.4Δθ²)(1 + 1.14Δδ + 0.2Δδ²) | Lecture [UUM527E-Systems, p. 9] | 0.930 at SL, 0.772 at 1,830 m (Rev3.2 team values 0.96 / 0.883) |
| MCP SFC 0.452 lb/(shp h) | Source [GE2004T700T6A] | T700/T6A1 value used as CT7-family proxy; no CT7-8A6 SFC is published |
| Part-load shape w/w0 = 0.20 + 0.80 q, referred δ√θ | Source [Johnson2012NDARC, Fig. 18-1] | |
| Team linear law 95 kg/h + 0.29 kg/kWh | Team | sensitivity only |
| Driveline efficiency 0.97; accessories 45 kW | Rev2 | see sensitivities |

## 4. Main rotor and aerodynamics

| Value | Status | Note |
|---|---|---|
| 6 blades, R 8.20 m, 248 rpm (tip 213 m/s) | Team | Rev2 sizing choice |
| Twist −18°, c_e 0.49 m, taper 0.68 from 0.75R, root cut 0.20R | Team | Rev3 blade sweep (ADR 0003) |
| UH-60A airfoil layout, SC1095 / SC1094 R8 Clmax | Source [Bousman2003] | |
| Drag-divergence Mach 0.85 in the polar | Rev2 | Bousman gives 0.81 / 0.80; tip at V_LRC is past M_dd (open) |
| CD0 0.0095, CD2 0.011 | Rev2 | |
| κ hover 1.055, κ forward 1.16, wake skew 0.46 | Rev2 | |
| Flap/lag hinge 0.382 m (UH-60A scaled), mast tilt 4.5° fwd | Team | |
| Hub 4.55 m above ground, flapping stop 10° | Team | ADR 0007, 0.24 m roof gap at the stop |
| No tip masses; blade inertia uniform from the hinge | Team | ADR 0008; J = 11,101 kg m², J/(mR²) 0.0171 |
| Flat-plate area 3.4 m² (rear 4.1, side 9.0) | Team | |
| Hover download 3 % of weight, gone by 25 m/s | Rev2 | |
| Climb power factor 1.12 | Rev2 | |

## 5. Tail rotor

| Value | Status | Note |
|---|---|---|
| Ø3.38 m, 4 blades, 1,200 rpm, c 0.26 m | Team | Ø from the yaw sweep (ADR 0003) |
| FM 0.70 at R 1.55 m; fin effectiveness 0.75 | Team | |
| Tip gap to main rotor ≥ 0.30 m; tail arm 10.20 m | Team | |
| Hub z 3.10 m; bumper at x 17.30 m, z 1.33 m: first contact 8.3° ≥ 8°, disc 8.9° | Source | Prouty1990 Ch. 10 flare angle (ADR 0010) |
| Rigid gear: oleo stroke and tyre deflection not modelled | Team | stated on the clearance slide (ADR 0010) |

## 6. Weights and balance

| Value | Status | Note |
|---|---|---|
| Empty mass from the AFDD group equations | Source [Johnson2012NDARC, §19] | RSS equation error 119.1 kg |
| n_z 3.5, factor of safety 1.5 | Source [EASACS29] | CS 29.337, 29.303 |
| Crash 0.06, gear retraction 0.08 / crash 0.14, air induction 0.3, hydraulics 0.4 | Source [Johnson2012NDARC] | NDARC typical values |
| Fixed items at the middle of NDARC Table 19-20 ranges | Team | cockpit controls 112.5 lb, AFCS 117.5 lb, hydraulic equipment 175 lb |
| Plumbing K0 150 lb (pressure refuelling) | Team | offshore |
| Fuel tank design capacity 2,430 L | Team | needs 2,426 L |
| Body, cabin and seat stations | Team | CG band 6.515–6.710 m |
| Empty/MGW 0.66 vs fleet | Web (manufacturer) | H175 O&G 4,701/7,800 kg = 0.60; S-92A 0.57–0.60 (7,104 kg base empty on 12,564 kg GW-kit MTOW; 7,212 kg offshore on 12,020 kg); heavier than the fleet |
| Materials: AFDD technology factor 1 | Source [Johnson2012NDARC, §19] | fleet-average (metal, early composite) structure, no composite credit; Systems lecture asks for proven technology [UUM527E-Systems] |
| Blade 78.7 kg vs UH-60A ≈ 96 kg | UNVERIFIED (NASA report, 1990) | 17 % lighter per area; Lock number 9.2 and KE/P checks pass |
| Drive train (NDARC) 1,023.8 kg = 10.6 % MGW | Source [Johnson2012NDARC, §19-7] | lecture transmission formula 974.7 kg: not underestimated |

## 7. OEI and safety

| Value | Status | Note |
|---|---|---|
| Static OEI hover limit | RFP §2.4 | 9,265 kg at 0 kt vs M1 FPSO 9,199 kg |
| Pilot recognition 1.0 s; NR floor 0.90 (CAT A energy screen) | Team | values from the struck §2.5; NR min 1.0 at both FPSO masses |

## 8. Out of scope (ADR 0008)

Course brief strikes §2.5 (graduate rotor task) and §2.6: 1-s rotor droop, tip masses, elastic
modes and the fan plot are not part of the sizing. Ground resonance and mast bending are not
checked.

## 9. Lecture cross-checks

Role-table coverage (course roles and Design Brief): concept and cost, rotor sizing and power, layout and CG, engine/transmission/fuel, point and mission performance with OEI and autorotation, GA and interfaces, and systems (landing gear in our deck; fuel, hydraulics, flotation and avionics on the team deck slides 44-47). Stability is kept at trim and CG level, not dynamic modes.

| Check | Lecture | Rev. 3.3 | Result |
|---|---|---|---|
| Power lapse | Systems p. 9 | used in the model | adopted |
| Installation loss | 3–5 % | 4.5 % (RFP) | consistent |
| Fuel flow at V_LRC cruise | K_lin 0.157 kg/(h hp), idle 125 kg/h per engine | CT7 law | lecture +1.4 % fuel flow |
| Drive train | up to 30 % MTOW, avoid underestimation | 10.6 % | above the lecture formula |

Book cross-checks (ADR 0009). Values from `output/review.json`; KE = ½ I Ω²
= ½ × 11,101 × (212.96 / 8.2)² = 3.74 MJ.

| Check | Book | Rev. 3.3 | Result |
|---|---|---|---|
| Tip speed, noise limit | ≤ 750 ft/s (229 m/s) [Prouty1990, Ch. 10] | 213 m/s (699 ft/s) | pass |
| Advancing-tip Mach | ≤ 0.92 [Prouty1990, Ch. 10]; 5–10 % above section M_crit tolerable [Johnson2013, §8.4] | 0.86 at V_LRC, 1,830 m ISA+15; 1.06 × tip M_dd 0.814 | pass |
| Advance ratio | μ ≤ 0.5 [Johnson2013, §8.4; Prouty1990] | 0.38 at V_LRC | pass |
| Drag area f | 0.93–4.65 m² [Leishman2006, §5.4]; f = k (W/1000 lb)^⅔ ft², k 2.5 low-drag to 9 old [Johnson2013, §8.6] | 3.4 m² (k = 4.8; f/A = 0.016 vs 0.008–0.02) | pass, mid-range (floats, fixed gear) |
| Forward induced factor κ | 1.15–1.25 [Leishman2006, §5.4] | 1.16 | pass |
| Stored energy, hover time KE/P_hover | ≥ 0.75 s twin, ≥ 1.5 s single [Prouty1990, Ch. 10] | 1.68 s (P = 2,225 kW) | pass without tip masses |
| KE/P level flight | 2–3 s [Johnson2013, §8.5] | 2.30 s (P = 1,627 kW at 135 kt) | pass |
| Rotor time constant 2 KE/P | 1.5 s (heavy) to 4 s (light) [Leishman2006, §5.6] | 3.37 s (hover) | pass |
| Flap frequency, articulated | 1.02–1.04/rev [Johnson2013, §8.1] | 1.036/rev | pass |
| Tail arm | slightly more than R [Johnson2013, §8.1] | 10.2 m vs R 8.2 m | pass |
| Blade aspect ratio outboard of hinge | ≥ 12 [Prouty1990, Ch. 10] | (8.2 − 0.38) / 0.52 = 15.0 | pass |
| Twist | −8° to −14° typical in 1990 [Prouty1990, Ch. 10] | −18° | outside; kept: modern UH-60A-type layout, Rev3 twist sweep |
| Tail-rotor diameter trend | D_TR/D_MR = 1/(7.15 − 0.27 DL) [Prouty1990, Fig. 10.8, UNVERIFIED] | 0.206 vs 0.217 | 5 % small; yaw sweep sizes it |
| Tail-down (flare) angle | ≥ 8° [Prouty1990, Ch. 10] | bumper 8.3°, tail-rotor disc 8.9° (was 6.4°), rigid gear | fixed, ADR 0009/0010 |
| Tail-rotor power share | 3–5 % cruise, up to 20 % at the envelope edge [Leishman2006, §5.4.7] | 10.4 % in hover | pass |

Performance cross-check (ADR 0010). Independent closed-form recomputation; hover at MGW,
SL ISA+15 (ρ 1.1644); power curve at the cruise mid-mass 9,455 kg, 1,830 m ISA+15.

| Check | Book | Rev. 3.3 | Result |
|---|---|---|---|
| Ideal hover power T^1.5/√(2ρA) | [Leishman2006, Ch. 2] | 1,377.9 kW, same as the model | pass |
| Hover κ_eff = P_i / P_ideal | ≈ 1.15 [Seddon2011, Ch. 7; Leishman2006] | 1.107 (BEMT with tip loss × 1.055) | 4 % optimistic vs generic κ; OEI hover is the only sensitive margin |
| Figure of merit | 0.7–0.8 good rotors [Leishman2006, Ch. 2] | 0.72 (0.70 with κ 1.15) | pass |
| Overall efficiency P_MR / P_installed in hover | 0.84–0.87 [Johnson2013, §7.1.1] | 0.861 | pass |
| Tail power share in hover | 10–15 % [Seddon2011, Ch. 7] | 10.4 % | pass, low edge |
| Tail power share in cruise | 3–5 % [Leishman2006, §5.4.7] | 8.8 % at V_mp, 9.3 % at 120 kt | above: conservative |
| Level-flight power P_i + P_0 (1 + 4.65 μ²) + ½ ρ f V³ | [Seddon2011, eq. 7.9] with κ 1.16, C_D0 0.0095, f 3.4 m² | model 6–7 % above the closed form at 40–160 kt (BEMT profile drag higher) | consistent, conservative |
| V_mp, V_BR (tangent), V_LRC (99 % SR) | [Johnson2013, §7.2; Leishman2006, Ch. 5] | 86 / 144 / 155 kt from an independent sweep vs model 87.5 / 142.5 / 155.9 kt | pass |
| Forward climb ΔP/W at V_mp | [Johnson2013, eq. 5.19]; climb efficiency 91 % [Prouty1990, Ch. 3] | factor 1.12 (efficiency 0.89); mission climb 14.2 m/s at 915 m, MCP | pass |
| Descent relief W V_d | same energy relation, climb and descent alike [Johnson2013, §7.2.3] | same factor 1.12 | consistent |
| Vertical climb ΔP ≈ T V_c/2 at low rates | [Johnson2013, eq. 4.28; Leishman2006, Ch. 5] | not used in the mission | — |
| Max rate of climb, MGW, MCP | ΔP/W at V_mp (`point_performance`) | 16.7 m/s at 80 kt SL, 11.6 m/s at 85 kt at 1,830 m (ISA+15) | engines sized by OEI: large AEO excess |
| HOGE ceiling, MGW ISA+15 | P_av = P_hover [Johnson2013, §7.2.5] | 2,930 m TOP, 2,320 m MCP | indicative (lapse law fitted below 2 km) |
| Service ceiling, MGW ISA+15 | ROC 0.3 m/s [UUM527E-8] | above the 6,000 m search top (5,990 m at 100 ft/min) | lapse extrapolated; not a design claim |
| Forward autorotation R/D | V_d = P_level/W at V_mp [Johnson2013, §7.2.3; Prouty1990, Ch. 3] | 12.5–13.3 m/s (2,450–2,600 ft/min) | high, as DL 45.7 kg/m² implies |
| V_max, MGW, MCP (power limit) | P_req = P_MCP | 184 kt SL, 178 kt at 1,830 m | above V_NE-type limits; torque, drag divergence not applied |
| Vertical autorotation R/D | ≈ 1.97 v_h [Prouty1990, Ch. 2] | 27 m/s (v_h 13.9 m/s) | reference only |
| Lowest tip speed | ≈ 207 m/s (680 ft/s) [Leishman2006, §6.4.2] | 213 m/s | pass |
| Solidity | 0.06–0.12 [Leishman2006, §6.4.3] | 0.097 geometric, 0.114 thrust-weighted | pass |
| Mean lift coefficient 6 C_T/σ | 0.4–0.7 [Leishman2006, §6.4.3] | 0.46 (σ_e), 0.54 (σ_geo), MGW hover | pass |
| No stall at 1.15 g (30° bank), MGW | civil minimum [Leishman2006, §6.4.3] | stall-free to 145 kt (144 kt on the 2 kt grid of `point_performance`) at 1,830 m ISA+15 (150 kt at 9,455 kg), all speeds to 168 kt at SL; 4–6 % of the disc past c_l,max at V_LRC 156 kt | open: turns at V_LRC need ≤ 145 kt or a bank limit |

## 10. Sensitivities (re-sized each time; base MGW 9,650.8 kg)

| Change | ΔMGW (kg) | OEI M1 hover (kW) | M2 margin (kg) |
|---|---|---|---|
| Base | 0 | +14.5 | +26.0 |
| Flat-plate area +10 % | +33.6 | +8.5 | +4.7 |
| CD0 +10 % | +25.3 | −28.2 | +13.5 |
| Driveline efficiency 0.95 | +19.0 | −32.3 | +16.6 |
| κ forward +5 % | +11.6 | +12.2 | +21.3 |
| Accessories 60 kW | +9.2 | −2.3 | +21.5 |
| Hover download 5 % | −0.1 | −37.7 | +25.7 |
| κ hover +5 % | 0.0 | −70.7 | +26.0 |

The sizing (MGW) is robust: no single change moves it more than 0.4 %. The OEI hover margin at the
M1 FPSO mass is not: five of the seven changes make it negative.

## 11. Open items

- OEI hover margin +14.5 kW is within the model uncertainty (section 10); the generic book
  κ = 1.15 instead of the BEMT κ_eff 1.107 would make it negative.
- At 1,830 m ISA+15 a 30° bank (1.15 g) at V_LRC stalls 4–6 % of the disc (BEMT trim);
  stall-free to 145 kt at MGW. Turns at cruise altitude need a speed or bank limit, or more
  solidity.
- Gear is rigid: the tail-bumper margins (0.3° above 8°, 0.6° to the tail-rotor disc) need
  the real oleo stroke.
- Tip Mach at V_LRC is past the Bousman M_dd; a swept tip is the next step.
- CT7-8A6 SFC is a T700 proxy; the model's cruise SFC (0.294 kg/kWh) is 11 % below GE's
  part-power value for the class (0.328 kg/kWh) [Donohie1986ERF], so the fuel may be optimistic.
- Ground resonance and mast bending are not checked; CAD and renders still show the 4.05 m hub.
