"""Aero, performance-envelope and final-dimension slides (core.envelope, core.layout)."""

from pathlib import Path
from typing import Any

import numpy as np

from rotorcraft.app.deck_content import f0, f1, f2, kt
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.app.deck_slides_l import lean
from rotorcraft.common.constants import MR_TIP_START, TAIL_WIND_EFFECTIVENESS

__all__ = [
    "p01_dimensions",
    "p02_span_loading",
    "p03_lift_drag",
    "p04_radius_payload",
    "p05_wat",
    "p06_speed_altitude",
]

Data = dict[str, Any]
Figs = dict[str, Path]


def p01_dimensions(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the final principal dimensions on a dimensioned three-view."""
    m = d["dimensions"]
    s = k.slide(
        "Final Dimensions",
        f"Final geometry: D-value {f2(d['turning_d_value_m'])} m with rotors turning, "
        f"{f2(m['main_rotor_diameter_m'])} m rotor, {f2(m['hub_height_m'])} m to the hub",
        "rotorcraft.core.layout.principal_dimensions · drawing to scale from common.constants · RFP §2.2",
    )
    k.picture(s, figs["dimensions"], 0.83, 1.9, w=8.9, h=4.95)
    rows = [
        ("Fuselage length", m["fuselage_length_m"]),
        ("Fuselage width", m["fuselage_width_m"]),
        ("Span over sponsons", m["sponson_span_m"]),
        ("Tail-rotor Ø", m["tail_rotor_diameter_m"]),
        ("Tail arm", m["tail_arm_m"]),
        ("Height, TR tip", m["tail_rotor_top_m"]),
        ("Wheelbase / track", None),
        ("Cabin L × W × H", None),
    ]
    lines = []
    for name, value in rows:
        if name.startswith("Wheelbase"):
            text = f"{f2(m['wheelbase_m'])} / {f2(m['track_m'])} m"
        elif name.startswith("Cabin"):
            text = f"{f2(m['cabin_length_m'])} × {f2(m['cabin_width_m'])} × {f2(m['cabin_height_m'])} m"
        else:
            text = f"{f2(value)} m"
        lines += [(name, {"size": 12, "color": GREY, "bold": False}), (text, {"size": 15})]
    k.text(s, 9.95, 1.95, 2.9, 4.9, lines, space_after=1)
    k.notes(
        s,
        "EN: The geometry is frozen at Rev3.9: every dimension here comes from one function in the core, and the "
        "drawing uses the same constants, so the slide, the drawing and the weight model agree. The D-value adds the "
        "0.45 m lateral offset of the tail rotor to the length along x; Rev3.5 moved it out from 0.25 m, which put "
        "the rotor plane inside the tail boom.\n"
        "TR: Geometri Rev3.9'de donduruldu: buradaki her boyut çekirdekteki tek bir fonksiyondan geliyor ve çizim "
        "aynı sabitleri kullanıyor; slayt, çizim ve ağırlık modeli tutarlı. D-değeri x boyunca uzunluğa kuyruk "
        "rotorunun 0,45 m yanal kaçıklığını ekliyor; Rev3.5 bunu 0,25 m'den çıkardı, çünkü rotor düzlemi "
        "kuyruk konisinin içinde kalıyordu.",
    )


def p02_span_loading(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Hover span loading and section lift margin of the adopted blade."""
    sl = d["envelope"]["span_loading"]
    peak = max(range(len(sl["thrust_n_per_m"])), key=sl["thrust_n_per_m"].__getitem__)
    lean(
        k,
        (
            "DDN 2 · Rotor Aero",
            f"In hover at MGW the blade peaks at {sl['x'][peak]:.2f} R and uses at most "
            f"{100 * max(sl['load']):.0f} % of the section C_l,max",
            "rotorcraft.core.hover BEMT with Bousman (2003) SC1095/SC1094R8 data · Leishman (2006) §3.2 · "
            "MGW, sea level, ISA+15",
        ),
        (figs["span_loading"], 7.3),
        [
            (f"{sl['x'][peak]:.2f} R", "peak thrust station"),
            (f"{100 * max(sl['load']):.0f} %", "highest C_l / C_l,max"),
            (f"{f0(sl['rotor_thrust_n'] / 1e3)} kN", "rotor thrust (weight + download)"),
        ],
        [
            f"Load peaks near the 0.75 R taper start; the tip from {MR_TIP_START:.3f} R carries little lift.",
            "The margin to stall in hover leaves room for the 1.15 g turn.",
        ],
        "EN: Thrust per unit span integrates to the rotor thrust; the tip loss and the swept anhedral tip unload the "
        "outer 7 % of the blade.\nTR: Birim açıklık başına itki rotor itkisine integre oluyor; uç kaybı ve süpürmeli "
        "anhedral uç palanın dış %7'sini boşaltıyor.",
    )


def p03_lift_drag(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Power split and effective lift-to-drag ratio at cruise altitude."""
    rows = [r for r in d["power_curve"]["rows"] if r["h"] > 0.0]
    best = max(rows, key=lambda r: r["lift_drag_e"])
    cruise = min(rows, key=lambda r: abs(r["kt"] - 155))
    lean(
        k,
        (
            "Aerodynamics · L/D",
            f"Effective L/D peaks at {best['lift_drag_e']:.1f} near {best['kt']} kt; parasite power is "
            f"{100 * cruise['parasite'] / cruise['installed']:.0f} % of installed at 155 kt",
            "L/D_e = m g V / (P_i + P_0 + P_p) · Leishman (2006) §5.5.3 · rotorcraft.core.envelope.power_curve · 1,830 m",
        ),
        (figs["lift_drag"], 7.4),
        [
            (f"{best['lift_drag_e']:.1f}", f"max L/D_e at {best['kt']} kt"),
            (f"{f0(cruise['parasite'])} kW", "parasite power at 155 kt"),
            (f"{f0(rows[0]['induced'])} kW", "induced power in hover"),
        ],
        [
            "Induced power falls with speed; parasite power rises with V³.",
            f"−10 % drag area takes {f0(0.1 * cruise['parasite'])} kW off the parasite power at 155 kt, before losses.",
        ],
        "EN: The stacked chart is the trimmed blade-element rotor with the tail rotor; L/D_e uses main-rotor power "
        "only.\nTR: Yığılı grafik kuyruk rotoruyla trimlenmiş pala elemanı çözümü; L/D_e yalnız ana rotor gücünü "
        "kullanıyor.",
    )


def p04_radius_payload(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Radius-payload diagram through M1 and M2."""
    rp = {int(r["pax"]): r for r in d["envelope"]["radius_payload"]}
    lean(
        k,
        (
            "Performance · Radius",
            f"At MGW the aircraft flies 16 pax to {f0(rp[16]['radius_km'])} km and 10 pax to "
            f"{f0(rp[10]['radius_km'])} km with full RFP reserves",
            "rotorcraft.core.envelope.radius_payload · full mission rules (FPSO stop, alternate, final reserve) RFP §2.3",
        ),
        (figs["radius_payload"], 6.9),
        [
            (f"{f0(rp[16]['radius_km'])} km", "16 pax: the M1 sizing point"),
            (f"{f0(rp[10]['radius_km'])} km", "10 pax, tank full (M2 needs 362 km)"),
            (f"{f0(rp[0]['radius_km'])} km", "ferry radius, no passengers"),
        ],
        [
            "Above 10 pax each seat costs fuel: about "
            f"{f0((rp[10]['radius_km'] - rp[16]['radius_km']) / 6)} km of radius per passenger."
        ],
        "EN: Each point is a full mission flown at MGW with the tank-limited fuel; the radius is where the reserve "
        "margin is zero.\nTR: Her nokta MGW'de depo sınırlı yakıtla uçulan tam görev; yarıçap yedek payının sıfır "
        "olduğu yer.",
    )


def p05_wat(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Weight-altitude-temperature hover ceiling."""
    wat = {round(r["mass_kg"], 1): r for r in d["envelope"]["wat"]}
    mgw = wat[round(d["mgw_kg"], 1)]
    lean(
        k,
        (
            "Performance · WAT",
            f"At MGW, ISA+15, power allows OGE hover to {f0(mgw['top_m'])} m on TOP and "
            f"{f0(mgw['mcp_m'])} m on MCP",
            "Energy method, UUM 527E-8 · Johnson (2013) §7.2.5 · rotorcraft.core.envelope.hover_ceiling_vs_mass",
        ),
        (figs["wat"], 6.9),
        [
            (f"{f0(mgw['top_m'])} m", "OGE power ceiling, TOP, MGW"),
            (f"{f0(mgw['mcp_m'])} m", "OGE power ceiling, MCP, MGW"),
            (f"≈ {f0(round(mgw['tail_m'], -2))} m", "tail-rotor limit, MGW, calm air"),
        ],
        [
            f"Every 1,000 kg costs about {f0(wat[8500.0]['top_m'] - wat[9500.0]['top_m'])} m of TOP hover ceiling.",
            f"TOP and MCP are power limits. With the assumed fin factor of {TAIL_WIND_EFFECTIVENESS} the tail rotor limits "
            f"the hover at MGW to about {f0(round(mgw['tail_m'], -2))} m in calm air. The missions hover only at sea level, "
            "so no requirement is affected.",
        ],
        "EN: The ceiling is where available power equals the installed hover power out of ground effect. "
        "The tail rotor sets a lower limit, because its thrust falls with density. That limit depends on the assumed fin "
        "factor of 0.75: with 0.85 it would be about 2,050 m.\n"
        "TR: Tavan, mevcut gücün yer etkisi dışı askı kurulu gücüne eşit olduğu irtifa. Kuyruk rotoru daha "
        "alçak bir sınır koyuyor, çünkü itkisi yoğunlukla düşüyor. Bu sınır varsaydığımız 0,75 fin katsayısına bağlı: 0,85 "
        "ile yaklaşık 2.050 m olurdu.",
    )


def p06_speed_altitude(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Speed-altitude envelope: power, tip-Mach and retreating-blade stall limits."""
    rows = {round(r["altitude_m"]): r for r in d["envelope"]["speed_altitude"]}
    sl, hi = rows[0], rows[max(rows)]
    alt = [h for h in sorted(rows) if rows[h]["vmax_power_kt"] is not None]
    excess = [rows[h]["vmax_power_kt"] - rows[h]["stall_kt"] for h in alt]
    cross = float(np.interp(0.0, excess, alt))
    lean(
        k,
        (
            "Performance · V-h",
            f"Power limits V_max to {f0(sl['vmax_power_kt'])} kt at sea level; above about {f1(cross / 1000)} km "
            "retreating-blade stall takes over",
            "Prouty (1990) Ch. 10 (M 0.92) · Leishman (2006) §6.4.3 · rotorcraft.core.envelope · MGW, ISA+15",
        ),
        (figs["speed_altitude"], 6.9),
        [
            (f"{f0(sl['vmax_power_kt'])} kt", "V_max on MCP, sea level"),
            (f"{f0(sl['tip_mach_kt'])} kt", "advancing tip M 0.92, sea level"),
            (f"{f0(hi['stall_kt'])} kt", f"stall-free limit at {f1(max(rows) / 1000)} km"),
        ],
        [f"V_LRC {kt(d['speeds']['vlrc_m_s'])} kt at 1,830 m sits inside all three limits."],
        "EN: Three limits bound the envelope: available power, the advancing-tip Mach number and stall on the "
        "retreating side.\nTR: Zarfı üç sınır belirliyor: mevcut güç, ilerleyen uç Mach sayısı ve geri giden "
        "taraftaki perdövites.",
    )
