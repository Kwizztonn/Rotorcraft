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

## Baseline (Rev. 3, 30 Nov 2026)

| Item | Value |
|---|---|
| MGW / empty mass / usable fuel | 10,374.6 kg / 7,030.1 kg / 2,007.1 kg |
| Main rotor | Ø16.40 m, 6 blades, 248 rpm, c_e 0.49 m, −14° twist, taper 0.82 |
| Tail rotor | Ø3.30 m mass case, Ø3.38 m adopted candidate |
| Engines | 2 × CT7-8A6, installed MCP 3,183 kW, TOP 3,501 kW, OEI 30 s 2,180 kW |
| M1 / M2 | 16 pax, reserve 0.0 kg / 10 pax, reserve +1.8 kg |
| D-value / FPSO mass | 20.05 m / 9,897 kg and 9,529 kg |

## Layout

```
src/rotorcraft/
  common/  units (NIST SP 811), constants (SI, RFP values, Rev2 assumptions), exceptions, types
  core/    atmosphere, airfoil, rotor, hover (BEMT), forward (BET trim), aircraft (power balance),
           engine, performance (power grid, V_BE/V_BR/V_LRC), mission, sizing, mass/CG,
           weights (AFDD/NDARC, lecture regression), yaw, oei, dynamics, fleet, closed_form, review
  io/      JSON results
  app/     cli, figures, equations (LaTeX -> OMML), deck builder on the ITU template
tests/     physics benchmarks, invariants, Rev2 golden values
assets/    renders and annotated reference figures from the team decks
templates/ ITU course template (slides removed)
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

The core is a faithful port of the Team 3 Rev2 package (25 Nov 2026): the golden
tests reproduce its MGW to 1e-6 kg. See `docs/adr/0001-port-rev2-package.md`.
