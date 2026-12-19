# ADR 0020: Parasite drag area from a component build-up (Prouty Ch. 4)

Date: 2026-12-19 · Status: accepted · Supersedes the team assumption f = 3.4 m² (Rev2)

## Context

Until Rev3.8 the forward flat-plate area was a team assumption, f = 3.4 m² (rearward 4.1 m²).
The cross-check in `docs/assumptions.md` §9 rated it "mid-range": Johnson's weight trend gives
k = 4.8, between current low-drag helicopters (2.5) and old designs (9).

Round 18 changed the airframe:

- The main gear now retracts.
- The aft body is faired to a 12.2° upsweep.
- The sponsons are larger.

The user asked for the book chapters to drive the design and performance numbers, not only to
check them. Prouty Ch. 4 ("Parasite drag in forward flight") gives a component procedure with a
worked example, and Johnson §8.6 gives the hub-drag scaling.

## Decision

`core/drag.py` builds f from the Rev3.8 geometry as f = Σ C_D S [Johnson2013, eq. 8.20], using
Prouty's procedure [Prouty1990, Ch. 4]. Values at 9,600 kg:

| Component | Basis | f (m²) |
|---|---|---|
| Fuselage | C_D 0.080 × A_F 8.02 m² (largest section 7.05 + cowling 0.97). Fig. 4.17, Bell UH-1 point at l/d 5; ours is l/d 5.41 | 0.642 |
| Cooling and leakage | +15 % of fuselage drag (Prouty: 10–20 %) | 0.096 |
| Sponsons | C_D 0.18 × 1.35 m². Fig. 4.19 nacelle drag at y/D = 0, because the sponsons touch the body | 0.243 |
| Main hub and shaft | 0.074 √W_lb ft² for single main rotors [Johnson2013, §8.6, after Keys and Rosenstein 1978] | 1.000 |
| Tail-rotor hub | 0.7 ft², Prouty example | 0.065 |
| Horizontal tail | q_t/q 0.75 × C_D 0.019 × 3.0 m², Prouty example | 0.043 |
| Vertical tail | 0.75 × 0.010 × 3.2 m², Prouty example | 0.024 |
| Rotor–fuselage interference | ΔC_D 0.018 × A_F, Fig. 4.25 at α = 0 | 0.144 |
| Exhaust and miscellaneous | 0.5 + 0.5 ft², Prouty example | 0.093 |
| Landing gear | retracted (ADR 0019) | 0 |
| **Subtotal** | | **2.350** |
| **× 1.20** | Prouty: "at least another 20 %" for items that grow in development | **2.820** |

Other rules that come with the build-up:

- The mast extension above the Rev3.1 hub (0.10 m²) stays a separate term.
- Rearward flight keeps the Rev2 team ratio, 4.1 / 3.4.
- The hub term uses `HUB_DRAG_DESIGN_MASS_KG = 9600`. A slow test keeps the closed MGW within 1 %
  of it. √W makes a 1 % mass error worth about 0.2 % of f.

## Checks

These checks are tests in `tests/test_drag.py`:

- **Hub share.** The hub is 43 % of the subtotal. Johnson gives 25–50 %.
- **Weight trend.** k = f / (W/1000 lb)^⅔ = 3.96. That is inside 2.5–9 and closer to the low-drag
  end, which fits retracted gear and a faired aft body.
- **Disk-area form.** f / πR² = 0.0134. Johnson gives 0.008 (low drag) to 0.020 (old).
- **Table 4.3 scale.** The UH-1B has 19.5 ft² at 9,500 lb. Ours is 30.4 ft² at 21,200 lb, and
  W^⅔ scaling from the UH-1B gives 33.3 ft².

## Consequences

Sizing re-closed, Rev3.8 values before → after:

| Quantity | Before | After |
|---|---|---|
| MGW | 9,676.41 kg | 9,613.66 kg |
| Empty mass | 6,361.02 kg | 6,354.10 kg |
| Usable fuel | 1,978 kg | 1,922 kg (2,359 L, still inside the 2 × 1,252 L sponson cells) |
| M2 10-pax margin | 25.5 kg | 64.1 kg |
| V_LRC at 1,830 m | 157 kt | 165 kt |
| V_BR | 145 kt | 152 kt |
| V_max, MCP, at 1,830 m | 179 kt | 190 kt |

- The speed grid now runs to 195 kt (was 170), because V_LRC passes the old top. The point
  performance curve now runs to 210 kt.
- **Swept-tip normal Mach.** At V_LRC the advancing-tip normal Mach of the swept tip is 0.819.
  That is 0.6 % above the SC1094 R8 M_dd of 0.814 [Bousman2003]. It is inside the 5–10 % above
  M_crit that Johnson §8.4 tolerates, and the BET polar carries the wave-drag rise.
- **Turn at V_LRC.** The stall-free turn at V_LRC is 1.09 g (24° bank), was 1.10 g. The 1.15 g
  civil turn needs about 146 kt. This is unchanged as an operating note.
- **Not modelled.** The hover download stays 3 % of weight, against Prouty's example of 4.2 %. His
  strip method needs the q/DL curve of Fig. 4.6, which was not digitised. This is recorded as an
  open item.

## Alternatives rejected

- **Keep 3.4 m².** It does not reflect the retracted gear or the faired aft body, and the user
  asked for the book method.
- **Johnson weight trend with k = 2.5 (1.79 m²).** That is a fleet best, not a component estimate
  of this airframe.
- **Prouty's hub procedure (5 ft² × 1.16 + shaft, × 1.15).** It needs the hub frontal area,
  which is not designed yet. The Keys and Rosenstein law is a function of weight only and gives
  more drag (10.8 vs about 7 ft²).
