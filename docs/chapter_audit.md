# Rev3.8 freeze audit: Design Brief first, textbooks second

Date: 2026-12-19 (round 20, ADR 0021). Numbers updated on 2026-12-29 to Rev3.9 (ADR 0034). This record stays at Rev3.9; the Rev4.0 values (ADR 0037) are in
`docs/assumptions.md` and no verdict changes with them.

## 1. Design Brief (governing constraint)

| Brief rule | Required | Rev3.9 | Status |
|---|---|---|---|
| §2.2 D-value, rotors turning | ≤ 20.88 m | 20.10 m | met |
| §2.2 mass on the FPSO deck | ≤ 12,000 kg | 9,185 / 8,857 kg (M1 / M2 arrival) | met |
| §2.3 M1: 16 pax, 193 km, no refuel | sets MGW | MGW 9,613.9 kg, reserve 0.0 kg | met |
| §2.3 M2: 362 km, full tanks | max pax | 10 pax, +64.1 kg | met |
| §2.3 profile: 1 min TOP at each take-off and landing, cruise at 1,830 m at V_LRC, descent 120 KTAS and 500 ft/min, 15 min at 10 % MCP on deck, reserve 50 km V_BR + 30 min V_BE at 915 m | ledger | every segment in `core.mission` | met |
| §2.4 yaw: 35 kt any direction, min and max GW | margin ≥ 0 | positive at every wind | met |
| §2.4 cyclic authority over the CG range | show | 6.3° aft flapping, ±10° stops | met |
| §2.4 OEI at the LDP, 30-s power, touchdown sink ≤ 0.9144 m/s | safe | lowest NR 94.6 % (M1) and 97.8 % (M2) with the DDN 6 rating (ADR 0028, 0034); 0.75 m/s is the chosen touchdown sink, an input | met (screen) |
| §2.4 ditching: floats, two rafts, upright and inverted egress | describe | 12.0 m³ floats (fresh water, AC 29-2C MG 10), roof floats | met (notional) |
| §2.4 fleet and cost factors | table | 9 aircraft; CTM 934 USD(1994)/FH; MH/FH from comparable types | met |
| DDN 6 ratings: TOP = 110 % MCP, 30-s OEI = 137 % MCP, 4.5 % installation loss | rule | 3,390.8 / 3,082.6 kW AEO; 2,111.5 kW one engine | met |
| DDN 1-6 bullets | covered | slides DDN 1-6; fuelling ports, boost pumps and cross-feed on the fuel-location slide (r01) | met |
| Table XX, SI and US units | 15 items | slide Table XX incl. blade inertia and c_e | met |
| §2.5 graduate rotor task | struck in course brief | - | out of scope |

## 2. Textbook chapters

Read in earlier rounds:

- Leishman Ch. 2, 3, 5
- Johnson Ch. 1, 3-8
- Prouty Ch. 3-6, 10 and App. B
- Seddon Ch. 6

Read in round 20:

- Prouty Ch. 2, 7, 8
- Seddon Ch. 2, 3, 4, 5, 7, 8
- Bramwell Ch. 1-6, 8
- Leishman Ch. 6, 7 and the appendix

Read in round 23: Prouty Ch. 1 (a scan, read through OCR, so single digits may be misread), the course lecture
notes, and keyword passes over the chapters listed above for the values below.

| Check (source) | Book value | Rev3.9 | Verdict |
|---|---|---|---|
| Hover figure of merit (Leishman Ch. 2-3) | 0.70-0.80 for good rotors | 0.74 | inside |
| Mean blade C_L = 6 C_T/σ (Seddon Ch. 3; Leishman) | 0.3-0.6 (0.4-0.7) | 0.47 | inside |
| Tip speed (Leishman Ch. 6) | ≥ 207 m/s, typical 200-230 | 213 m/s | inside |
| Disk loading (Leishman App. A) | Puma 443, UH-60 447 N/m² | 446 N/m² | on the class |
| MR/TR diameter ratio (Leishman App.) | 4.88 (UH-60) to 7.19 | 4.85 | UH-60 end |
| Tail-rotor power / MR hover power (Seddon Ch. 7) | 10-15 % | 10.4 % | inside |
| Hub share of the parasite drag (Johnson §8.6; Bramwell) | 25-50 % (pylon + hub 35-50 %) | 43 % | inside |
| V_max ≈ (P/ρf)^⅓ (Seddon Ch. 7) | 190 kt | 195 kt trimmed | +3 % |
| Profile-power factor k in (1 + k μ²) (Seddon Ch. 5) | 4.5-4.7 | 4.65 | inside |
| Hover roll attitude (Seddon Ch. 8; Bramwell eqs. 4.16-4.17) | 2-3° | 3.37-3.44° (force only 4.16°) | slightly above |
| Hinge offset, articulated (Seddon Ch. 8) | 3-4 % | 4.7 % | slightly above |
| Vortex-ring band (Prouty Ch. 2) | 0.23-1.25 v_h | 3.3-17.8 m/s descent | operating limit |
| Vertical autorotation descent (Prouty Fig. 2.13) | ≈ 2 v_h | 28 m/s; forward 12.2 m/s at 85 kt | operating limit |
| Tail-rotor drive torque (Prouty p. 116) | 2 × hover TR torque | 3,154 N·m (hover 1,577) | design value |
| Rotor-speed limits (Prouty Ch. 2) | +10-20 % / −20-30 % | OEI landing NR ≥ 94.6 % (DDN 6 rating) | inside |
| Shipborne touchdown sink (Seddon Ch. 7) | about 2 × land value | RFP 0.9144 m/s used | Brief governs |
| Blade twist (Prouty Ch. 1, 10) | usual −5° to −16°; −20° closest to ideal in hover | −18° | outside the usual range, chosen for hover |
| Maximum hover figure of merit (Prouty Ch. 1) | 0.75-0.80 | 0.74 | just below, conservative |
| Tip speed, tip Mach (Prouty Ch. 10) | < 750 ft/s, ≤ 0.92 | 699 ft/s, 0.87 at V_LRC | inside |
| Manoeuvre margin at cruise (Leishman §6.4) | 1.15 g or 30° bank | 1.09 g at V_LRC | below; a guide value, not in the Brief |
| Autorotation index (Prouty p. 363, twins) | 25 ft³/lb is enough | 28 ft³/lb | inside |
| Autorotation descent, twins (Prouty Ch. 10) | ≤ 3,500 ft/min | 2,400 ft/min at 85 kt | inside |
| 2nd and 3rd flap modes, vibration (Bramwell Ch. 8) | keep clear of 3Ω and 5Ω | not designed (§2.5 struck) | open, detail design |

## 3. Model edits made (outputs only, MGW unchanged)

- `flapping.hover_roll_min_deg` / `hover_roll_max_deg`: hub-moment hover roll.
- `hover.ops`: v_h, vortex-ring band, vertical autorotation, tail-drive design torque.
- `core.ops_limits.seddon_vmax_m_s`: the Seddon cross-check on the book-check slide.
