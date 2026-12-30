"""Rev3 slides: selection, fuel audit, blade sweep, mast, literature and layout."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2, panel, pg
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.common.constants import (
    CT7_PART_POWER_SFC_KG_KWH,
    FUEL_IMBALANCE_LIMIT_KG,
    FUEL_X_M,
    GEAR_MASS_FRACTION,
    INSTALLATION_LOSS,
    MIN_AISLE_WIDTH_M,
    MR_BLADES,
    MR_HUB_HEIGHT_M,
    MR_HUB_STATION_M,
    MR_RADIUS_M,
    MR_TAPER_RATIO,
    MR_TWIST_DEG,
    REV31_HUB_HEIGHT_M,
    REV31_MGW_KG,
    S92A_AVERAGE_FUEL_FLOW_KG_H,
    SEAT_WIDTH_M,
)

__all__ = [
    "f01_helicopters",
    "f02_fuel_laws",
    "f03_fuel_ledger_audit",
    "f04_waterfall",
    "f05_sweep",
    "f06_lit_planform",
    "f07_lit_limits",
    "f08_mast",
    "f09_engines",
    "f10_layout",
    "f11_group_weights",
    "f12_cg_table",
    "f13_gear_systems",
]

Data = dict[str, Any]
Figs = dict[str, Path]
_LAW_NAMES = {
    "ct7_family": "CT7 MCP flow (adopted)",
    "team": "Team law (Rev3)",
    "lecture_rtm322": "Lecture RTM322 chart",
    "ndarc_typical": "NDARC RPTEM typical",
}


def f01_helicopters(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the expanded reference-helicopter selection."""
    hs = d["rev3"]["helicopters"]
    s = k.slide(
        "Helicopter Selection · Reference Data",
        "Rotor, D-value, MTOW and disk loading of the nine references, Team 3 in the last row",
        "OEM data and EASA TCDS as compiled in the team re-evaluation (30 Nov) · disk loading m/(πR²) computed",
    )
    rows = [["Type", "Pax", "Ø / N_b", "D (m)", "MTOW t", "m/A"]]
    for h in hs:
        rows.append(
            [
                h["name"],
                h["passengers"].split(" ")[0],
                f"{f2(h['rotor_diameter_m'])} / {h['blades']}",
                "-" if h["d_value_m"] is None else f2(h["d_value_m"]),
                "-" if h["mtow_kg"] is None else f2(h["mtow_kg"] / 1000),
                "-" if h["disk_loading_kg_m2"] is None else f1(h["disk_loading_kg_m2"]),
            ]
        )
    rows.append(
        [
            "Team 3",
            "16",
            f"{f2(2 * MR_RADIUS_M)} / {MR_BLADES}",
            f2(d["turning_d_value_m"]),
            f2(d["mgw_kg"] / 1000),
            f1(d["hover"]["disk_loading_kg_m2"]),
        ]
    )
    k.table(
        s,
        0.83,
        1.95,
        [3.0, 1.2, 2.1, 1.5, 1.6, 1.5],
        rows,
        size=12,
        row_h=0.33,
        tint_rows=(len(rows) - 1,),
    )
    k.text(
        s,
        0.83,
        5.85,
        10.9,
        0.9,
        [
            "Five offshore types (AW189, H175, Bell 525, H225, S-92A) set the size range; AW139 and H160 show the "
            "smaller envelope that cannot seat 16; UH-60A and AS532 are rotor-geometry and airloads references."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: We extended the five-aircraft benchmark with the AW139 and H160, which are below our seat requirement, and "
        "with the UH-60A and AS532 for rotor geometry. Our D-value sits on the class trend and our disk loading is at the "
        "lower end of the offshore band. The S-92A lists a main, an intermediate and a tail gearbox, the same drive layout "
        "we use.\n"
        "TR: Beş uçaklık emsal setini 16 koltuk isterini karşılamayan AW139 ve H160 ile, rotor geometrisi için UH-60A ve "
        "AS532 ile genişlettik. D-value değerimiz sınıf eğilimi üzerinde, disk yüklememiz offshore bandının alt ucunda. "
        "S-92A ana, ara ve kuyruk dişli kutusunu ayrı listeliyor; bizim aktarma düzenimiz de böyle.",
    )


def f02_fuel_laws(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Fuel law rebuilt from the selected engine's MCP fuel flow; cross-checks."""
    fa = d["fuel_audit"]
    laws = fa["laws"]
    cruise = next(s for s in d["m1"]["segments"] if s["kind"] == "LRC")
    sfc_cruise = cruise["fuel_flow_kg_h"] / cruise["power_kw"] * (1.0 - INSTALLATION_LOSS)
    ge_gap_pct = 100.0 * (1.0 - sfc_cruise / CT7_PART_POWER_SFC_KG_KWH)
    spread = max(v["mgw_kg"] for v in laws.values()) - min(v["mgw_kg"] for v in laws.values())
    s = k.slide(
        "Fuel · Engine Fuel Law",
        f"Fuel is rebuilt from the CT7's own MCP fuel flow; four laws span {f0(spread)} kg of MGW",
        "RFP §6 · GE T700/T6A1 datasheet (MCP SFC 0.452 lb/shp-h) · GE ERF 1986 paper 84 (0.328 kg/kWh) · "
        "NDARC 1.6 §18-7 · propulsion notes slide 63 · S-92A+ TI",
    )
    k.picture(s, figs["fuel_laws"], 0.83, 1.9, w=6.4)
    rows = [["Law (2 engines)", "a kg/h", "b kg/kWh", "MGW kg", "M2 kg"]]
    for key, name in _LAW_NAMES.items():
        law = laws[key]
        rows.append(
            [
                name,
                f1(law["intercept_kg_h"]),
                f"{law['slope_kg_kwh']:.3f}",
                f0(law["mgw_kg"]),
                f"{law['m2_ten_margin_kg']:+.1f}",
            ]
        )
    k.table(
        s, 7.55, 1.95, [2.2, 0.75, 0.85, 0.85, 0.65], rows, size=10.5, row_h=0.31, tint_rows=(1,)
    )
    y = k.equations(s, 7.55, 3.65, ["ct7law", "rptem"], size=11.5, gap=0.1)
    chk = fa["s92_check"]
    k.text(
        s,
        7.55,
        y + 0.05,
        5.0,
        1.6,
        [
            (
                f"Checks: the law returns GE's MCP flow by construction. At our cruise it gives "
                f"{sfc_cruise:.3f} kg/kWh, {ge_gap_pct:.0f} % below GE's {CT7_PART_POWER_SFC_KG_KWH} for the class at "
                f"part power (re-closed at GE's value: MGW {fa['sensitivities']['flow_ge_part_power']['mgw_kg'] - d['mgw_kg']:+.0f} kg, "
                f"M2 {fa['sensitivities']['flow_ge_part_power']['m2_pax']:.0f} pax). At 135 KTAS it "
                f"burns {f0(chk[1]['flow_kg_h'])}-{f0(chk[2]['flow_kg_h'])} kg/h at 11-12 t (S-92A+ average "
                f"{f0(S92A_AVERAGE_FUEL_FLOW_KG_H)} kg/h).",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.notes(
        s,
        "EN: RFP section 6 allows a known engine's weight, MCP and fuel flow at MCP. GE does not publish an SFC for the "
        "CT7-8A6; the closest published value is the T700/T6A1, the military CT7-6, at 0.452 lb/shp-h at MCP. We take "
        "that MCP fuel flow and NASA NDARC's part-load shape (20 % of the MCP flow as the referred idle part). The team "
        f"law of Rev3 was close: it changes MGW by only {f0(laws['team']['mgw_kg'] - laws['ct7_family']['mgw_kg'])} kg "
        "on the same aircraft, because it was 10 % high at MCP and low at idle. The lecture RTM322 chart and the NDARC "
        "typical engine bracket the result.\n"
        "TR: RFP bölüm 6 bilinen bir motorun ağırlığını, MCP'sini ve MCP'deki yakıt debisini kullanmaya izin veriyor. GE "
        "CT7-8A6 için SFC yayımlamıyor; en yakın yayımlanmış değer askeri CT7-6 olan T700/T6A1'in MCP'deki 0,452 "
        "lb/shp-h'si. Bu MCP debisini ve NASA NDARC'ın kısmi yük biçimini (MCP debisinin %20'si indirgenmiş rölanti "
        "kısmı) kullanıyoruz. Rev3 takım yasası yakındı: aynı uçakta MGW'yi yalnız "
        f"{f0(laws['team']['mgw_kg'] - laws['ct7_family']['mgw_kg'])} kg değiştiriyor; MCP'de %10 yüksek, rölantide "
        "düşüktü. Ders RTM322 grafiği ve NDARC tipik motoru sonucu iki yandan sınırlıyor.",
    )


def f03_fuel_ledger_audit(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Segment-by-segment audit of the Mission 1 ledger."""
    fa = d["fuel_audit"]
    sens = fa["sensitivities"]
    s = k.slide(
        "Fuel · Mission Ledger",
        "Every RFP segment is in the ledger; the mid-mass rule is exact to 0.01 kg",
        "RFP §2.3 segment list · rotorcraft.core.mission · test_ledger_matches_fine_integration (200 sub-steps)",
    )
    rows = [["M1 segment", "P kW", "ṁ kg/h", "min", "fuel kg"]]
    for seg in d["m1"]["segments"]:
        rows.append(
            [
                seg["name"],
                f0(seg["power_kw"]),
                f0(seg["fuel_flow_kg_h"]),
                f1(seg["time_s"] / 60),
                f1(seg["fuel_kg"]),
            ]
        )
    k.table(s, 0.83, 1.9, [2.9, 0.9, 0.95, 0.75, 0.95], rows, size=10, row_h=0.285)
    srows = [["Sensitivity (re-closed)", "MGW kg", "ΔMGW", "M2 kg"]]
    for key, name in (
        ("cruise_cap_135", "Cruise capped at 135 KTAS (Rev2)"),
        ("descent_relief_k1", "Descent relief k = 1"),
        ("flow_plus_5pct", "Fuel flow +5 %"),
        (
            "flow_ge_part_power",
            f"Flow at GE SFC (+{100 * (d['fuel_audit']['ge_flow_scale'] - 1):.0f} %)",
        ),
    ):
        r = sens[key]
        srows.append(
            [
                name,
                f0(r["mgw_kg"]),
                f"{r['mgw_kg'] - d['mgw_kg']:+.1f}",
                f"{r['m2_ten_margin_kg']:+.1f}",
            ]
        )
    k.table(s, 7.75, 1.95, [2.35, 0.85, 0.75, 0.75], srows, size=10.5, row_h=0.31)
    k.text(
        s,
        7.75,
        4.65,
        4.8,
        2.2,
        [
            ("What we checked", {"size": 12.5, "color": GREY}),
            (
                "Segments, powers and times follow RFP §2.3; take-off and landing use the full TOP rating; reserves are "
                "flown at 915 m. Climb at MCP reaches 1,830 m in about 2 min because AEO MCP is twice the minimum "
                "power; a transmission or comfort limit would lengthen it but barely changes the fuel.",
                {"bold": False, "size": 11.5},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The table is the Mission 1 ledger as flown in the model. We re-integrated every segment with 200 sub-steps and "
        "the difference stays below 0.01 kg, so numerics are not the issue. The modelling choices that matter are listed "
        "on the right with their effect on MGW.\n"
        "TR: Tablo modelde uçulan M1 defteri. Her bölümü 200 alt adımla yeniden entegre ettik, fark 0,01 kg'ın altında; "
        "sayısal yöntem sorun değil. Önemli olan modelleme seçimleri sağda, MGW etkileriyle birlikte.",
    )


def f04_waterfall(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """MGW change from Rev2 to Rev3.9 as a step table (the chart is on the main slide)."""
    wf = d["rev3"]["waterfall"]
    rev3, afdd = wf[3]["mgw_kg"], wf[-3]["mgw_kg"] - wf[-4]["mgw_kg"]
    hub = wf[-2]["mgw_kg"] - wf[-3]["mgw_kg"]
    tip = wf[-1]["mgw_kg"] - wf[-2]["mgw_kg"]
    fixes = wf[-3]["mgw_kg"] - REV31_MGW_KG
    s = k.slide(
        "Mass Closure · Step Table",
        f"Each step re-closes Mission 1: AFDD masses −{f0(-afdd)} kg, hub raise +{f0(hub)} kg, M2 margin "
        f"{wf[-1]['m2_ten_margin_kg']:+.1f} kg at the end",
        "rotorcraft.core.trade_studies · each step re-closes MGW on Mission 1 with the Rev3.9 models · ADR 0004-0034",
    )
    rows = [["Step", "MGW kg", "M2 10 pax kg"]]
    rows.append(["Rev2 (old fuel law, 135 KTAS)", f1(d["rev2_mgw_kg"]), "+1.8"])
    rows += [[w["label"], f1(w["mgw_kg"]), f"{w['m2_ten_margin_kg']:+.1f}"] for w in wf]
    k.table(
        s, 0.83, 1.9, [4.2, 1.3, 1.6], rows, size=11.5, row_h=0.34, tint_rows=(5, len(rows) - 1)
    )
    k.text(
        s,
        8.3,
        1.9,
        4.4,
        4.9,
        [
            ("Why each Rev3.1 to Rev3.9 step", {"size": 13, "color": GREY}),
            (
                "CT7 fuel flow: RFP §6 lets us use the selected engine's MCP flow (GE data).",
                {"bold": False, "size": 10},
            ),
            (
                "Bousman airfoils: measured C_l,max and M_dd replace the surrogate polar.",
                {"bold": False, "size": 10},
            ),
            (
                "AFDD masses: every group with an NDARC equation.",
                {"bold": False, "size": 10},
            ),
            (
                f"Hub {REV31_HUB_HEIGHT_M} → {MR_HUB_HEIGHT_M} m: the blade at the flapping stop clears the cabin.",
                {"bold": False, "size": 10},
            ),
            (
                f"Swept anhedral tip: {tip:+.1f} kg (fuel-driven sizing; the gain is in hover).",
                {"bold": False, "size": 10},
            ),
            (
                f"Model fixes (blade chord, H-force) and the Rev3.3-3.9 models (lapse, sponson fuel, drag build-up, 5 % download) "
                f"shift every bar: {fixes:+.0f} kg on the published Rev3.1 ({f1(REV31_MGW_KG)} kg).",
                {"bold": False, "size": 10},
            ),
        ],
        space_after=4,
    )
    k.notes(
        s,
        f"EN: The first four steps are the Rev3 decisions, which closed at {f1(rev3)} kg. Rev3.1 adds three calculation "
        "corrections: the engine-specific fuel law and the measured airfoil data each move MGW by a few kilograms; the "
        f"AFDD empty mass removes {f0(-afdd)} kg, because the team's fuselage budget was far above the AFDD body equation. "
        f"Rev3.2 raises the hub {f2(MR_HUB_HEIGHT_M - REV31_HUB_HEIGHT_M)} m "
        f"for blade clearance (mast tube and its drag: +{f0(hub)} kg). An independent re-check found two model errors that "
        "now apply to every bar: the AFDD blade weight takes the mean chord from root cutout to tip (NDARC §11-2), and the "
        "profile power includes the work against the rotor H-force (Leishman Ch. 5). Rev3.3 then applies the lecture "
        "power lapse and drops the droop tip masses on every bar. Together they move the published Rev3.1 closure of "
        f"{f1(REV31_MGW_KG)} kg by {fixes:+.0f} kg. Rev3.4 adds the 20° swept, 20° anhedral tip: {tip:+.1f} kg, because "
        "the sizing mission is fuel-driven and the anhedral credit is a hover-only induced-power gain. Rev3.5 to Rev3.9 "
        "changed models, not configuration steps: sponson fuel, the Prouty Ch. 4 drag build-up and the 5 % hover download re-close every bar.\n"
        f"TR: İlk dört adım Rev3 kararları; {f1(rev3)} kg'da kapanmıştı. Rev3.1 üç hesap düzeltmesi ekliyor: motora özgü "
        "yakıt yasası ve ölçülmüş profil verisi MGW'yi birkaç kilogram oynatıyor; AFDD boş kütlesi "
        f"{f0(-afdd)} kg düşürüyor, çünkü takımın gövde bütçesi AFDD gövde denkleminin çok üstündeydi. Rev3.2 pala açıklığı için göbeği {f2(MR_HUB_HEIGHT_M - REV31_HUB_HEIGHT_M).replace('.', ',')} m "
        f"yükseltiyor (direk borusu ve sürüklemesi: +{f0(hub)} kg). Bağımsız kontrol iki model hatası buldu; artık her "
        "sütunda düzeltilmiş: AFDD pala ağırlığı kök kesiminden uca ortalama veteri alıyor (NDARC §11-2) ve profil gücü "
        f"rotor H-kuvvetine karşı yapılan işi içeriyor (Leishman Bölüm 5). Rev3.3 her sütunda dersin güç düşüş yasasını "
        f"kullanıyor ve droop uç kütlelerini kaldırıyor. Hepsi birlikte sunulan Rev3.1 kapanışını ({f1(REV31_MGW_KG)} kg) "
        f"{fixes:+.0f} kg değiştiriyor. Rev3.4 20° süpürmeli, 20° anhedrallı ucu ekliyor: {tip:+.1f} kg; boyutlandırma "
        "yakıt güdümlü ve anhedral kazancı yalnız hover'daki indüklenmiş güçte. Rev3.5-3.9 adım değil model değiştirdi: "
        "sponson yakıtı, Prouty Bölüm 4 sürükleme dökümü ve %5 hover download'u her sütunu yeniden kapatıyor.",
    )


def _sweep_row(p: dict[str, Any], note: str) -> list[str]:
    return [
        f"{p['blades']} / {f2(p['radius_m'])} / {f0(p['rpm'])} / {f0(p['twist_deg'])}° / {p['taper']:.2f}",
        f0(p["hover_kw"]),
        f0(p["cruise135_kw"]),
        f2(p["stall145"]),
        f2(p["mach145"]),
        note,
    ]


def f05_sweep(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Main-rotor parameter sweep."""
    pts = d["rev3"]["sweep"]

    def pick(nb: int, r: float, rpm: float, tw: float, tp: float) -> dict[str, Any]:
        return next(
            p
            for p in pts
            if (p["blades"], p["radius_m"], p["rpm"], p["twist_deg"], p["taper"])
            == (nb, r, rpm, tw, tp)
        )

    ok = [p for p in pts if p["stall145"] <= 1.0 and p["mach145"] <= 0.85]
    s = k.slide(
        "DDN 2 · Rotor Sweep Cases",
        "Lower rpm saves 12-28 kW in hover but needs a new drive check, so it stays a Rev4 trade",
        "rotorcraft.core.rotor_sweep · σ_e = 0.114 fixed · MGW, hover SL and 135/145 KTAS at 1,830 m, ISA+15",
    )
    rows = [["N_b / R / rpm / twist / taper", "Hover", "135 kt", "f 145", "M 145", "Reading"]]
    rows.append(_sweep_row(pick(6, 8.2, 248.0, -14.0, 0.82), "Rev2"))
    rows.append(_sweep_row(pick(6, 8.2, 248.0, MR_TWIST_DEG, MR_TAPER_RATIO), "Rev3, adopted"))
    yaw = d["rev3"]["yaw_candidates"]["cases"]
    for rpm in (244.0, 238.0):
        margin = min(yaw[f"Rev3 {rpm:.0f} rpm, Ø3.38"][0]) / 1000.0
        rows.append(
            _sweep_row(pick(6, 8.2, rpm, MR_TWIST_DEG, MR_TAPER_RATIO), f"yaw {margin:+.2f} kN")
        )
    rows.append(_sweep_row(pick(7, 8.2, 238.0, MR_TWIST_DEG, MR_TAPER_RATIO), "7 blades"))
    rows.append(_sweep_row(pick(6, 8.4, 248.0, MR_TWIST_DEG, MR_TAPER_RATIO), "longer boom"))
    k.table(
        s,
        0.83,
        1.95,
        [3.9, 1.2, 1.2, 1.1, 1.1, 2.6],
        rows,
        size=12,
        row_h=0.38,
        tint_rows=(2,),
        bold_rows=(2,),
    )
    k.text(
        s,
        0.83,
        4.85,
        11.1,
        1.9,
        [
            ("Screens and choice", {"size": 12.5, "color": GREY}),
            (
                f"{len(ok)} of {len(pts)} pass f ≤ 1 and M_adv ≤ 0.85 at 145 KTAS. Lower rpm on six blades saves 12-28 kW "
                "in hover and lowers the tip Mach, but raises torque and drive mass; at Rev3.9 masses it passes yaw, so it is a "
                "Rev4 trade. R = 8.4 m needs the tail 0.2 m further aft "
                f"(D = {f2(next(r['d_value_m'] for r in d['trades']['radius'] if r['radius_m'] == 8.4))} m) and a new "
                "CG and boom; kept as a Rev4 option.",
                {"bold": False, "size": 11.5},
            ),
        ],
    )
    k.notes(
        s,
        "EN: We swept blade count, radius, rpm, twist and taper with the same BEMT and blade-element models that close the "
        "design, at constant equivalent solidity. More twist and more taper lower hover power at every blade count. We keep six "
        "blades, 8.2 m and 248 rpm for this review: with the lighter Rev3.9 aircraft the lower-rpm rotors pass the yaw "
        "check and lower the tip Mach, but they need a new drive and torque check, so they are the first Rev4 trade.\n"
        "TR: Pal sayısı, yarıçap, devir, twist ve taper'ı tasarımı kapatan aynı BEMT ve pal elemanı modelleriyle, sabit "
        "eşdeğer solidity'de taradık. Daha fazla twist ve taper her pal sayısında hover gücünü düşürüyor. Altı pal, 8,2 m ve 248 rpm'i "
        "bu inceleme için koruyoruz: hafifleyen Rev3.9 uçağında düşük devirli rotorlar yaw kontrolünü geçiyor ve uç Mach'ını "
        "düşürüyor, ama yeni aktarma ve tork kontrolü istiyor; Rev4'ün ilk ödünleşimi.",
    )


def _figure_row(
    k: DeckKit, s: object, items: list[tuple[Path, str]], y: float, h: float, width: float = 3.75
) -> None:
    """Place book figures in a row with a caption under each."""
    for i, (path, caption) in enumerate(items):
        x = 0.83 + i * (width + 0.22)
        k.picture(s, path, x, y, h=h)
        k.text(s, x, y + h + 0.08, width, 0.7, [caption], size=10.5, bold=False, color=GREY)


def f06_lit_planform(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Book figures behind the twist and taper choice."""
    af = d["rev3"]["airfoil"]
    s = k.slide(
        "Literature · Blade Planform",
        "Books agree: more twist and some taper raise hover FM with almost no cruise penalty",
        "Johnson (2013) Fig. 3.17 · Leishman (2006) Figs. 6.11-6.12 · Prouty (1990) Fig. 1.27 (Bellinger, USAAMRDL TR 72-4)",
    )
    _figure_row(
        k,
        s,
        [
            (
                assets / "lit_johnson_fig3_17_twist_fm.png",
                "Johnson Fig. 3.17: twist raises FM (free wake)",
            ),
            (
                assets / "lit_leishman_fig6_11_twist_fm.png",
                "Leishman Fig. 6.11: practical twist range to about −18°",
            ),
            (
                assets / "lit_prouty_fig1_27_taper.png",
                "Prouty Fig. 1.27: measured gain of a 2:1 taper (ratio 0.50, ours 0.68)",
            ),
        ],
        1.9,
        3.5,
    )
    k.text(
        s,
        0.83,
        6.15,
        11.7,
        0.7,
        [
            "Our model: −18° / 0.68 against Rev2 saves 9 kW in hover, costs about "
            f"{f0(af['Rev3_nominal']['cruise135_kw'] - af['Rev2_nominal']['cruise135_kw'])} kW (0.3 %) at 135 KTAS and cuts the 145 KTAS stall ratio from {f2(af['Rev2_nominal']['stall145'])} to "
            f"{f2(af['Rev3_nominal']['stall145'])}; Leishman Fig. 6.12 warns that very high twist costs power at μ > 0.35."
        ],
        size=12,
        bold=False,
    )
    k.notes(
        s,
        "EN: These are the figures we used from the books. Johnson's free-wake results and Leishman's measured data show "
        "the hover gain from twist; Leishman marks the practical range up to about minus eighteen degrees, where forward "
        "flight is not penalised. Prouty's measured taper data show a gain at high thrust coefficient. Our sweep "
        "reproduces the trend and we stop at minus eighteen degrees.\n"
        "TR: Kitaplardan kullandığımız grafikler. Johnson'ın serbest iz sonuçları ve Leishman'ın ölçümleri twist'in hover "
        "kazancını gösteriyor; Leishman pratik aralığı ileri uçuşu cezalandırmadan yaklaşık eksi on sekiz dereceye kadar "
        "işaretliyor. Prouty'nin ölçülmüş taper verisi yüksek itki katsayısında kazanç gösteriyor. Taramamız eğilimi "
        "tekrarlıyor ve eksi on sekiz derecede duruyoruz.",
    )


def f07_lit_limits(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Book figures behind tip speed, stall and the airfoil limits."""
    af = d["rev3"]["airfoil"]
    s = k.slide(
        "Literature · Tip Speed and Stall",
        f"With a 5 % lower C_l,max the Rev3 blade still clears stall at 145 KTAS (f = {f2(af['Rev3_degraded']['stall145'])})",
        "Leishman (2006) Fig. 6.5 · Bramwell, Done & Balmford (2001) Figs. 6.31-6.32 · Bousman (2003) NASA TP-2003-212265 Fig. 25",
    )
    _figure_row(
        k,
        s,
        [
            (
                assets / "lit_leishman_fig6_5_tip_speed.png",
                "Leishman Fig. 6.5: tip-speed design window",
            ),
            (
                assets / "lit_bramwell_fig6_31_32_stall.png",
                "Bramwell Figs. 6.31-6.32: α-M loop and stall boundary",
            ),
            (
                assets / "lit_bousman_fig25_clmax.png",
                "Bousman Fig. 25: SC1095 / SC1094 R8 C_l,max scatter",
            ),
        ],
        1.9,
        3.4,
    )
    rows = [["145 KTAS stall ratio f", "Nominal polar", "C_l,max −5 %, C_d0 +0.001"]]
    for name in ("Rev2", "Rev3"):
        rows.append(
            [
                f"{name} blade",
                f2(af[f"{name}_nominal"]["stall145"]),
                f2(af[f"{name}_degraded"]["stall145"]),
            ]
        )
    k.table(s, 0.83, 6.0, [3.0, 1.6, 2.6], rows, size=10.5, row_h=0.28)
    k.text(
        s,
        8.3,
        6.0,
        4.2,
        0.9,
        [
            f"The degraded polar costs {f0(af['Rev3_degraded']['cruise135_kw'] - af['Rev3_nominal']['cruise135_kw'])} kW "
            "at 135 KTAS; dynamic stall and section C_m are not modelled."
        ],
        size=11,
        bold=False,
    )
    k.notes(
        s,
        "EN: Leishman's tip-speed window explains why we stay at 248 rpm: lower speed approaches the retreating-blade "
        "stall limit, higher speed the compressibility limit. Bramwell shows how a section moves in angle and Mach "
        "around the disc, and Bousman's wind-tunnel scatter is why we test a five percent lower lift limit; the table shows the "
        "stall ratio of each blade with it.\n"
        "TR: Leishman'ın uç hızı penceresi 248 rpm'de kalma nedenimiz: düşük hız gerileyen pal stall sınırına, yüksek "
        "hız sıkıştırılabilirlik sınırına yaklaşıyor. Bramwell bir kesitin disk etrafında açı ve Mach'ta nasıl dolaştığını, "
        "Bousman'ın rüzgâr tüneli saçılımı yüzde beş düşük lift sınırını neden test ettiğimizi gösteriyor; tablo her palın "
        "bu sınırla stall oranını veriyor.",
    )


def f08_mast(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Mast tilt study."""
    fl = d["flapping"]
    st = {r["mast_tilt_deg"]: r for r in fl["study"]}
    s = k.slide(
        "DDN 2 · Mast Tilt",
        f"{f1(fl['mast_tilt_deg'])}° forward mast tilt holds hover pitch to {fl['hover_pitch_max_deg']:+.1f}° and 135 kt pitch to {fl['cruise135_pitch_deg']:+.1f}° with {f1(fl['aft_deg'])}° flapping",
        "Johnson (2013) §6.21, Fig. 6.28 (force and moment equilibrium) · rotorcraft.core.dynamics.flapping_trim",
    )
    k.picture(s, figs["mast"], 0.83, 1.9, w=6.4)
    rows = [["Mast tilt τ", "Aft flap hover", "Hover pitch max", "135 kt pitch"]]
    for tau in (0.0, 2.0, 4.5, 6.0):
        r = st[tau]
        rows.append(
            [
                f"{f1(tau)}°",
                f"{f1(r['aft_deg'])}°",
                f"{r['hover_pitch_max_deg']:+.1f}°",
                f"{r['cruise135_pitch_deg']:+.1f}°",
            ]
        )
    k.table(s, 7.55, 1.95, [1.2, 1.25, 1.35, 1.2], rows, size=10.5, row_h=0.31, tint_rows=(3,))
    k.picture(s, assets / "lit_johnson_fig6_28_equilibrium.png", 7.55, 3.65, w=5.0)
    k.text(
        s,
        7.55,
        5.55,
        5.0,
        1.3,
        [
            "Each degree of tilt adds about 0.5° aft flapping in hover and lifts the cruise nose by 0.5°. Fuselage and "
            "stabiliser moments are not in this trim, so the cruise attitude is a bound; the static-stability slide has them."
        ],
        size=11.5,
        bold=False,
    )
    k.notes(
        s,
        "EN: The mast angle is a trade between hover and cruise. We solve the moment balance for every tilt from zero "
        f"to six degrees. At {f1(fl['mast_tilt_deg'])} degrees the hover nose-up attitude peaks at "
        f"{fl['hover_pitch_max_deg']:+.1f} degrees and the 135 kt nose-down attitude is {fl['cruise135_pitch_deg']:+.1f}; "
        "equal attitudes would need more tilt and more hover flapping. We keep 4.5 as the compromise that leaves "
        f"{f1(10.0 - fl['aft_deg'])} degrees to the flapping stops.\n"
        "TR: Mast açısı hover ile seyir arasında bir denge. Sıfırdan altı dereceye kadar her açı için moment dengesini "
        f"çözüyoruz. {f1(fl['mast_tilt_deg'])} derecede hover burun yukarı açısı en çok {fl['hover_pitch_max_deg']:+.1f}°, "
        f"135 kt burun aşağı açısı {fl['cruise135_pitch_deg']:+.1f}°; eşit açılar daha çok eğim ve daha çok hover "
        f"flapping'i ister. 4,5'i flapping stop'larına {f1(10.0 - fl['aft_deg'])}° bırakan uzlaşma olarak tutuyoruz. "
        "Notlarda 0, 2 ve 4 derece aday olarak geçiyordu.",
    )


def f09_engines(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the engine screen with RFP and TCDS ratings."""
    eng = d["rev3"]["engines"]
    s = k.slide(
        "DDN 6 · Engine Selection",
        "CT7-8A6 stays the reference; with TCDS ratings no engine covers 12 t at the LDP",
        "EASA TCDS IM.E.010 (CT7), E.009 (RTM322, Aneto), E.006 (Makila 2), IM.E.022 (PT6C) · RFP DDN 6 · k_loss = 0.955 × 0.930",
    )
    k.picture(s, figs["engines"], 0.83, 1.9, w=6.3)
    rows = [["Engine", "kg", "MCP", "30 s", "Hover AEO", "M1 LDP", "1-eng hover t"]]
    for e in eng:
        rows.append(
            [
                e["name"].replace(" (E.009)", ""),
                f1(e["dry_mass_kg"]),
                f0(e["mcp_aeo_kw"] / 2.0),
                f0(e["oei30_rfp_kw"]),
                f"{e['hover_aeo_margin_kw']:+.0f}",
                f"{e['ldp_rfp_margin_kw']:+.0f}",
                "-" if e["hover_oei_mass_kg"] is None else f2(e["hover_oei_mass_kg"] / 1000),
            ]
        )
    k.table(
        s, 7.3, 1.9, [1.6, 0.6, 0.6, 0.6, 0.8, 0.7, 0.75], rows, size=9, row_h=0.275, tint_rows=(1,)
    )
    k.text(
        s,
        7.3,
        5.35,
        5.3,
        1.5,
        [
            "Installed ratings per engine, 30 s = 1.37 MCP (RFP DDN 6). Margins in kW (MGW hover on two engines at "
            "MCP; one engine at the M1 approach mass, 46.65 kt). "
            "The RTM322 stays the alternative; the lighter engines lose up to 4 t of "
            "one-engine hover capability for 20-30 kg."
        ],
        size=11,
        bold=False,
    )
    k.notes(
        s,
        "EN: We screened eleven engines with the RFP rule, 137 % of MCP for thirty seconds, and with the type-certificate "
        "thirty-second rating, both with the same installation loss and lecture hot-day lapse. Under the RFP rule only the CT7-8A6 "
        "keeps a positive margin at 12 t and the decision speed. With certificate ratings none does, so the 12 t point "
        "is a deck-limit case, not a mission case; at our real approach mass every CT7-8 variant and the RTM322 are "
        "positive.\n"
        "TR: On bir motoru RFP kuralı (30 sn için MCP'nin %137'si) ve tip sertifikası 30 sn değeriyle, aynı kurulum kaybı ve "
        "dersin sıcak gün güç düşüşüyle taradık. RFP kuralında 12 t ve karar hızında yalnız CT7-8A6 pozitif. Sertifika "
        "değerleriyle hiçbiri pozitif değil; 12 t bir güverte sınırı durumu, görev durumu değil. Gerçek yaklaşma "
        "kütlemizde tüm CT7-8 türevleri ve RTM322 pozitif.",
    )


def f10_layout(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Cabin cross-section, systems table and ditching."""
    s = k.slide(
        "DDN 4-5 · Layout",
        "Fuel sits in the sponsons beside the cabin and the engines above it, so the CG stays near the mast",
        "Section drawn to scale from rotorcraft.common.constants · RFP §2.4 (OGP kits, ditching) · CS 29.815 · Honeywell "
        "RDR-7000 · Survitec 18R liferaft",
    )
    k.picture(s, figs["cabin_section"], 0.83, 1.85, h=4.55)
    dm = d["dimensions"]
    rows = [
        ["Item", "Concept"],
        [
            "Cabin section",
            f"four {100 * SEAT_WIDTH_M:.0f} cm seats, {100 * dm['aisle_width_m']:.0f} cm aisle "
            f"(CS 29.815: ≥ {100 * MIN_AISLE_WIDTH_M:.0f} cm) = {dm['seat_row_width_m']:.2f} m of "
            f"{dm['cabin_width_m']:.2f} m",
        ],
        ["Baggage bay", "aft of cabin, x = 8.52 m, 1.49 m³ (1.47 m³ needed), 16 × 13.6 kg"],
        [
            "Fuel",
            f"2 × {f0(d['tank_l'] / 2)} L needed, 2 × {f0(d['packaging']['fuel_cell_usable_l'] / 2)} L cell volume in the sponsons, x = {FUEL_X_M:.2f} m; boost pump per cell, crossfeed keeps L-R within {FUEL_IMBALANCE_LIMIT_KG:.0f} kg",
        ],
        ["Crashworthiness", "50-ft drop: breakaway valves, frangible mounts, flexible lines"],
        [
            "OGP kits (385 kg group)",
            "floats, 2 × 18-person rafts (~48 kg each), auto ELT, weather radar, egress lighting, A/C",
        ],
    ]
    k.table(s, 6.3, 1.9, [1.8, 4.4], rows, size=10.5, row_h=0.44)
    k.equations(s, 6.3, 4.75, ["bag", "tank"], size=13)
    k.text(
        s,
        6.3,
        5.85,
        6.2,
        1.0,
        [
            ("Ditching (calm sea)", {"size": 12, "color": GREY}),
            (
                "Four floats, exits and push-out windows on both sides, a raft at each door; sequence and sizing "
                f"on slide {pg(d, 'h02_ditching')}.",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The section at a seat row shows the four-abreast cabin, the aisle, the sponsons "
        "with the two fuel cells and the main wheels on a 3.70 m track and the two engines above the cabin under one cowling. The baggage volume "
        "uses 0.08 m³ per bag plus 15 % packing; the tank volume is the M2 usable fuel over the fuel density.\n"
        "TR: Bir koltuk sırasındaki kesit dörtlü kabin düzenini, koridoru, iki yakıt hücresini ve 3,70 m izli ana "
        "tekerlekleri taşıyan sponsonları ve tek kaporta altında kabinin üstündeki iki motoru gösteriyor. Bagaj hacmi bavul "
        "başına 0,08 m³ artı %15; tank hacmi M2 kullanılabilir yakıtı bölü yakıt yoğunluğu.",
    )


def f11_group_weights(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Group-weight fractions against Mi-8, UH-60A, team budget and AFDD."""
    fr = d["mass"]["fractions"]
    fus = next(g for g in d["mass"]["groups"] if g["name"].startswith("Fuselage"))
    fus_pct, team_pct = 100 * fus["mass_kg"] / d["mgw_kg"], 100 * fus["team_kg"] / d["mgw_kg"]
    s = k.slide(
        "Weight Check · Fleet Fractions",
        f"With AFDD masses our fuselage ({f1(fus_pct)} %) and drive ({f1(fr['ndarc_drive']['pct_mgw'])} %) "
        "sit near real helicopters",
        "Stepniewski & Shinn (1983) NASA CR-3580 Tab. 2.11 (Mi-8, UH-60A) · Johnson, NDARC Theory §19 · "
        "empty/MTOW: Airbus H175, Lockheed Martin S-92",
    )
    k.picture(s, figs["group_weights"], 0.83, 1.9, w=6.3)
    k.text(
        s,
        8.2,
        2.0,
        4.3,
        4.6,
        [
            (f"Fuselage {f1(fus_pct)} % of MGW", {"size": 15}),
            (
                f"Team budget was {f1(team_pct)} %; Mi-8 and UH-60A 13-14 %.",
                {"bold": False, "size": 12},
            ),
            (f"Drive {f1(fr['ndarc_drive']['pct_mgw'])} % of MGW", {"size": 15}),
            (
                f"Team budget was {f1(fr['team_drive']['pct_mgw'])} %; Mi-8 and UH-60A 8-9 %. AFDD carries "
                "the six-blade hub torque and the 10.2 m tail shaft.",
                {"bold": False, "size": 12},
            ),
            ("Reading", {"size": 13, "color": GREY}),
            (
                f"Empty/MGW is {d['empty_kg'] / d['mgw_kg']:.2f} with the OGP kit and allowance inside; H175 "
                "0.60 and S-92A 0.57-0.60. We are heavier than the fleet, not lighter: AFDD uses fleet-average "
                "(metal and early composite) structure, no material credit.",
                {"bold": False, "size": 12},
            ),
        ],
        space_after=6,
    )
    k.notes(
        s,
        "EN: Real group weights exist for the Mi-8 and UH-60A in NASA CR-3580. The chart sets them "
        "against the Rev3 team budget and the adopted AFDD masses. With the AFDD build-up our fuselage share falls into the 13-14 % band of the real aircraft "
        "and our drive share moves from below their 8-9 % to about two points above it, because of the six-blade hub torque and the long tail shaft. Is the empty "
        "mass realistic? H175 oil-and-gas empty mass is 4,701 kg on 7,800 kg MTOW (0.60) and S-92A is 0.57-0.60, so "
        "our ratio is above both. AFDD is a fleet regression with technology factor 1, i.e. today's materials mix with "
        "no composite credit; the lecture asks for proven technology, so we keep it. The only lighter item is the "
        "blade, about 17 % below UH-60A per unit area (96 kg blade, NASA TM-4239).\n"
        "TR: Mi-8 ve UH-60A için gerçek grup ağırlıkları NASA CR-3580'de var. Grafik bunları Rev3 takım bütçesi ve "
        "benimsenen AFDD kütleleriyle karşılaştırıyor. AFDD ile gövde payımız gerçek uçakların %13-14 bandına iniyor, aktarma payı onların %8-9'unun "
        "altından yaklaşık iki puan üstüne çıkıyor; nedeni altı palli göbek torku ve uzun kuyruk şaftı. Boş ağırlık gerçekçi mi? H175 petrol-gaz boş "
        "ağırlığı 7.800 kg MTOW'da 4.701 kg (0,60), S-92A 0,57-0,60; oranımız ikisinden de yüksek. AFDD teknoloji "
        "faktörü 1 olan bir filo regresyonu, yani bugünkü malzeme karışımı, kompozit indirimi yok; ders kanıtlanmış "
        "teknoloji istediği için böyle bırakıyoruz. Tek hafif kalem pal: birim alan başına UH-60A'dan yaklaşık %17 "
        "hafif (96 kg pal, NASA TM-4239).",
    )


def f12_cg_table(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """CG per load case, both missions and the minimum weight."""
    cg, light = d["cg"], d["cg_minimum_weight"]
    lo, hi = d["cg_x_band_m"]
    s = k.slide(
        "Centre of Gravity",
        f"Loaded CG stays {f0(100 * (MR_HUB_STATION_M - hi))}-{f0(100 * (MR_HUB_STATION_M - lo))} cm ahead of the mast; "
        f"the light aircraft comes within {f0(100 * (MR_HUB_STATION_M - light['x_min_m']))} cm of it",
        "rotorcraft.core.mass.cg_envelope · every seating of the M2 passengers · nose datum, x aft, z up",
    )
    rows = [["Load case", "Mass kg", "x CG (m)", "max |y| mm", "z CG (m)"]]
    for name, idx, label in (
        ("m1", 0, "M1 take-off"),
        ("m1", 5, "M1 FPSO contact"),
        ("m2", 0, "M2 take-off"),
        ("m2", 5, "M2 FPSO contact"),
    ):
        p = cg[name][idx]
        xs = (
            f"{p['x_min_m']:.3f}"
            if abs(p["x_max_m"] - p["x_min_m"]) < 5e-4
            else f"{p['x_min_m']:.3f}-{p['x_max_m']:.3f}"
        )
        rows.append([label, f0(p["mass_kg"]), xs, f0(1000 * p["y_max_m"]), f"{p['z_m']:.3f}"])
    rows.append(
        [
            "Minimum weight (crew + reserves)",
            f0(light["mass_kg"]),
            f"{light['x_min_m']:.3f}",
            f0(1000 * light["y_max_m"]),
            f"{light['z_m']:.3f}",
        ]
    )
    k.table(s, 0.83, 1.95, [3.6, 1.3, 1.7, 1.3, 1.2], rows, size=12, row_h=0.42, tint_rows=(5,))
    panel(
        k,
        s,
        10.4,
        1.95,
        2.2,
        ["cg"],
        [],
        "Mast at x = 6.85 m. Passengers sit ahead of the mast, the drive and tail behind it.",
        eq_size=13,
    )
    k.text(
        s,
        0.83,
        4.7,
        9.2,
        1.8,
        [
            "The minimum-weight CG comes closest to the mast, so the flapping check trims that case with its own CG "
            f"(slide {pg(d, 's21_cg_flapping')}). Lateral offsets come from asymmetric seating and baggage; balanced tanks "
            "keep the fuel on the centre line."
        ],
        size=12.5,
        bold=False,
    )
    k.notes(
        s,
        "EN: The table lists the CG for both missions at take-off and on the FPSO deck, over every seating of the "
        "Mission 2 passengers, and the minimum-weight case the RFP asks for in the yaw and cyclic checks.\n"
        "TR: Tablo iki görevde kalkışta ve FPSO güvertesinde, M2 yolcularının tüm oturma düzenleri üzerinden CG'yi ve "
        "RFP'nin yaw ve cyclic kontrollerinde istediği minimum ağırlık durumunu veriyor.",
    )


def f13_gear_systems(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Landing gear and offshore systems."""
    wheel = max(p["main_wheel_max_kn"] for v in d["cg"].values() for p in v)
    gear = next(g["mass_kg"] for g in d["mass"]["groups"] if g["name"].startswith("Wheeled"))
    s = k.slide(
        "Systems · Landing Gear",
        f"Retractable tricycle gear is {f0(gear)} kg; offshore kits are in the "
        f"{f0(next(g['mass_kg'] for g in d['mass']['groups'] if g['name'].startswith('OGP')))} kg group",
        "NASA NDARC Theory §19-5 (AFDD82 parametric gear) · RFP §2.4 OGP kits · team progress deck (26 Nov)",
    )
    rows = [
        ["Landing gear", "Value"],
        ["Wheelbase / track", "6.20 m / 3.70 m"],
        ["Main gear stroke (target)", "0.25 m"],
        ["Peak static reaction per main wheel", f"{f1(wheel)} kN"],
        [
            "Gear, AFDD82 parametric (fraction 0.0325 × 1.08 × 1.14)",
            f"{f1(gear)} kg ({f1(GEAR_MASS_FRACTION * d['mgw_kg'])} kg)",
        ],
    ]
    k.table(s, 0.83, 1.95, [3.9, 1.9], rows, size=12, row_h=0.4)
    sys_rows = [
        ["Installation group", "Scope"],
        ["Flight controls, hydraulics", "collective, cyclic, pedals, servos"],
        ["Electrical, avionics", "dual buses, nav/com, weather radar"],
        ["Fuel, environmental", "twin tanks, crossfeed, A/C"],
        ["Offshore safety (OGP)", "floats, 2 × 18-person rafts, ELT, egress lights"],
    ]
    k.table(s, 7.1, 1.95, [2.4, 3.1], sys_rows, size=11.5, row_h=0.4)
    k.text(
        s,
        0.83,
        4.3,
        11.7,
        2.3,
        [
            ("Open checks", {"size": 13, "color": GREY}),
            (
                f"Drop check: {f2(d['gear_drop']['limit'])} g on the ground at the limit drop, {f2(d['gear_drop']['reserve'])} g at the reserve-energy drop (stroke 0.25 m, strut efficiency 0.80). "
                "Still open: tyre and side loads; tail clearance with the gear compressed; float "
                "and exit clearance; emergency extension. All three legs swing 90° aft: the main wheels stow in the sponsons "
                "behind the float packs, the nose wheel under the cockpit floor.",
                {"bold": False, "size": 13},
            ),
        ],
    )
    k.notes(
        s,
        "EN: Gear geometry and the systems list come from the progress deck; the gear mass and the wheel reaction are "
        "recomputed for the Rev3 MGW and CG envelope.\n"
        "TR: İniş takımı geometrisi ve sistem listesi ilerleme sunumundan; takım kütlesi ve tekerlek reaksiyonu Rev3 MGW "
        "ve CG zarfı için yeniden hesaplandı.",
    )
