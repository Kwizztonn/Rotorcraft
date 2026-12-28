"""Clearance slide (hub raise, tail bumper; ADR 0007, 0010) and the point-performance slide."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2, pg
from rotorcraft.app.deck_kit import DeckKit
from rotorcraft.common.units import rpm_to_rad_s

__all__ = ["g01_clearance", "g02_point"]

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
    k.picture(s, figs["clearance"], 0.83, 1.9, w=6.6, h=4.95)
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
    k.table(s, 7.6, 1.95, [1.7, 0.9, 1.2, 1.2], rows, size=11, row_h=0.4, tint_rows=(2,))
    k.text(
        s,
        7.6,
        3.6,
        5.0,
        3.2,
        [
            f"Mast tube +{f1(c['mast_kg'])} kg, drag +{f2(c['mast_drag_m2'])} m²: "
            f"MGW {wf[-2]['mgw_kg'] - wf[-3]['mgw_kg']:+.0f} kg, "
            f"M2 margin {wf[-2]['m2_ten_margin_kg'] - wf[-3]['m2_ten_margin_kg']:+.0f} kg.",
            f"Tail bumper touches at {f1(c['tail_down_deg'])}° ≥ 8° (Prouty); tail rotor at "
            f"{f1(c['tail_rotor_strike_deg'])}°. Rigid gear, oleo stroke not modelled.",
            "The layout drawings, the 3-D model and the CAD dimension handout all use the 4.55 m hub.",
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
        f"Ground resonance: the soft in-plane lag ({d['dynamics']['lag_per_rev']:.2f}/rev) puts the regressive lag "
        f"mode at {f1(d['dynamics']['regressive_lag_hz'])} Hz, which the gear-on-airframe modes must clear (lag "
        "dampers, oleo damping); mast bending is not yet checked.\n"
        "TR: Yorum, rotoru gövdeden uzaklaştırmamızdı. Kontrol ettik: eski göbek yüksekliğinde "
        f"{f0(c['flap_stop_deg'])}° stopa inen rijit pala, herhangi bir azimutta kokpit tavanına değiyordu "
        f"({_tr(old['gap_stop_m'], '+.2f')} m); trim çırpmasında motor kaportasını yalnızca "
        f"{f0(100 * old['gap_demand_m'])} cm ile geçiyordu. Göbeği {_tr(c['mast_extension_m'], '.2f')} m yükseltince "
        f"stopta {_tr(new['gap_stop_m'], '.2f')} m açıklık kalıyor. Direk borusu {f0(c['mast_kg'])} kg ve "
        f"{_tr(c['mast_drag_m2'], '.2f')} m² sürükleme ekliyor; yüksek göbek çırpma trimini de değiştiriyor. Kuyrukta "
        f"ventral fin altındaki çarpma takozu {_tr(c['tail_down_deg'], '.1f')}° burun yukarıda ilk temas ediyor "
        "(Prouty en az 8° öneriyor); göbeği 3,10 m'ye çıkan kuyruk rotoru diski ancak "
        f"{_tr(c['tail_rotor_strike_deg'], '.1f')}°'de değer. İniş takımını rijit kabul ediyoruz, amortisör stroku "
        f"modellenmedi. Yer rezonansı: yumuşak lag ({_tr(d['dynamics']['lag_per_rev'], '.2f')}/dev) geri giden lag "
        f"modunu {_tr(d['dynamics']['regressive_lag_hz'], '.1f')} Hz'e koyuyor; takım-gövde modları bundan uzak "
        "olmalı (lag damperleri, amortisör sönümü). Direk eğilmesi henüz kontrol edilmedi.",
    )


def _alt(value: float | None) -> str:
    """Ceiling text: metres, or above the 6 km search top."""
    return "> 6,000 m" if value is None else f"{value:,.0f} m"


def g02_point(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Point performance at MGW: climb, ceilings, V_max and autorotation (role: Performance)."""
    p = d["point"]
    sl, cr = p["sea_level"], p["cruise"]
    tau = d["oei"]["inertia_kg_m2"] * rpm_to_rad_s(d["drivetrain"]["rotor_rpm"]) ** 2
    tau /= d["hover"]["installed_kw"] * 1000.0
    vmax = "/".join(">190" if c["vmax_kt"] is None else f0(c["vmax_kt"]) for c in (sl, cr))
    vtip = "/".join(f0(p["tip_mach_speed_kt"][key]) for key in ("sea_level", "cruise"))
    turn = p["turn_vlrc"]
    s = k.slide(
        "Performance · Point",
        f"At MGW the aircraft climbs at {f1(sl['best_climb_m_s'])} m/s on both engines and autorotates down at "
        f"{f1(sl['min_descent_m_s'])} m/s",
        "UUM 527E Lecture 8 (V_c ≈ ΔP/W; autorotation C_P = 0; service ceiling 0.3 m/s) · Johnson 2013 §7.2 · "
        "Prouty 1990 Ch. 3 · Leishman 2006 §6.4.3 · rotorcraft.core.point_performance · ISA+15",
    )
    k.picture(s, figs["point"], 0.83, 1.9, w=6.6, h=4.95)
    k.text(
        s,
        7.7,
        1.95,
        4.9,
        4.8,
        [
            f"Sea level / 1,830 m: best climb {f1(sl['best_climb_m_s'])} / {f1(cr['best_climb_m_s'])} m/s at "
            f"{f0(sl['best_climb_kt'])} / {f0(cr['best_climb_kt'])} kt (V_mp) · V_max on power (MCP) {vmax} kt · "
            f"minimum autorotative descent {f1(sl['min_descent_m_s'])} / {f1(cr['min_descent_m_s'])} m/s",
            f"HOGE ceilings: slide {pg(d, 'p05_wat')} · service "
            f"ceiling {_alt(p['service_ceiling_m'])} · tip Mach 0.92 at {vtip} kt (above V_max) · 1.15 g stall-free "
            f"to {f0(p['turn_stall_free_kt'])} kt; at V_LRC {f0(turn['kt'])} kt limit {turn['load_factor']:.2f} g "
            f"(bank {f0(turn['bank_deg'])}°) · 2KE/P = {f1(tau)} s",
        ],
        size=11,
        bold=False,
    )
    k.notes(
        s,
        "EN: The Performance role asks for point performance and autorotation; these use the trimmed power curve "
        "with the lecture energy method. The best climb and the lowest autorotative descent both sit at the "
        f"minimum-power speed, {f0(sl['best_climb_kt'])} kt at sea level. The engines are sized by the OEI case, so "
        f"all-engine climb is large, {f1(sl['best_climb_m_s'])} m/s. Out of ground effect take-off power allows hover at "
        f"maximum gross weight up to {_alt(p['hover_ceiling_top_m'])}; the tail rotor limits it to about "
        f"{f0(round(p['hover_ceiling_tail_m'], -2))} m in calm air with the assumed fin factor. Power alone would allow "
        f"about {vmax} knots, but in a 30 degree turn at 1,830 m the retreating blade stalls above "
        f"{f0(p['turn_stall_free_kt'])} knots, so the rotor sets the speed limit: turns at V_LRC are limited to "
        f"{turn['load_factor']:.2f} g, a {f0(turn['bank_deg'])} degree bank, or flown below that speed. The advancing "
        f"tip reaches Prouty's 0.92 Mach limit only at {vtip} knots, above the power limit. In autorotation the descent "
        f"rate is about {f0(sl['min_descent_m_s'])} m/s, which follows from the {f1(d['hover']['disk_loading_kg_m2'])} kg/m² disc loading; the pilot "
        "flares from about 15 m to reach the 0.9 m/s touchdown sink. The rotor time constant of "
        f"{f1(tau)} s lies in the 1.5 to 4 s band of the lecture.\n"
        "TR: Performans rolü nokta performansı ve otorotasyonu istiyor; bunlar trim edilmiş güç eğrisi ve dersteki "
        "enerji yöntemiyle hesaplandı. En iyi tırmanma ve en düşük otorotasyon alçalma hızı ikisi de en düşük güç "
        f"hızında, deniz seviyesinde {f0(sl['best_climb_kt'])} kt. Motorlar OEI durumuna göre boyutlandığı için "
        f"iki motorla tırmanma yüksek: {_tr(sl['best_climb_m_s'], '.1f')} m/s. Yer etkisi dışında azami brüt "
        f"ağırlıkta kalkış gücüyle {_alt(p['hover_ceiling_top_m'])} irtifaya kadar askı yapabiliyor; varsaydığımız fin "
        f"katsayısıyla kuyruk rotoru bunu rüzgarsız havada yaklaşık {f0(round(p['hover_ceiling_tail_m'], -2)).replace(',', '.')} m'de sınırlıyor. Güç tek başına "
        f"yaklaşık {vmax} kt'a izin verirdi, ama 1.830 m'de 30° yatışta geri giden pala "
        f"{f0(p['turn_stall_free_kt'])} kt üstünde stall oluyor; hız sınırını rotor belirliyor: V_LRC'de dönüşler "
        f"{_tr(turn['load_factor'], '.2f')} g, yani {f0(turn['bank_deg'])}° yatışla sınırlı ya da daha düşük hızda "
        f"uçuluyor. İlerleyen uç Prouty'nin 0,92 Mach sınırına ancak {vtip} kt'ta, güç sınırının üstünde varıyor. "
        "Otorotasyonda "
        f"alçalma hızı yaklaşık {f0(sl['min_descent_m_s'])} m/s; bu {_tr(d['hover']['disk_loading_kg_m2'], '.1f')} kg/m² disk yükünden geliyor, pilot "
        "yaklaşık 15 m'den flare yaparak 0,9 m/s temas hızına iniyor. Rotor zaman sabiti "
        f"{_tr(tau, '.1f')} s, dersteki 1,5-4 s bandında.",
    )
