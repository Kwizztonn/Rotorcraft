"""Lean main slides: one chart, three numbers, three takeaways at >= 14 pt (ADR 0015).

Each slide here replaces a dense table slide in the main sections; the full table slide
moves to the backup section unchanged, so no number is lost and none is shown twice.
"""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2, kt, pg
from rotorcraft.app.deck_kit import GREY, NAVY, TEAL, TINT, DeckKit
from rotorcraft.common.constants import MR_TAPER_RATIO, MR_TWIST_DEG

__all__ = [
    "l01_compliance",
    "l02_helicopters",
    "l03_waterfall",
    "l04_weights",
    "l05_sweep",
    "l06_tail",
    "l07_powerplant",
    "l08_hydraulics",
    "lean",
]

Data = dict[str, Any]
Figs = dict[str, Path]
_RIGHT_X = 8.35  # right column for numbers and takeaways
_RIGHT_W = 4.25


def lean(
    k: DeckKit,
    head: tuple[str, str, str],
    picture: tuple[Path, float],
    stats: list[tuple[str, str]],
    takeaways: list[str],
    notes: str,
) -> object:
    """Chart on the left, up to three stat callouts and the takeaways on the right."""
    s = k.slide(*head)
    path, width = picture
    k.picture(s, path, 0.83, 1.95, w=width, h=4.9)
    y = 1.95
    for value, label in stats:
        k.stat(s, _RIGHT_X, y, value, label, color=NAVY)
        y += 1.08
    k.bullets(s, _RIGHT_X, y + 0.05, _RIGHT_W, 6.85 - y, takeaways, size=14)
    k.notes(s, notes)
    return s


def _detail(d: Data, builder: str) -> str:
    return f"Full table: backup slide {pg(d, builder)}."


def l01_compliance(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """RFP compliance as twelve status tiles; the matrix is in the backup."""
    o, yc = d["oei"], d["rev3"]["yaw_candidates"]["cases"]["Rev3 rotor, Ø3.38"]
    s = k.slide(
        "Design Brief",
        "The RFP is met by calculation, ditching is a concept; the §2.5 rotor task is out of scope",
        f"Bell/VFS 44th SDC RFP Rev. 2 §§2.2-2.5 · {_detail(d, 's03_compliance')}",
    )
    tiles = [
        ("D-value ≤ 20.88 m", f"{f2(d['turning_d_value_m'])} m", TEAL),
        ("FPSO deck ≤ 12 t", f"{f0(d['m1']['approach_kg'])} kg", TEAL),
        ("M1: 16 pax, 193 km", f"MGW {f0(d['mgw_kg'])} kg", TEAL),
        ("M2: 362 km, full tanks", f"{d['m2']['pax']} pax", TEAL),
        ("Cruise at V_LRC", f"{kt(d['speeds']['vlrc_m_s'])} kt", TEAL),
        ("Yaw, 0-35 kt any wind", f"min {min(yc[0]) / 1000:+.2f} kN", TEAL),
        ("Cyclic / flapping", f"{f1(d['flapping']['aft_deg'])}° of ±10°", TEAL),
        ("OEI at the FPSO", f"N_R ≥ {100 * o['landing']['m1']['nr_min']:.0f} %", TEAL),
        ("Ditching, egress", f"floats {f1(d['ditching']['total_m3'])} m³", NAVY),
        ("Fleet and cost", f"{d['fleet']['calm']['aircraft']} aircraft", TEAL),
        ("Table XX, SI + US", "15 items", TEAL),
        ("§2.5 droop, fan plot", "struck (course)", GREY),
    ]
    for i, (req, value, color) in enumerate(tiles):
        x, y = 0.83 + (i % 4) * 2.98, 1.95 + (i // 4) * 1.55
        k.backdrop(s, x, y, 2.82, 1.4, TINT)
        k.text(s, x + 0.15, y + 0.12, 2.55, 0.4, [req], size=14, color=GREY, bold=False)
        k.text(s, x + 0.15, y + 0.52, 2.55, 0.5, [value], size=20, color=NAVY)
        status = {TEAL: "Met", NAVY: "Concept", GREY: "Out of scope"}[color]
        k.text(s, x + 0.15, y + 0.98, 2.55, 0.3, [status], size=13, color=color)
    k.notes(
        s,
        "EN: Twelve tiles, one per shall of the RFP, each with our number. The course version of the brief strikes "
        "the graduate rotor task (§2.5); the full matrix with the slide for every line is in the backup.\n"
        "TR: RFP'deki her 'shall' için bir kutu ve bizim sayımız. Ders sürümündeki brief §2.5 rotor görevini "
        "çıkarıyor; her satırın slayt numarasıyla tam matris yedek bölümde.",
    )


def l02_helicopters(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Place Team 3 among the reference helicopters with three numbers."""
    offshore = [h for h in d["rev3"]["helicopters"] if h["d_value_m"] and h["mtow_kg"]]
    loads = [h["disk_loading_kg_m2"] for h in offshore]
    lean(
        k,
        (
            "Helicopter Selection",
            "Nine references bound the geometry; Team 3 sits inside the offshore class",
            f"OEM data and EASA TCDS (team re-evaluation, 30 Nov) · {_detail(d, 'f01_helicopters')}",
        ),
        (figs["helicopters"], 7.2),
        [
            (f"{f2(d['turning_d_value_m'])} m", "D-value, limit 20.88 m"),
            (
                f"{f1(d['hover']['disk_loading_kg_m2'])} kg/m²",
                f"disk loading (class {min(loads):.0f}-{max(loads):.0f})",
            ),
            (f"{f2(d['mgw_kg'] / 1000)} t", "MGW, between AW189 and H175"),
        ],
        [
            "AW189, H175, Bell 525, H225, S-92A set the size range.",
            "AW139 and H160 cannot seat 16; UH-60A and AS532 are rotor references.",
        ],
        "EN: The five offshore types bound our size; our D-value sits on the class trend and our disk loading at the "
        "lower end of the band.\nTR: Beş açık deniz tipi boyutumuzu sınırlıyor; D-değerimiz sınıf eğilimi üzerinde, "
        "disk yüklemesi bandın alt ucunda.",
    )


def l03_waterfall(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """MGW waterfall with the three moves that matter."""
    wf = d["rev3"]["waterfall"]
    afdd = wf[-3]["mgw_kg"] - wf[-4]["mgw_kg"]
    hub = wf[-2]["mgw_kg"] - wf[-3]["mgw_kg"]
    lean(
        k,
        (
            "Mass Closure",
            f"Rev3.9 closes at {f1(d['mgw_kg'])} kg, {f0(d['rev2_mgw_kg'] - d['mgw_kg'])} kg below Rev2",
            f"rotorcraft.core.trade_studies · each step re-closes MGW on Mission 1 · {_detail(d, 'f04_waterfall')}",
        ),
        (figs["waterfall"], 7.2),
        [
            (f"{afdd:+.0f} kg", "AFDD masses replace the team budget"),
            (f"{hub:+.0f} kg", "hub raised 0.50 m for blade clearance"),
            (f"{wf[-1]['m2_ten_margin_kg']:+.0f} kg", "M2 reserve with 10 pax at the end"),
        ],
        [
            "Each bar is a full re-closure on Mission 1, not an increment estimate.",
            "The Rev3 decisions (fuel law, rotor, tail) changed MGW by only −26 kg.",
        ],
        "EN: Rev3 decisions closed below Rev2; the AFDD empty mass is the largest single move; the hub raise and the "
        "tip change are small.\nTR: Rev3 kararları Rev2'nin altında kapandı; en büyük adım AFDD boş kütlesi; göbek "
        "yükseltmesi ve uç değişimi küçük.",
    )


def l04_weights(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Empty-mass check: team budget against AFDD, three numbers and the render."""
    m = d["mass"]
    lean(
        k,
        (
            "Weight Check",
            f"AFDD equations put the empty mass at {f0(d['empty_kg'])} kg; the team budget was "
            f"{f0(m['team_sum_kg'] - m['group_sum_kg'])} kg heavy",
            f"Johnson, NDARC Theory 1.6 §19 (AFDD82/83/84) · {_detail(d, 's08_weights')}",
        ),
        (figs["exploded"], 6.2),
        [
            (f"{f0(m['team_sum_kg'])} kg", "team budget, no source per group"),
            (f"{f0(m['group_sum_kg'])} kg", f"AFDD build-up, ±{f0(m['uncertainty_kg'])} kg (RSS)"),
            (f"{d['empty_kg'] / d['mgw_kg']:.3f}", "empty / MGW (H175 about 0.60)"),
        ],
        [
            "The gap is six times the AFDD error band: AFDD adopted.",
            "Most of it is the fuselage; the drive goes the other way.",
        ],
        "EN: Every group with an AFDD equation is now computed from the design; the gap to the team budget is far "
        "outside the AFDD error.\nTR: AFDD denklemi olan her grup tasarımdan hesaplanıyor; takım bütçesiyle fark AFDD "
        "hatasının çok dışında.",
    )


def l05_sweep(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Rotor sweep: the adopted point and the screens."""
    pts = d["rev3"]["sweep"]
    ok = [p for p in pts if p["stall145"] <= 1.0 and p["mach145"] <= 0.85]
    lean(
        k,
        (
            "DDN 2 · Rotor Sweep",
            f"{len(pts)} rotors swept: {f0(MR_TWIST_DEG)}° twist and taper {MR_TAPER_RATIO} are best in hover at every blade count",
            f"rotorcraft.core.rotor_sweep · σ_e = 0.114 · MGW, 1,830 m, ISA+15 · {_detail(d, 'f05_sweep')}",
        ),
        (figs["sweep"], 7.2),
        [
            (f"{len(ok)} of {len(pts)}", "pass stall f ≤ 1 and M_adv ≤ 0.85 at 145 kt"),
            (f"{f0(d['hover']['installed_kw'])} kW", "hover, installed, adopted rotor"),
        ],
        [
            "More twist unloads the tip in hover; taper cuts tip weight and stall at speed.",
            "Lower rpm and R = 8.4 m stay Rev4 options (drive mass, boom length).",
        ],
        "EN: The sweep fixes solidity and varies blade count, radius, rpm, twist and taper; the adopted twist and "
        "taper are the best in hover at every blade count.\nTR: Tarama katılığı sabit tutup pala sayısı, yarıçap, devir, burulma ve "
        "incelmeyi değiştiriyor; seçilen burulma ve incelme her pala sayısında askıda en iyisi.",
    )


def l06_tail(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Tail-rotor diameter: margins against wind, three numbers."""
    y = d["yaw"]
    worst = max(y["mgw"]["worst_n"])
    tails = {t["diameter_m"]: t for t in y["tails"]}
    lean(
        k,
        (
            "DDN 3 · Tail Rotor",
            "Ø3.38 m is kept: positive margin in every wind up to 35 kt, tip gap above the 0.30 m rule",
            f"Johnson, NDARC Theory 1.6 §11-2 · Leishman (2006) Ch. 6 · {_detail(d, 's20_tail')}",
        ),
        (figs["yaw_candidates"], 7.2),
        [
            (
                f"{(0.75 * tails[3.38]['capacity_n'] - worst) / 1000:+.2f} kN",
                "worst margin over 0-35 kt, any heading",
            ),
            (f"{f2(tails[3.38]['gap_m'])} m", "tip gap to the main disc (≥ 0.30 m)"),
            (f"Ø{y['ndarc_diameter_m']:.2f} m", "NDARC regression for our W/A"),
        ],
        [
            "Ø3.10 m falls short in the worst wind.",
            f"Ø3.40 m adds {(tails[3.4]['capacity_n'] - tails[3.38]['capacity_n']) * 0.75 / 1000:.2f} kN "
            "but sits exactly on the 0.30 m gap rule.",
        ],
        "EN: The design case is wind up to 35 kt from any direction at MGW and minimum weight; a light side wind "
        "needs the most thrust, and 75 % of the thrust limit must cover it.\nTR: Tasarım durumu MGW ve minimum ağırlıkta her yönden 35 kt'ye kadar rüzgâr; en çok itkiyi hafif yan "
        "rüzgâr istiyor ve itki sınırının %75'i bunu karşılamalı.",
    )


def l07_powerplant(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Powerplant: ratings as stat callouts beside the engine render."""
    r = d["ratings"]
    margin = r["mcp_aeo_kw"] - d["hover"]["installed_kw"]
    s = lean(
        k,
        (
            "DDN 6 · Powerplant",
            f"Two CT7-8A6 engines give {f0(margin)} kW hover margin and {f0(r['oei30_kw'])} kW OEI for 30 s",
            f"RFP DDN 6 (110 % / 137 % MCP) · EASA TCDS IM.E.010 (CT7) · {_detail(d, 's22_powerplant')}",
        ),
        (assets / "engine_bay_render.png", 6.6),
        [
            (f"{f0(r['mcp_aeo_kw'])} kW", "MCP, both engines, SL ISA+15"),
            (f"{f0(margin)} kW", f"above the {f0(d['hover']['installed_kw'])} kW hover need"),
            (f"{f0(r['oei30_kw'])} kW", "one engine, 30 s rating"),
        ],
        ["S-92A family engine, 245.9 kg dry; fuel flow from GE MCP data."],
        "EN: The ratings come from the type certificate and the RFP lapse; the full rating table with SI and US units "
        "is in the backup.\nTR: Değerler tip sertifikasından ve RFP düşüşünden; SI ve ABD birimli tam tablo yedekte.",
    )
    k.text(
        s,
        0.83,
        5.9,
        7.0,
        0.8,
        ["Illustrative engine-bay render (team 3-D model)"],
        size=12,
        color=GREY,
        bold=False,
    )


def l08_hydraulics(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Hydraulic architecture with the mass table moved to the backup."""
    lean(
        k,
        (
            "Systems · Hydraulics",
            "Two MGB-driven hydraulic systems feed every flight servo; one loss keeps full control",
            f"NASA NDARC Theory §19-7 · UUM 527E Systems lecture · {_detail(d, 'h01_hydraulics')}",
        ),
        (figs["hydraulics"], 7.3),
        [],
        [
            "Pumps sit on the MGB accessory drive: pressure holds in autorotation and after an engine failure.",
            "Each system drives one stage of the three dual-tandem main servos and the tail servo.",
            "Gear, brakes and rotor brake sit behind a priority valve on system 2.",
        ],
        "EN: Two independent systems, both driven by the main gearbox; the AFDD masses are in the backup.\n"
        "TR: Ana dişli kutusundan tahrikli iki bağımsız sistem; AFDD kütleleri yedekte.",
    )
