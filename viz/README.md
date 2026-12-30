# viz — Sunumatik rotorcraft kit (3D)

Copy of the rotorcraft part of the team's **Sunumatik** presentation kit (Google Drive,
`Sunumatik/sunumatik-main`, copied 2026-12-08 without changes). It is a browser
three.js kit: no build step, no network.

| Folder | What it shows |
|---|---|
| `sunumatik/presets/rotorcraft_blocks` | Light-twin helicopter built from 10 blocks (fuselage, gear, cockpit, cowling + 2 turboshafts, MGB, rotor head with swashplate, blades, tail cone, stabilisers, tail rotor): block, assembly and exploded views |
| `sunumatik/presets/rotorcraft_anatomy` | Rotor head close-up: collective and cyclic, θ(ψ) = θ₀ + θ₁c cos ψ + θ₁s sin ψ |
| `sunumatik/presets/rotorcraft_dynamics` | Hover, forward flight, autorotation and ground effect flow fields (momentum theory) |
| `sunumatik/presets/rotorcraft_scenes` | Five short scenes: lift, cyclic, torque, autorotation, tiltrotor |
| `sunumatik/presets/core`, `moon_advanced/vendor` | Shared kit modules and three.js (MIT) |
| `sunumatik/scripts/validate-rotorcraft.mjs` | Kit validator (`node scripts/validate-rotorcraft.mjs` from `viz/sunumatik`); `scripts/three-resolver.mjs` maps `three` to the vendored build |
| `team3/index.html`, `app.mjs`, `team3_data.json` | Interactive page of our own aircraft: exterior, cutaway, exploded and rotor flow |
| `team3/team3_model.mjs` | Team 3 model built from `output/team3_geometry.json` (layout constants, blade stations from the review): exterior, labelled cutaway (`kesit`) and one blade (`pala`) |
| `team3/team3_systems.mjs` | Systems of the same model for the reports: fuel, hydraulics, flight controls, cockpit, landing gear in the sponson (extended, retracted) and ditching with floats and rafts |
| `render/` | `render.html` + `render_blocks.js`: Team 3 tool that renders kit blocks and the Team 3 model on a transparent background into `assets/renders/{kit,team3}_*.png` for the deck |

## Use

Open a page through any static server from `viz/sunumatik`, for example
`python -m http.server` and `http://localhost:8000/presets/rotorcraft_blocks/`.
URL parameters are listed in each folder's README (Turkish).

Regenerate the deck renders (Playwright + Chromium); the Team 3 renders need the geometry file:

```bash
python -m rotorcraft.app.cli geometry
```

```bash
node viz/render/render_blocks.js
```

Design B: `python scripts/design_b_drawings.py` exports its geometry, renders the same views and copies them to `assets/design_b/b_team3_*.png`.

Check the model against `output/review.json` (dimensions, rotor radii, D-value, gear, tail-rotor
gaps, systems inside the skin; exits 1 on a miss, also run by the slow pytest suite):

```bash
node viz/team3/check_model.mjs
```

## Team 3 page

`team3/index.html` shows our own aircraft in four views: exterior, cutaway, exploded and rotor flow. Run
`python -m http.server` from `viz/` and open http://localhost:8000/team3/ (add `?view=flow` for one view).
The page reuses the kit's studio, label layer, flow particles, momentum-theory flow field and exploded view,
and reads `team3/team3_data.json`. Regenerate that file with `python -m rotorcraft.app.cli geometry` after any
change of the design or of the skin. Check the page (Playwright, about 40 s):

```bash
NODE_PATH=$(npm root -g) node viz/team3/check_page.js
```

## Limits

`team3_*` renders are Team 3 geometry: superellipse sections through the body stations,
boxes and cylinders for installed equipment, NACA 00xx lofts for the blades (SC1095 thickness,
no camber). They show layout and proportions, not surface detail; `check_model.mjs` measures
the meshes against the design values. The kit is a **light-twin class** model (main rotor Ø 11.0 m, skids, 3,000 kg teaching
point; sources and assumptions in `rotorcraft_blocks/README.md`). The deck uses its renders
only to illustrate system architecture (cockpit, engines, MGB, swashplate). They are not
Team 3 geometry: our aircraft has a 17.16 m rotor (Design B) or a 16.40 m rotor (Rev4.0) and a retractable tricycle gear.
