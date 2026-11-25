# Rotorcraft

Team 3, UUM 527E offshore rotorcraft. Drawing and check scripts that sit next to the calculation package
(`Team3_Guncel_Hesaplama_Kodlari_ve_Sonuclar_2026-11-25.zip`).

| Path | What it does |
|---|---|
| `sketch/team3_baseline.json` | Rev2 baseline dimensions. Each value is marked calc, layout or assumed. |
| `sketch/sketch.py` | Draws the to-scale conceptual three-view (side, top, front) with the sized dimensions and D-value. |
| `checks/weight_iteration.py` | Traces the MGW fixed point with the package's own mission model: `MGW(k+1) = MGW(k) − M1 reserve margin`. |
| `checks/hand_checks.py` | Recomputes the headline numbers (C_T, C_P, FM, D-value, tail capacity, gear mass, OEI rating) without the package code. |
| `presets/` | Place for the sunumatik rotorcraft presets. |

```bash
pip install matplotlib numpy scipy
python sketch/sketch.py                                   # -> sketch/out/team3_three_view.png/.svg
python checks/hand_checks.py <package>/06_sunum_revizyonu/results.json
python checks/weight_iteration.py <package> 9100          # start mass in kg
```

The fuselage contour, hub height, cabin cross-section and empennage in the sketch are assumptions for the drawing.
Rotor diameters, tail moment arm, mast and gear stations, seat grid, track and the turning envelope come from the
calculation package.
