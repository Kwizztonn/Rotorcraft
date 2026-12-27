# ADR 0026: MATLAB look for data charts

Date: 2026-12-27 · Status: accepted; supersedes the palette and font of ADR 0013

## Context

The user prefers the look of MATLAB figures.

## Decision

- Plotly stays; only the style in `app/charts.py` changes: white axes in a closed black box, ticks
  inside, light grid, bold axis titles, boxed legend, Helvetica/Arial and MATLAB's default line
  colours in a fixed order (blue, orange, purple, red, light blue).
- MATLAB's yellow and green are not used: yellow is hard to see on white, and green next to orange
  fails for red-green colour blindness.
- Schematics keep the ITU deck palette (`app/plotstyle.py`).

## Alternatives rejected

- **Export from MATLAB or Octave**: a second tool and a second code path for every chart.
