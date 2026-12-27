# ADR 0013: Plotly data charts, Matplotlib schematics and Sunumatik kit renders

Date: 2026-12-08 · Status: accepted; chart palette and font superseded by ADR 0026

## Context
The team said the Matplotlib charts looked plain in the deck and asked for a nicer library in
the deck palette. They also asked to bring the Drive "Sunumatik" three.js rotorcraft kit into
the repository and use its systems and cockpit views in the deck.

The global agent instructions name Matplotlib for plots. The team's explicit request for this
round overrides that default; the conflict is recorded here.

## Decision
- **Data charts (27) use Plotly 7.2.0 and export static PNG with Kaleido 1.5.2** (headless
  Chromium). The modules are `app/charts.py` (style and helpers) and
  `app/charts_{mission,rotor,ops,rev3,blade}.py`.
  - Same palette as the ITU deck: navy #07294E, teal #1C7C8C, orange #D9822B, grey #52677C,
    red #B03A2E. Colour is never the only cue: dashes and markers repeat it.
  - Carlito / Calibri font, a light y grid only, outside ticks, legend above the plot, and
    data labels where a value matters (waterfall, bars).
  - Each chart is written at inches × 100 px and 3× scale (300 dpi) with the aspect ratio of
    the Matplotlib figure it replaced, so the deck layout does not move.
- **Schematics stay in Matplotlib** (layout, cabin section, clearance, exploded view, tip shapes,
  blade trace, hydraulics, ditching). They are drawings with patches and equal axes, not data
  charts, and Plotly adds nothing for them. `plotstyle.py` imports the palette from `charts.py`.
- **Sunumatik kit**: copied unchanged to `viz/sunumatik/` (three.js r-series under MIT in
  `presets/moon_advanced/vendor/`). `viz/render/` renders block views (cockpit, cabin, engines,
  MGB, rotor head, whole aircraft) headless with Playwright into `assets/renders/`.
  - The kit models a light-twin class helicopter, not Team 3 geometry. Every slide that shows a
    render says so in its caption.

## Alternatives
- Seaborn: a Matplotlib theme; the same look the team called plain.
- Native PowerPoint charts (python-pptx): editable, but no polar, waterfall-with-totals or
  disc maps, and the build would need two chart code paths.
- Altair / Vega-Lite: similar look, but its static export needs vl-convert and lacks polar bars.

## Consequences
- Two runtime dependencies (plotly, kaleido); Kaleido needs a Chromium browser on the machine
  that builds the figures (`kaleido.get_chrome_sync()` installs one where none exists).
- A chart takes about 2 s to export (one browser start per chart); `cli figures` takes about
  one minute longer.
- The kit validator (`viz/sunumatik/scripts/validate-rotorcraft.mjs`) needs a resolver script
  that is not in the Drive folder; it is not run.
