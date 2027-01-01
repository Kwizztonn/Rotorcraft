# Rotorcraft — Team 3 offshore rotorcraft sizing (UUM 527E)

Preliminary-design calculations for the Bell/VFS 44th Student Design Competition
offshore crew-transfer rotorcraft, and the generator of the course reports.
The numbers and figures of the reports and the slide decks come from this package.

**The final design is Design B** (2 × RTM322-01/9A, rotor Ø17.16 m, MGW 9,456 kg; ADR 0038). It hovers on one engine with the
30-second rating of the Brief and with that of the type certificate. The first design, Rev4.0 (2 × CT7-8A6, rotor Ø16.40 m,
MGW 9,670 kg), stays as the reserve. The constants in `common/constants.py` are those of Rev4.0; `scripts/design_b.py` replaces
them for Design B in its own process.

## Quick start

```bash
pip install -e ".[dev]"
python -m rotorcraft.app.cli all      # calculations (~4 min) + figures + geometry + CAD doc + reports + decks
python scripts/design_b.py            # review, input audit and stabiliser study of Design B -> output/design_b, assets/design_b.json
python scripts/design_b_drawings.py   # figures, CAD package and 3D pictures of Design B -> assets/design_b, output/design_b
python -m rotorcraft.app.cli report   # all reports (PDF) + LaTeX ZIP -> output/reports
python -m rotorcraft.app.cli cad      # CAD drawings DOCX + dimension PPTX (mm, geometry only) + CSV -> output/cad (copy: deliverables/cad; export the PDF from the DOCX by hand)
node viz/render/render_blocks.js      # optional: re-render assets/renders (team3_* read the geometry)
pytest                                # all tests (pytest -m "not slow": fast subset)
```

The figures and drawings use the Carlito font (Debian/Ubuntu: `apt-get install fonts-crosextra-carlito`); another
font changes the text widths.

Outputs go to `output/` (git-ignored): `review.json`, `figures/` (each figure as PNG and vector PDF),
`cad/`, `reports/` and the decks.

**Reports.** The LaTeX sources are in `docs/reports/`; names, student numbers and dates of the cover are
in `docs/reports/details.tex`. The `report` step needs `latexmk` and `biber` (TeX Live) on the PATH. It uses
the figures of the `figures` and `cad` steps, so run these first. It writes the PDFs and
`Team3_Reports_LaTeX.zip` (opens in Overleaf) to `output/reports/` and stops on a missing figure or an
undefined reference.

| Report | Folder in `docs/reports/` | Copy in `deliverables/` |
|---|---|---|
| Group report of the final design | `design_b/` | `Team3_Design_B_Report.pdf` |
| Individual report, Configuration and Layout | `design_b_layout/` | `Team3_Design_B_Layout_Report.pdf` |
| Individual report, Performance | `design_b_performance/` | `Team3_Design_B_Performance_Report.pdf` |
| Group report and both individual reports of the reserve, Rev4.0 | `group/`, `individual/`, `performance/` | `reserve_rev4.0/` |
| Internal check of the aerodynamics (ADR 0029) and engine study (ADR 0036) | `Team3_Aero_Check.tex`, `alternative/` | `Team3_Aero_Check.pdf`, `Team3_Engine_Alternative_Report.pdf` |

**Design B.** `scripts/design_b.py` holds its inputs. `scripts/design_b_drawings.py` needs the results of that script and draws every
picture of the three Design B reports; its CAD package goes to `output/design_b/cad` (copy: `deliverables/cad_design_b`).
`scripts/design_comparison.py` writes the numbers of Chapter 10 of the group report, `scripts/report_extras.py` the numbers that
the review does not hold (`assets/report_extras.json`, both designs).

**Performance section.** `deliverables/performance_section/` holds the Performance chapter of Design B in three pages, for a LaTeX file outside this
repository: `performance_section.tex` (needs only `amsmath`, `graphicx` and `booktabs`), its references and its figures.
`python scripts/performance_section.py` draws the figures; `tests/test_performance_section.py` compares the numbers with `assets/design_b.json`.
It gives the cost in dollars and the break-even of the manufacturer (ADR 0039); the development cost there is a team assumption.

**Decks.** No deck shows Design B. The CAD deck `deliverables/cad/Team3_CAD_Dimensions_Rev4.0.pptx` (`cad` step) shows Rev4.0. The other decks in
`deliverables/` still show Rev3.9 (ADR 0037). `Team3_Design_Review_Rev3.pptx` is a build output (`deck` step, needs `pandoc` for the native
Office Math equations). `Team3_Ara_Sunum_Rev3.10.pptx`, `Team3_Final_Sunum_Rev2.2.pptx` and
`Team3_Aero_Performance_5min.pptx` are the team's own files, edited in place: a changed number must be corrected
there by hand. Their Creo pictures show older models (Rev3.7 to Rev3.9). `Performans_EN_TR_v4.pdf` is the speech
text of the 24 Dec talk and was not updated: its pages on the one-engine landing (1, 2, 8, 9, 16) still say that the rotor speed stays at 100 %.

**Stabiliser study.** `python scripts/stabiliser_study.py` (about 4 min) sizes the aircraft again for other stabiliser
areas and writes `assets/stabiliser_study.json`, which the deck reads (ADR 0032). With `--full` (about 12 min) it runs the
whole review with 5.0 m² and writes `assets/stabiliser_full.json`.

**Input audit.** `python scripts/input_audit.py` sizes the aircraft again with one input at a time at an adverse value and
writes `assets/input_audit.json`. `docs/input-audit.md` lists every input without a source and its check (ADR 0033).

**Engine alternative** (screening study made with Rev3.9, superseded by the Design B report). `python scripts/engine_alternative.py` (about 6 min) repeats the review with other engines (ADR 0036)
and writes `assets/engine_alternative.json`; then `python scripts/engine_alternative_drawings.py` (about 2 min) writes its drawings and
CAD package (copy: `deliverables/cad_engine_alternative`). The `report` step builds `Team3_Engine_Alternative_Report.pdf`.

**Notebook.** `deliverables/PDF_Markdown.ipynb` is a Colab notebook that turns textbook PDFs into Markdown with
LaTeX equations.

## Baseline (ADR 0021, 0034, 0037 and 0038)

| Item | Design B (final) | Rev4.0 (reserve, constants of the package) |
|---|---|---|
| MGW / empty mass / usable fuel | 9,456.3 kg / 6,263.2 kg / 1,855.8 kg (2,278 L in the same cells) | 9,669.5 kg / 6,403.8 kg / 1,928.4 kg (2,367 L needed, 2 × 1,202 L sponson cells) |
| Empty mass | same equations | AFDD group equations (NDARC §19), team budget as scenario |
| Main rotor | Ø17.16 m, 6 blades, 232 rpm, c_e 0.43 m, −20° twist, same taper, tip, airfoils and mast | Ø16.40 m, 6 blades, 244 rpm, c_e 0.49 m, −18° twist, taper 0.68, 20° swept 20° anhedral tip, UH-60A airfoil layout, mast 4.5° fwd, hub 4.55 m above ground |
| Tail rotor | same, tail arm 10.57 m | Ø3.38 m, 4 blades, 1,200 rpm |
| Engines | 2 × RTM322-01/9A with C3098, same losses; installed MCP 2,861 kW, TOP 3,147 kW, OEI 30 s 1,960 kW (Brief) and 1,957 kW (certificate) | 2 × CT7-8A6, −4.5 % installation, lecture power lapse (0.930 at SL ISA+15); installed MCP 3,083 kW, TOP 3,391 kW, OEI 30 s 2,112 kW |
| Fuel law | same family law with the MCP of the RTM322 | CT7 family MCP fuel flow (GE, 0.452 lb/shp-h) with the NDARC RPTEM part-load shape, referred form |
| Engine cowling / stabiliser | same | 2.60 m wide, top at 4.00 m / 4.0 m² (ADR 0037) |
| Flat-plate area | 2.92 m² | 2.92 m² (Prouty Ch. 4 build-up, ADR 0020) |
| M1 / M2 | 16 pax, reserve 0.0 kg / 10 pax, reserve +90.5 kg; cruise at V_LRC 159.5 kt | 16 pax, reserve 0.0 kg / 10 pax, reserve +59.2 kg; cruise at V_LRC 163.5 kt |
| Hover at MGW | 2,058 kW installed; OEI hover margin at the M1 approach mass +11 kW (Brief) and +9 kW (certificate) | 2,222 kW installed with 5 % download; OEI hover margin at the M1 approach mass +13.5 kW (0.6 %) |
| D-value / approach mass / FPSO deck touchdown | 20.85 m / 9,064 and 8,749 kg / 9,049 and 8,734 kg (M1 / M2) | 20.10 m / 9,254 and 8,923 kg / 9,238 and 8,907 kg (M1 / M2) |

Every value and assumption, with its source and status, is listed in `docs/assumptions.md`;
the inputs without a source and their checks are in `docs/input-audit.md`.

## Layout

```
src/rotorcraft/
  common/  units (NIST SP 811), constants (SI, RFP values, team assumptions), exceptions, types
  core/    atmosphere, airfoil, rotor, hover (BEMT), forward (BET trim), aircraft (power balance),
           engine, performance (power grid, V_BE/V_BR/V_LRC), mission, sizing, mass/CG,
           weights (AFDD/NDARC, lecture regression), yaw, oei, cat_a_takeoff (Category A take-off paths), dynamics (flapping trim), fleet,
           closed_form, fuel_audit, point_performance (climb, ceilings, V_max, autorotation),
           envelope (radius-payload, WAT, V-h, power curve, span loading), rotor_sweep, selection, trade_studies, review,
           layout (wetted areas, principal dimensions), airframe_weights (AFDD build-up), mass_review,
           blade_design (airfoil layout, tip shape), blade_study, reference_rotors, rotor_review, drag (Prouty build-up),
           ops_limits (VRS band, autorotation, tail-drive torque), packaging (fuel cells, gear, floats),
           ditching, advance_ratio (Mach and mu limits), engine_options, door_surround (frame F4)
  io/      JSON results, airfoil coordinates
  app/     cli, data charts (Plotly + Kaleido, deck palette), schematics (Matplotlib, incl. to-scale
           layout drawings), equations (LaTeX -> OMML), deck on the ITU template (7 sections + backup),
           team deck re-framed in the review format (team_deck), CAD dimension DOCX + PPTX (cad_doc, cad_deck),
           LaTeX reports (report)
scripts/   Design B, its drawings, the comparison, report numbers, input audit, stabiliser and engine studies, check scripts
tests/     physics benchmarks, invariants, golden values of Rev4.0 (Rev2 aero goldens kept) and Design B
assets/    results and pictures of Design B (design_b/), renders, team-deck layout images and book figures (cited on the slides)
viz/       Sunumatik three.js rotorcraft kit (Drive copy) and the headless block renders (viz/README.md)
templates/ ITU course template (13.333 x 7.5 in, theme font Calibri)
docs/      references.bib, reports/ (LaTeX), adr/, specs/, assumptions.md, input-audit.md, chapter_audit.md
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
| Tail-rotor radius regression | Johnson, NDARC §11-1, Fig. 11-1 |
| Section polar anchors | Bousman, NASA/TP-2003-212265 |
| CAT A energy screen | RFP §2.4 (energy balance) |
| Power lapse without OEM data | Course notes "Systems" p. 9 |
| Referred fuel flow, Willans law | Course notes "Propulsion" slides 37, 63; Johnson, NDARC §18 (RPTEM) |
| Attitude and flapping trim | Johnson (2013) §6.21, Fig. 6.28; Leishman (2006) Ch. 4 |
| Engine and helicopter screens | EASA TCDS IM.E.010, E.009, E.006, IM.E.022; OEM data (team note 30 Nov) |

The core started as a faithful port of the Team 3 Rev2 package (25 Nov 2026,
ADR 0001). Rev3 changes the fuel law, blade, tail rotor and cruise speed
(ADR 0003); Rev3.1 adds the AFDD empty mass, tip masses, the CT7 fuel law and the
measured airfoil data (ADR 0004-0006); Rev3.2 raises the hub 0.50 m for blade clearance
and fixes the blade mean chord and the H-force (ADR 0007); Rev3.3 freezes the sizing with the
lecture power lapse, drops the tip masses and leaves the §2.5 rotor-dynamics task (droop,
fan plot) out of scope (ADR 0008). A cross-check against Johnson Ch. 8, Leishman Ch. 5 and
Prouty Ch. 10 passes; the tail-rotor hub moved up to 3.10 m and a tail bumper gives an 8.3°
tail-down angle with rigid gear (ADR 0009, 0010). The performance chapters (Seddon Ch. 7,
Johnson Ch. 7, Prouty Ch. 2-3, Leishman Ch. 5-6) agree with the model (`docs/assumptions.md` §9); point performance and a fleet empty-mass check follow Lecture 8 and the Systems lecture (ADR 0011). Rev3.4 adopts a 20° swept, 20° anhedral tip, adds the hydraulics and ditching slides, and closes the round-9 open items as far as sources allow (ADR 0012). Rev3.8 moves the fuel into sponson cells after the 17 Dec review (ADR 0019) and replaces the team flat-plate area with a Prouty Ch. 4 component build-up, f = 2.82 m² (ADR 0020). Rev3.9 uses 5 % hover download instead of 3 % and takes the mass heights from the drawing (ADR 0034). Rev4.0 draws the cowling around the real engine envelope, slows the rotor to 244 rpm and enlarges the stabiliser to 4.0 m² (ADR 0037). Design B keeps these changes and takes an engine whose certificate allows the hover on one engine, with a larger and slower rotor (ADR 0036, 0038). The Rev2 aerodynamics are still checked by golden tests.
