# Third-party notices

Third-party source code copied into this repository:

- `viz/sunumatik/presets/moon_advanced/vendor/`: three.js (`three.module.min.js`,
  `three.core.min.js`, `controls/OrbitControls.js`), https://github.com/mrdoob/three.js,
  MIT licence (copy in that folder). Copied unchanged from the team's Sunumatik kit.
  `viz/team3/` loads this copy and imports functions of the Sunumatik kit; it contains no other
  third-party code or asset.

Third-party data:

- `assets/airfoils/SC1095.csv`, `SC1094_R8.csv`: airfoil coordinates from Bousman (2003),
  NASA/TP-2003-212265, Tables 1-2, typed as printed. US Government work, no copyright in the US.

Team material:

- `viz/sunumatik/`: rotorcraft part of the team's own Sunumatik presentation kit
  (Google Drive, copied unchanged on 2026-12-08); no licence file, all rights with its author.

- `templates/itu_template.pptx`: Istanbul Technical University course slide
  template (master and layouts), taken from the team's 30 Nov deck.
- `assets/`: renders made with the Sunumatik rotorcraft kit for Team 3, and
  team-annotated copies of Leishman (2006) Fig. 6.3, NDARC Theory Fig. 11-1 and
  course notes 1 p. 27 — used for course review with citation; not for redistribution.
- Tools used at run time, not vendored: pandoc (GPL-2.0-or-later, external
  executable), NumPy, SciPy, Matplotlib, Plotly (MIT), Kaleido (MIT), Marker (Apache-2.0 code,
  OpenRAIL-M model weights; installed by `deliverables/PDF_Markdown.ipynb`), python-pptx, lxml (BSD/MIT-style licences).
