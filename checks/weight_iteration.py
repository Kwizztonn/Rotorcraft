"""Fixed-point trace of the Team 3 MGW sizing, using the package's own mission model.
MGW_{k+1} = MGW_k - margin_M1(MGW_k): the M1 shortfall (fuel needed beyond what fits) is added to the gross mass."""
import json, os, sys
from pathlib import Path
PKG = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(PKG / '03_tasarim_iterasyonu/work'))
os.chdir(PKG / '03_tasarim_iterasyonu')
import design_iteration as d
import mission_audit as mission
TAIL = d.Tail(3.30, 25, True); ENGINE = d.ENGINES[0]; CALM = mission.Conditions()
rows = []
m = float(sys.argv[2]) if len(sys.argv) > 2 else 8500.0
for k in range(12):
    model = d.mission_model(TAIL, ENGINE, m)
    c = d.case(193, 16, (model, m), CALM) if m - model.config.empty - d.old.CREW - 16*d.old.PAX > 0 else None
    empty = model.config.empty
    payload = d.old.CREW + 16*d.old.PAX
    fuel_load = m - empty - payload
    margin = c['margin'] if c else -9e9
    rows.append(dict(k=k, mgw=m, empty=empty, gear=d.gear_mass(m), payload=payload, fuel=fuel_load,
                     trip_plus_reserve=fuel_load - margin, margin=margin, deck=c['deck'] if c else None))
    print(f"{k:2d} MGW {m:9.2f}  empty {empty:8.2f}  fuel {fuel_load:8.2f}  need {fuel_load-margin:8.2f}  margin {margin:9.3f}")
    if abs(margin) < 1e-3: break
    m = m - margin
json.dump(rows, open(Path(__file__).with_name('weight_iteration.json'), 'w'), indent=1)
print('payload', payload, 'empty groups sum', sum(x[1] for x in d.prior.old.MASS) if hasattr(d.prior,'old') else '')
