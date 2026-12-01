# ADR 0005: Airfoil layout and tip shape as blade inputs; measured airfoil data

Date: 2026-12-01 · Status: accepted

## Context
The blade revision task asked for planform, special tip geometry and airfoil
distribution as separate inputs, with sources. The Rev3 polar was a surrogate:
SC1095 C_l,max(M) with a smooth SC1094 R8 bonus and an unsourced
drag-divergence Mach of 0.85. Bousman (NASA/TP-2003-212265) gives the UH-60A
layout (Table 3: SC1095 / SC1094 R8 / SC1095, 20° sweep outboard of 0.929R)
and the measured means C_l,max(0.4) = 1.19 / 1.30 and M_dd = 0.814 / 0.798.

## Decision
* `RotorDesign.airfoils` (`AirfoilLayout`: r/R segments, Bousman data) and
  `RotorDesign.tip` (`TipShape`: start, quarter-chord sweep, anhedral) are
  separate inputs; `airfoils=None` reproduces the Rev3 surrogate exactly.
* Default airfoils: the UH-60A layout. Sweep acts only through M_n = M cos Λ
  on the compressibility terms; anhedral is geometry only.
* The straight tip stays. The 20° swept tip (UH-60A) is the priority
  candidate: it brings the advancing tip below M_dd at V_LRC, but the power
  gain is within the uncertainty of the wave-drag law and the a.c. shift and
  pitch-link load need C_m data (PF2 flight test: ~1° blade overtwist).
* BERP, PF2, anhedral, Blue Edge, ogee and sub-wing are documented with their
  sources and mechanism only; their measured gains are not transferred.

## Consequences
At V_LRC the straight tip runs at M ≈ 0.86, past the SC1095 M_dd; the wave
drag is in the power. Mesh convergence (21-84 radial, 48-192 azimuth) changes
results by < 0.02 %. Validation against UH-60A flight airloads remains open.
