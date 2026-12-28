"""Mach and advance-ratio limits, engine alternatives and the door surround at frame F4."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2, pg
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.app.deck_slides_l import lean
from rotorcraft.common.constants import MR_RPM

__all__ = [
    "u01_mach",
    "u02_advance_ratio",
    "u03_tip_speed",
    "u04_engines",
    "u05_engine_table",
    "u06_door",
]

Data = dict[str, Any]
Figs = dict[str, Path]
_MEMBERS = {
    "header": "Header, F4A to F5",
    "sill": "Sill, F4A to F5",
    "f4_roof": "F4 roof beam",
    "edge_roof": "F4A / F5 roof beam",
    "edge_leg": "F4A / F5 side leg",
}


def u01_mach(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Answer whether any speed passes the speed of sound, M_dd or the 0.92 tip limit."""
    a = d["advance_ratio"]
    days = a["days"]
    lrc = days["Cruise 1830 m, ISA+15"]["lrc"]
    cold = days["Sea level, -40 °C"]
    s = k.slide(
        "Aerodynamics · Mach Limits",
        f"No design point reaches Mach 1; at V_LRC only {100 * lrc['area_fraction']:.1f} % of the disc is beyond M_dd",
        "rotorcraft.core.advance_ratio · Leishman (2006) §5.4 · Prouty (1990) ch. 3, 10 (tip limit 0.92) · M_dd: Bousman (2003)",
    )
    k.picture(s, figs["disc_mach"], 0.83, 1.9, w=5.75)
    rows = [["Day", "Tip Mach V_LRC / V_max", "M − M_dd V_LRC / V_max", "0.92 limit", "Mach 1"]]
    for label, day in days.items():
        lo, hi = day["lrc"], day["vmax"]
        rows.append(
            [
                label.replace("-40", "−40"),
                f"{lo['tip_mach']:.3f} / {hi['tip_mach']:.3f}",
                f"{lo['margin']:+.3f} / {hi['margin']:+.3f}",
                f"{f0(day['speed_limit_kt'])} kt",
                f"{f0(day['sonic_speed_kt'])} kt",
            ]
        )
    k.table(s, 6.75, 1.95, [1.75, 1.35, 1.35, 0.8, 0.75], rows, size=11, row_h=0.42, tint_rows=(1,))
    k.bullets(
        s,
        6.75,
        4.35,
        6.0,
        2.5,
        [
            f"V_max here is the power limit at sea level, {f0(days['Sea level, ISA+15']['vmax']['speed_kt'])} kt.",
            f"The most critical section is at {lrc['radius_ratio']:.2f} R, just inboard of the swept tip. "
            "Its wave drag is already in the power.",
            f"Cold day: at −40 °C the 0.92 limit is {f0(cold['speed_limit_kt'])} kt, so the flight manual needs "
            "a speed limit that falls with temperature.",
            f"Tail rotor: tip Mach {days['Cruise 1830 m, ISA+15']['tail_tip_mach'][0]:.2f} at V_LRC.",
        ],
        size=13,
    )
    k.notes(
        s,
        "EN: Three different questions. Mach 1: not reached at any design condition. Drag divergence: the section Mach "
        f"number normal to the leading edge passes M_dd by {lrc['margin']:.3f} at V_LRC, on {100 * lrc['area_fraction']:.1f} percent of the "
        "disc; the power model already pays for that drag. Tip limit 0.92: met at ISA plus 15 up to the power-limited "
        f"speed; on a standard day at sea level it is {f0(days['Sea level, ISA']['speed_limit_kt'])} knots and at minus 40 degrees {f0(cold['speed_limit_kt'])} knots. "
        "Cold air lowers the speed of sound, so the limit is a cold-day limit, not a hot-day limit.\n"
        "TR: Üç ayrı soru var. Mach 1: hiçbir tasarım koşulunda ulaşılmıyor. Sürükleme ıraksaması: hücum kenarına dik kesit "
        f"Mach sayısı V_LRC'de M_dd'yi {lrc['margin']:.3f} geçiyor, diskin yüzde {100 * lrc['area_fraction']:.1f}'inde; güç modeli bu "
        "sürüklemeyi zaten içeriyor. 0,92 uç sınırı: ISA+15'te güç sınırına kadar sağlanıyor; deniz seviyesinde standart "
        f"günde {f0(days['Sea level, ISA']['speed_limit_kt'])} kt, eksi 40 derecede {f0(cold['speed_limit_kt'])} kt. Soğuk hava ses hızını "
        "düşürdüğü için bu sınır sıcak gün değil soğuk gün sınırı.",
    )


def u02_advance_ratio(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show which limit is used up first as the advance ratio rises."""
    a = d["advance_ratio"]
    rows = a["sweep"]
    lrc = min(rows, key=lambda r: abs(r["speed_kt"] - a["v_lrc_kt"]))
    top, best = rows[-1], max(rows, key=lambda r: r["lift_to_drag"])
    s = k.slide(
        "Aerodynamics · Advance Ratio",
        f"V_LRC is at μ = {lrc['mu']:.2f}, the guideline value; above it stall on the retreating side sets the limit",
        "rotorcraft.core.advance_ratio · Seddon & Newman (2011) ch. 6 · Leishman (2006) §5.4 · Johnson (2013) §6.1.1 · right: 1,830 m, ISA+15, MGW",
    )
    k.picture(s, figs["mu_sweep"], 0.83, 1.9, w=6.6, h=4.95)
    table = [["", "Best L/D", "V_LRC", "V_max"]]
    for name, key, fmt in (
        ("Speed (kt)", "speed_kt", "{:.0f}"),
        ("μ", "mu", "{:.3f}"),
        ("Stall ratio", "stall_ratio", "{:.2f}"),
        ("M − M_dd", "margin", "{:+.3f}"),
        ("L/D, installed", "lift_to_drag", "{:.2f}"),
    ):
        table.append([name, *(fmt.format(r[key]) for r in (best, lrc, top))])
    table.append(
        ["Reverse flow", *(f"{100 * r['reverse_flow_area']:.1f} %" for r in (best, lrc, top))]
    )
    k.table(s, 7.8, 1.95, [1.7, 1.05, 1.0, 1.0], table, size=12, row_h=0.4)
    k.bullets(
        s,
        7.8,
        4.9,
        4.8,
        1.9,
        [
            "μ = V / ΩR compares flight speed with tip speed. It sets the flow difference between the two sides of the disc.",
            f"{f0(top['speed_kt'])} kt is a power limit, not an operating speed: at μ = {top['mu']:.2f} the stall ratio is "
            f"{top['stall_ratio']:.2f}, above 1.",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: Left, the advancing-tip Mach number grows linearly with speed; colder air shifts the line up. Right, each "
        "curve is the used part of one limit, so 1 means the limit is reached. At V_LRC the section Mach number is just at "
        f"drag divergence and the stall ratio is {lrc['stall_ratio']:.2f}. Beyond it stall grows fastest. Textbooks give about 0.40 as the "
        "guideline for a conventional helicopter and about 0.5 as the practical maximum.\n"
        "TR: Solda ilerleyen uç Mach sayısı hızla doğrusal artıyor; soğuk hava çizgiyi yukarı taşıyor. Sağda her eğri bir "
        "sınırın kullanılan kısmı; 1 sınıra ulaşıldığını gösteriyor. V_LRC'de kesit Mach sayısı tam sürükleme ıraksamasında, "
        f"stall oranı {lrc['stall_ratio']:.2f}. Daha hızlıda en çabuk stall büyüyor. Kitaplar klasik helikopter için yaklaşık 0,40 "
        "değerini kılavuz, 0,5 değerini pratik üst sınır veriyor.",
    )


def u03_tip_speed(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the rotor speed between the stall and the Mach border."""
    a = d["advance_ratio"]
    trade = a["tip_speed_trade"]
    own = next(r for r in trade if r["rpm"] == MR_RPM)
    slow, fast = trade[0], trade[-1]
    s = k.slide(
        "Aerodynamics · Rotor Speed Choice",
        f"{f0(MR_RPM)} rpm sits in the narrow window between retreating-blade stall and drag divergence",
        "rotorcraft.core.advance_ratio (same mass and speed, other rotor speeds) · Johnson (2013) §8 · CH-53E: Standard Aircraft Characteristics",
    )
    k.picture(s, figs["tip_speed_space"], 0.83, 1.9, w=7.9, h=4.95)
    k.bullets(
        s,
        9.0,
        1.95,
        3.7,
        3.5,
        [
            f"Slower ({f0(slow['rpm'])} rpm): stall ratio {slow['stall_ratio']:.2f}. Faster ({f0(fast['rpm'])} rpm): M − M_dd "
            f"{fast['margin']:+.3f} and {f0(fast['hover_kw'] - own['hover_kw'])} kW more hover power."
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: Left, tip speed against flight speed. Below a blue line the advance ratio is higher than the label, above a "
        "red line the tip Mach number is higher. The CH-53E at its 170 knot limit sits in the same corner. Right, the same "
        "aircraft with other rotor speeds: below about 240 rpm the retreating blade stalls, above about 250 rpm the "
        "advancing side passes drag divergence. A lower speed would save hover power but needs more blade area.\n"
        "TR: Solda uç hızı ile uçuş hızı. Mavi çizginin altında ilerleme oranı etiketten büyük, kırmızı çizginin üstünde uç "
        "Mach sayısı büyük. CH-53E 170 kt sınırında aynı köşede. Sağda aynı uçak başka devirlerde: yaklaşık 240 rpm altında "
        "geri giden pala stall oluyor, yaklaşık 250 rpm üstünde ilerleyen taraf sürükleme ıraksamasını geçiyor. Düşük devir "
        "hover gücünü azaltır ama daha fazla pala alanı ister.",
    )


def _option(d: Data, name: str) -> dict[str, Any]:
    return next(r for r in d["engine_options"] if r["name"].startswith(name))


def u04_engines(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the aircraft re-sized with other engines and three-engine layouts."""
    three, t901, t64 = (_option(d, n) for n in ("CTS800", "T901", "T64"))
    base = _option(d, "CT7-8A6")
    s = k.slide(
        "DDN 6 · Engine Alternatives",
        "Three smaller engines or a T901-class pair would close the one-engine gap; CT7-8A6 stays the design",
        f"rotorcraft.core.engine_options · screening, same rotor and cabin · full table and data basis: backup slide {pg(d, 'u05_engine_table')}",
    )
    k.picture(s, figs["engine_options"], 0.83, 1.9, w=7.3, h=4.95)
    k.bullets(
        s,
        8.35,
        1.95,
        4.3,
        4.5,
        [
            f"3 × CTS800-4N: {three['mgw_kg'] - base['mgw_kg']:+,.0f} kg gross mass and {three['oei_brief_margin_kw']:+.0f} kW with one engine out, "
            "but a third engine and a new gearbox input.",
            f"CH-53 engines are too big: T64 adds {f0(t64['mgw_kg'] - base['mgw_kg'])} kg and loses a passenger; with the T408 the sizing does not close.",
        ],
        size=13,
    )
    k.notes(
        s,
        "EN: Every bar is the whole aircraft sized again for both missions with that engine. The right side is the hover "
        "power margin at the M1 approach mass with one engine failed and the Design Brief thirty-second rating, 1.37 times MCP. Three engines "
        "lose one third of the power instead of half, the idea of the CH-53E. The T901 is not a certified civil engine and its mass "
        f"is an unverified estimate; with it M2 carries {t901['m2_pax']} passengers. The CT7-8A6 remains because it is certified and "
        "its data are published. This is a screening study: gearbox, installation, cost and centre of gravity are not redesigned.\n"
        "TR: Her çubuk, o motorla iki görev için yeniden boyutlandırılmış uçağın tamamı. Sağ taraf, bir motor arızasında ve Design "
        "Brief'in 30 saniyelik gücüyle (1,37 × MCP) M1 yaklaşma kütlesindeki hover güç payı. Üç motorda gücün yarısı değil üçte biri "
        "kayboluyor; CH-53E'nin fikri bu. T901 sertifikalı sivil motor değil ve kütlesi doğrulanmamış bir tahmin; onunla M2'de "
        f"{t901['m2_pax']} yolcu taşınıyor. CT7-8A6 kalıyor, çünkü sertifikalı ve verileri yayımlı. Bu bir ön eleme çalışması: dişli "
        "kutusu, yerleşim, maliyet ve ağırlık merkezi yeniden tasarlanmadı.",
    )


def u05_engine_table(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """List the numbers and the data basis of every engine option."""
    s = k.slide(
        "Backup · Engine Alternatives",
        "Re-sized aircraft with each engine: masses, fuel and one-engine margins",
        "EASA TCDS IM.E.010, E.009, E.232 · UK CAA PT6C-67E · GE T64, T901, T408 data sheets · rotorcraft.core.engine_options",
    )
    head = [
        "Engines",
        "kg each",
        "MCP kW",
        "MGW kg",
        "Empty kg",
        "M2 fuel kg",
        "M2 pax",
        "Hover / MCP",
        "OEI Brief",
        "OEI rated",
    ]
    rows = [head]
    for r in d["engine_options"]:
        name = f"{r['count']} × {r['name']}"
        start = [name, f0(r["dry_mass_kg"]), f0(r["mcp_kw"])]
        if not r["closes"]:
            rows.append([*start, "no closure", *["-"] * 6])
            continue
        rated = r["oei_published_margin_kw"]
        rows.append(
            [
                *start,
                f0(r["mgw_kg"]),
                f0(r["empty_kg"]),
                f0(r["m2_fuel_kg"]),
                f0(r["m2_pax"]),
                f2(r["hover_mcp_fraction"]),
                f"{r['oei_brief_margin_kw']:+.0f}",
                "-" if rated is None else f"{rated:+.0f}",
            ]
        )
    k.table(
        s,
        0.83,
        1.95,
        [2.8, 0.85, 0.9, 1.1, 1.0, 1.1, 0.85, 1.1, 1.0, 1.0],
        rows,
        size=12,
        row_h=0.33,
        tint_rows=(1,),
    )
    k.bullets(
        s,
        0.83,
        5.75,
        11.8,
        1.1,
        [
            "OEI margins in kW at the M1 approach mass: Brief = 1.37 MCP for 30 s, rated = published 30 s or 2.5 min power.",
            "Certified engines without a published fuel flow keep the CT7-family SFC. T901 mass and fuel flow and the T901 and T408 MCP are estimates.",
        ],
        size=12,
    )
    k.notes(
        s,
        "EN: The columns come from the same sizing loop as the design. Where no data sheet gives a value, the assumption is "
        "listed below the table.\nTR: Sütunlar tasarımla aynı boyutlandırma döngüsünden geliyor. Veri sayfasında olmayan "
        "değerler için kabul tablonun altında yazıyor.",
    )


def u06_door(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the load path and the preliminary members around the aft door at frame F4."""
    door = d["door_surround"]
    s = lean(
        k,
        (
            "Systems · Door Surround at F4",
            "The aft door cuts main frame F4; a header and two edge frames carry its load around the opening",
            "rotorcraft.core.door_surround · CS 29.303, 29.337 (3.5 × 1.5) · 7050-T7451 plate · preliminary: no joints, fatigue or crash case",
        ),
        (figs["door_surround"], 7.0),
        [],
        [],
        f"EN: Frame F4 carries {f0(door['f4_load_n'] / 1000)} kilonewtons ultimate from the gearbox mounts, half on each side. The door removes "
        "its side legs, so a header beam above the door hands the load to a new frame F4A in front of the door and to frame F5 "
        "behind it. A sill closes the ring. Cracks in the UH-60 transmission frames show that joints and "
        "fatigue decide such a frame, so a finite element model is the next step.\n"
        f"TR: F4 çerçevesi dişli kutusu bağlantılarından {f0(door['f4_load_n'] / 1000)} kN nihai yük taşıyor, yarısı her yanda. Kapı yan bacakları "
        "kaldırdığı için kapının üstündeki kiriş yükü kapının önündeki yeni F4A çerçevesine ve arkasındaki F5'e aktarıyor; eşik kirişi "
        "halkayı kapatıyor. UH-60 şanzıman çerçevelerindeki çatlaklar, böyle bir çerçevede bağlantı ve yorulmanın belirleyici "
        "olduğunu gösteriyor; sonraki adım sonlu eleman modeli.",
    )
    rows = [["Member", "No.", "Depth × cap × t / web (mm)", "Margin", "kg"]]
    for key, name in _MEMBERS.items():
        m = door["members"][key]
        depth, cap, thick, web = (f"{v:.0f}" for v in m["size_mm"])
        low = min(m["margins"].values())
        rows.append(
            [
                name,
                str(m["count"]),
                f"{depth} × {cap} × {thick} / {web}",
                f"{low:+.2f}",
                f1(m["mass_kg"]),
            ]
        )
    rows.append(["Total", "", "", "", f1(door["mass_kg"])])
    k.table(s, 8.0, 1.95, [1.55, 0.4, 1.65, 0.65, 0.6], rows, size=10.5, row_h=0.36, bold_rows=(6,))
    k.text(
        s,
        8.0,
        4.7,
        4.85,
        2.1,
        [
            "Margin = allowable / ultimate stress − 1; every member is positive.",
            f"Headroom under the F4 roof beam: {f2(door['headroom_under_f4_m'])} m.",
            "The mass is gross. It fits in the empty-mass growth allowance, so the frozen gross mass stays.",
        ],
        size=13,
        bold=False,
        color=GREY,
    )
