# ADR 0012: Swept anhedral tip, airfoil candidates and the open review items

Date: 2026-12-08 · Status: accepted

## Context
Rev3.3 documented BERP, anhedral and Blue Edge tips but flew a straight tip, and only the
UH-60A airfoil layout (SC1095 / SC1094 R8) was in the model. The team asked to evaluate the tip
families and the airfoils in the Drive book chapters, switch if a candidate is better, and close
the nine gaps of the round-9 review (OEI margin, tip Mach past M_dd, 1.15 g stall at V_LRC,
systems and ditching, part-power SFC, MH/FH, ground resonance, CAD hub, V_max limits).

## Decision
- **Tip: 20° quarter-chord sweep and 20° anhedral from 0.929R** (`DESIGN_TIP`).
  - Sweep acts through the normal Mach number M cos Λ [Guillet1984]: at V_LRC the advancing
    tip drops from M 0.859 to M_n 0.807, below the SC1095 M_dd 0.814 [Bousman2003].
  - Anhedral gets a hover-only induced-power credit (1 + 0.02)^-1.5 = 0.971 from the UH-60A
    anhedral-cap flight test (+2 % hover gross weight at constant main-rotor power; no
    level-flight difference) [Sikorsky1987RD]. The 20° angle is the BERP III value; BERP IV
    went to 25° [Robinson2008BERPIV].
  - Result at MGW: hover 2,225 → 2,172 kW (FM 0.719 → 0.736), V_LRC power −8 kW.
- **Not adopted:**
  - BERP: proprietary planform; its gains cannot be separated from its airfoils.
  - Blue Edge: designed for BVI noise [Airbus2021SPN3684]; no performance claim to model.
  - NACA 0012 only: C_l,max(0.4) 1.10 and M_dd 0.765 [Leishman2006, Fig. 7.47]; stall ratio
    at V_LRC 0.96 vs 0.89 and the tip past M_dd. Worse on both.
  - Thin 8 % tip section from 0.95R: estimate from Prouty Figs. 6.18 and 6.28 [Prouty1990]
    (UNVERIFIED reading). Better M_dd margin, but stall ratio 0.94 at V_LRC; the swept tip
    gets the Mach relief without the C_l,max loss.
  - The UH-60A airfoil layout stays.
- **Open items closed in the model:**
  - V_NE from advancing-tip Mach: V = 0.92 a − ΩR [Prouty1990, Ch. 10]: 210 kt SL, 198 kt at
    1,830 m, above the power-limited V_max (185 / 179 kt).
  - Turn at V_LRC: largest stall-free load factor by bisection, 1.10 g (24° bank) at
    157 kt, 1,830 m; 1.15 g stall-free to 146 kt. Stated as a bank limit, not a redesign.
  - Ground resonance: regressive lag mode |ν_ζ − 1|Ω = 3.0 Hz, progressive 5.3 Hz
    [Seddon2011, §4.4.6]; the gear and damper must keep the body modes away from 3 Hz.
  - Maintenance: CTM model c = 0.49885 W_E^0.3746 P^0.4635 → $933 per flight hour (1994 $)
    [Johnson2012NDARC, §6-1; HarrisScully1998]. MH/FH stays open (no source).
  - Fuel: the mission re-closed at GE's part-power SFC (flow × 1.117) [Donohie1986ERF] as a
    sensitivity: MGW 9,825 kg, M2 drops to 9 pax. The CT7 law stays the baseline.
  - Systems and ditching slides: hydraulics block diagram with the AFDD hydraulic items, and
    float sizing V = m/ρ_sw split so the buoyancy centre sits under the CG (`core/ditching.py`).
    Anti-inversion floats are a 40 kg allowance inside the 165 kg maturity allowance and the
    rafts 2 × 48 kg [SurvitecHeliraft]. The 40 kg have no published source.

## Consequences
- MGW 9,650.80 → 9,650.40 kg: the sizing is fuel-driven and the anhedral credit is hover-only.
  The goldens move with the design; no tolerance changed. Historical Rev2/Rev3 goldens pass
  `tip=None`.
- OEI hover at the M1 FPSO mass: margin +14.5 → +63.7 kW; static OEI limit 9,265 → 9,439 kg.
- The swept tip shifts the aerodynamic centre aft; pitch-link loads and the blade
  pitching moment need C_m data (not modelled).
- The anhedral credit is a single flight-test number on a different rotor; κ hover is still the
  most sensitive OEI input (`docs/assumptions.md` §10).
- CAD and renders still show the 4.05 m hub and a straight tip; the deck states it.
