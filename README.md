# Rotorcraft — Team 3 offshore rotorcraft sizing (UUM 527E)

Preliminary-design calculations for the Bell/VFS 44th Student Design Competition
offshore crew-transfer rotorcraft, and the generator of the design-review deck.
Everything in the deck (numbers, figures, native PowerPoint equations) is
produced by this package.

## Quick start

```bash
pip install -e ".[dev]"
python -m rotorcraft.app.cli all      # calculations (~1 min) + figures + deck
pytest                                # 53 tests, ~70 s (pytest -m "not slow": ~5 s)
```

Outputs go to `output/` (git-ignored): `review.json`, `figures/*.png`,
`Team3_Design_Review_Rev3.pptx`. A copy of the current deck is kept in
`deliverables/`. The deck uses native Office Math (OMML) equations with a PNG
fallback; `pandoc` must be on the PATH to build it.

## Baseline (Rev. 3, 1 Dec 2026)

| Item | Value |
|---|---|
| MGW / empty mass / usable fuel | 10,371.3 kg / 7,054.1 kg / 1,979.8 kg |
| Main rotor | Ø16.40 m, 6 blades, 248 rpm, c_e 0.49 m, −18° twist, taper 0.68, mast 4.5° fwd |
| Tail rotor | Ø3.38 m (positive light-wind yaw margin) |
| Engines | 2 × CT7-8A6, installed MCP 3,183 kW, TOP 3,501 kW, OEI 30 s 2,180 kW |
| Fuel law | 95 δ√θ + 0.29 P_inst kg/h (referred form; audited against lecture, NDARC, S-92A+) |
| M1 / M2 | 16 pax, reserve 0.0 kg / 10 pax, reserve +20.0 kg; cruise at V_LRC |
| D-value / FPSO mass | 20.09 m / 9,906 kg and 9,547 kg |

## Layout

```
src/rotorcraft/
  common/  units (NIST SP 811), constants (SI, RFP values, team assumptions), exceptions, types
  core/    atmosphere, airfoil, rotor, hover (BEMT), forward (BET trim), aircraft (power balance),
           engine, performance (power grid, V_BE/V_BR/V_LRC), mission, sizing, mass/CG,
           weights (AFDD/NDARC, lecture regression), yaw, oei, dynamics (flapping trim), fleet,
           closed_form, fuel_audit, rotor_sweep, selection, trade_studies, review
  io/      JSON results
  app/     cli, figures, equations (LaTeX -> OMML), deck builder on the Team 3 template
tests/     physics benchmarks, invariants, Rev3 golden values (Rev2 aero goldens kept)
assets/    renders, team-deck layout images and book figures (cited on the slides)
templates/ Team 3 progress-deck template (Last.pptx, slides removed)
docs/      references.bib, adr/
```

Imports point downward only (`app -> io -> core -> common`, checked by `lint-imports`).

## Models and sources

| Model | Source (see `docs/references.bib`) |
|---|---|
| ISA+15 atmosphere | ICAO Doc 7488; RFP §2.3 |
| Hover BEMT with Prandtl losses | Leishman (2006) Ch. 3; course notes 5-6 |
| Forward-flight BET, 3-control trim, Glauert inflow | Leishman (2006) Ch. 2-4; course notes 4, 7 |
| Mission ledger, V_BE / V_BR / V_LRC | RFP §2.3 and glossary; course notes 8 |
| AFDD drive, blade and hub weights | Johnson, NDARC §19-7 and Appendix A §29-7.4 |
| Propulsion fraction, transmission regression, SFC | Course notes "Rotorcraft Propulsion - Engines" |
| Tail-rotor radius regression | Johnson, NDARC §11-2, Fig. 11-1 |
| Section polar anchors | Bousman, NASA/TP-2003-212265 |
| Rotor droop, CAT A energy screen | RFP §2.4-2.5 (energy balance) |
| Referred fuel flow, Willans law | Course notes "Propulsion" slides 37, 63; Johnson, NDARC §18 (RPTEM) |
| Attitude and flapping trim | Johnson (2013) §6.21, Fig. 6.28; Leishman (2006) Ch. 4 |
| Engine and helicopter screens | EASA TCDS IM.E.010, E.009, E.006, IM.E.022; OEM data (team note 30 Nov) |

The core started as a faithful port of the Team 3 Rev2 package (25 Nov 2026,
ADR 0001). Rev3 changes the fuel law, blade, tail rotor and cruise speed
(ADR 0003); the Rev2 aerodynamics are still checked by golden tests.
