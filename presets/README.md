# presets

Rotorcraft presets copied unchanged from `ayberkdt/sunumatik` (`presets/`), together with the two folders they
import: `core/` and `moon_advanced/vendor/` (three.js). The sibling layout is kept because the pages import
`../core/…` and `../moon_advanced/vendor/…`.

| Folder | Source page |
|---|---|
| `rotorcraft_blocks/` | Helicopter block studio (assembled / exploded views), kit `heli-parcalar.mjs` |
| `rotorcraft_anatomy/` | Rotor head close-up, θ(ψ) = θ₀ + θ1c cos ψ + θ1s sin ψ |
| `rotorcraft_dynamics/` | Momentum-theory flow regimes, Glauert, reverse-flow circle |
| `rotorcraft_scenes/` | Five cinematic rotorcraft scenes |

Licence: code and design © Ayberk, all rights reserved (see the sunumatik README). This repository is private and
was copied at the team's request for the Team 3 course project; check with the author before any wider use. Changes for the Team 3 aircraft are made
in this repository only, in separate commits after the unchanged copy.

Serve over a local server (ES modules do not load from `file://`):

```bash
python -m http.server 8790      # from the repository root
# http://localhost:8790/presets/rotorcraft_blocks/index.html
```
