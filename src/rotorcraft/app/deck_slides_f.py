"""Blade-fuselage clearance slide: Rev3.2 hub raise and the mast extension (ADR 0007)."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import DeckKit

__all__ = ["g01_clearance"]

Data = dict[str, Any]
Figs = dict[str, Path]


def _tr(value: float, spec: str) -> str:
    """Format a number with a Turkish decimal comma."""
    return format(value, spec).replace(".", ",")


def g01_clearance(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Blade-fuselage clearance over hub height and the cost of the mast extension."""
    c = d["clearance"]
    old, new = c["rev31"], c["design"]
    wf = d["rev3"]["waterfall"]
    s = k.slide(
        "DDN 2 · Rotor Clearance",
        f"Raising the hub {f2(c['mast_extension_m'])} m keeps a blade on the {f0(c['flap_stop_deg'])}° stop "
        f"{f2(new['gap_stop_m'])} m above the cockpit roof",
        "CS 29.661 rotor blade clearance · Hoerner (1965) cylinder drag · rotorcraft.core.layout.blade_clearance",
    )
    k.picture(s, figs["clearance"], 1.55, 1.8, w=10.2)
    rows = [
        [
            "Hub height",
            "Gap 0°",
            f"Gap {f1(c['flap_demand_deg'])}° (trim)",
            f"Gap {f0(c['flap_stop_deg'])}° (stop)",
        ],
        *[
            [
                f"{f2(r['hub_m'])} m ({name})",
                f"{f2(r['gap0_m'])} m",
                f"{f2(r['gap_demand_m'])} m",
                f"{r['gap_stop_m']:+.2f} m",
            ]
            for name, r in (("Rev3.1", old), ("Rev3.2", new))
        ],
    ]
    k.table(s, 0.83, 5.85, [2.2, 1.3, 1.9, 1.9], rows, size=10.5, row_h=0.3, tint_rows=(2,))
    k.text(
        s,
        8.45,
        5.8,
        4.4,
        1.0,
        [
            f"Mast tube +{f1(c['mast_kg'])} kg, drag +{f2(c['mast_drag_m2'])} m²: "
            f"MGW {wf[-1]['mgw_kg'] - wf[-2]['mgw_kg']:+.0f} kg, "
            f"M2 margin {wf[-1]['m2_ten_margin_kg'] - wf[-2]['m2_ten_margin_kg']:+.0f} kg.",
            f"Tail bumper touches at {f1(c['tail_down_deg'])}° ≥ 8° (Prouty); tail rotor at "
            f"{f1(c['tail_rotor_strike_deg'])}°. Rigid gear, oleo stroke not modelled.",
        ],
        size=11.5,
        bold=False,
    )
    k.notes(
        s,
        "EN: The comment was to move the rotor away from the fuselage. We checked it: a rigid blade flapped down "
        f"onto the {f0(c['flap_stop_deg'])} degree stop at any azimuth reached the cockpit roof with the old hub "
        f"({old['gap_stop_m']:+.2f} m), and at the trim flapping it cleared the engine cowling by only "
        f"{f0(100 * old['gap_demand_m'])} cm. Raising the hub {f2(c['mast_extension_m'])} m leaves "
        f"{f2(new['gap_stop_m'])} m at the stop. The mast tube adds {f0(c['mast_kg'])} kg and "
        f"{f2(c['mast_drag_m2'])} square metres of drag; the higher hub also changes the flapping trim. "
        f"At the tail, a bumper under the ventral fin touches first at {f1(c['tail_down_deg'])} degrees nose-up, "
        f"Prouty asks for at least 8; the tail-rotor disc, hub raised to 3.10 m, would touch only at "
        f"{f1(c['tail_rotor_strike_deg'])} degrees. We treat the gear as rigid and do not model the oleo stroke. "
        "Not yet checked: mast bending and ground resonance with the longer mast.\n"
        "TR: Yorum, rotoru gövdeden uzaklaştırmamızdı. Kontrol ettik: eski göbek yüksekliğinde "
        f"{f0(c['flap_stop_deg'])}° stopa inen rijit pala, herhangi bir azimutta kokpit tavanına değiyordu "
        f"({_tr(old['gap_stop_m'], '+.2f')} m); trim çırpmasında motor kaportasını yalnızca "
        f"{f0(100 * old['gap_demand_m'])} cm ile geçiyordu. Göbeği {_tr(c['mast_extension_m'], '.2f')} m yükseltince "
        f"stopta {_tr(new['gap_stop_m'], '.2f')} m açıklık kalıyor. Direk borusu {f0(c['mast_kg'])} kg ve "
        f"{_tr(c['mast_drag_m2'], '.2f')} m² sürükleme ekliyor; yüksek göbek çırpma trimini de değiştiriyor. Kuyrukta "
        f"ventral fin altındaki çarpma takozu {_tr(c['tail_down_deg'], '.1f')}° burun yukarıda ilk temas ediyor "
        "(Prouty en az 8° öneriyor); göbeği 3,10 m'ye çıkan kuyruk rotoru diski ancak "
        f"{_tr(c['tail_rotor_strike_deg'], '.1f')}°'de değer. İniş takımını rijit kabul ediyoruz, amortisör stroku "
        "modellenmedi. Henüz kontrol edilmedi: uzun direğin eğilmesi ve yer rezonansı.",
    )
