"""Round 14 slides: Team 3 3D renders, the tail-wheel study and the final design table.

Renders come from ``viz/render/render_blocks.js`` (team3_* jobs) fed by
``app/geometry_export.py``; numbers come from ``output/review.json``.
"""

import math
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, DeckKit
from rotorcraft.common.constants import (
    CABIN_X_M,
    HORIZONTAL_TAIL_AREA_M2,
    MAIN_GEAR_X_M,
    MAX_STATIC_PITCH_DEG,
    MR_BLADES,
    MR_HUB_STATION_M,
    MR_RADIUS_M,
    MR_TAPER_RATIO,
    MR_TIP_ANHEDRAL_DEG,
    MR_TIP_SWEEP_DEG,
    MR_TWIST_DEG,
    SEAT_COLUMN_Y_M,
    SEAT_ROW_X_M,
    SPONSON_BOX_M,
    TAIL_BLADES,
    TAIL_CHORD_M,
    TAIL_LATERAL_OFFSET_M,
    TAIL_RPM,
    TAILDRAGGER_MAIN_ANGLE_DEG,
    VERTICAL_TAIL_AREA_M2,
)

__all__ = ["z01_model", "z02_cutaway", "z03_tail_wheel", "z04_final_table"]

Data = dict[str, Any]
Figs = dict[str, Path]
_TEAM3_NOTE = "Render from the Team 3 constants (three.js, viz/team3); same numbers as the drawings"


def _pct(pair: list[float]) -> str:
    return f"{100 * pair[0]:.0f} / {100 * pair[1]:.0f} %"


def _render(k: DeckKit, s: object, assets: Path, name: str, x: float, y: float, w: float) -> None:
    pic = k.picture(s, assets / "renders" / f"{name}.png", x, y, w=w)
    bottom = (pic.top + pic.height) / 914400  # type: ignore[attr-defined]  # EMU per inch
    k.text(s, x, bottom + 0.03, w, 0.3, [_TEAM3_NOTE], size=11, color=GREY, bold=False)


def z01_model(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Blade render and the tail geometry checks of the 3D model."""
    t = d["tail_geometry"]
    chord, span = t["stabiliser_chord_span_m"]
    s = k.slide(
        "Final Dimensions · 3D model",
        "3D model from the layout constants: swept anhedral tip, tail rotor "
        f"{f2(TAIL_LATERAL_OFFSET_M)} m to port",
        "app/geometry_export.py → viz/team3 · core.layout.tail_rotor_gaps_m, fin_area_m2 · Bousman (2003) Table 3",
    )
    _render(k, s, assets, "team3_blade", 0.83, 1.9, 11.7)
    stats = [
        (
            f"{f2(t['fin_area_m2'])} m²",
            f"fin + ventral fin drawn; weights use {f1(VERTICAL_TAIL_AREA_M2)} m²",
        ),
        (
            f"{f2(chord)} × {f2(span)} m",
            f"stabiliser, AR 4; {f2(t['stabiliser_m'])} m outside the tail disc",
        ),
        (
            f"{f2(t['boom_m'])} m",
            f"tail-rotor plane to the boom side ({f2(TAIL_LATERAL_OFFSET_M)} m offset)",
        ),
    ]
    for i, (value, label) in enumerate(stats):
        k.stat(s, 0.83 + 4.0 * i, 5.0, value, label, color=ORANGE if i == 2 else NAVY)
    k.text(
        s,
        0.83,
        6.15,
        11.7,
        0.6,
        [
            "Building the model found two clashes in the Rev3.4 drawing: the 0.25 m offset put the tail-rotor "
            "plane inside the boom, and the stabiliser crossed the disc. Both fixed; D-value +6 mm."
        ],
        size=13,
        bold=False,
    )
    k.notes(
        s,
        "EN: The renders read one JSON file written from the same constants as the drawings and the weight model, so a "
        "change in the layout moves all three. The blade shows the planform from the rotor sweep: constant chord to "
        f"0.75R, taper {MR_TAPER_RATIO}, {f0(-MR_TWIST_DEG)} degrees of twist and the UH-60A-type tip with "
        f"{f0(MR_TIP_SWEEP_DEG)} degrees of sweep and {f0(MR_TIP_ANHEDRAL_DEG)} degrees of anhedral. The fin and "
        "stabiliser are now drawn from the areas used in the weights. Moving the tail rotor to 0.45 m to port lengthens "
        "the D-value by a few millimetres and changes no mass.\n"
        "TR: Render'lar çizimler ve ağırlık modeliyle aynı sabitlerden yazılan tek bir JSON dosyasını okuyor; yerleşimde "
        "bir değişiklik üçünü birden değiştiriyor. Pala, rotor taramasından gelen planformu gösteriyor: 0,75R'ye kadar "
        "sabit veter, 0,68 taper, -18 derece burulma ve 20 derece ok, 20 derece anhedral uç. Dikey ve yatay kuyruk "
        "artık ağırlıkta kullanılan alanlardan çiziliyor. Kuyruk rotorunun 0,45 m iskeleye alınması D-değerini birkaç "
        "milimetre uzatıyor, kütleyi değiştirmiyor.",
    )


def z02_cutaway(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Labelled cutaway of the systems installation."""
    s = k.slide(
        "Systems · Cutaway",
        "Fuel in the sponsons, engines and gearbox above the cabin: the masses sit close to the mast",
        "Team 3 layout constants (common.constants) · render viz/team3/team3_model.mjs",
    )
    _render(k, s, assets, "team3_cutaway", 0.83, 1.9, 11.7)
    k.notes(
        s,
        "EN: Port skin and main-rotor blades removed. The two sponson fuel cells, the engines on the cabin roof and the "
        f"main gearbox all lie within about one metre of the mast at x = {f2(MR_HUB_STATION_M)} m, which keeps the CG band narrow "
        "from full to empty fuel. The tail drive shaft runs along the top of the boom to the tail gearbox on the fin; "
        "the main wheels retract aft into the sponsons behind the fuel cells; the sponsons also carry the emergency floats.\n"
        "TR: İskele kaplaması ve ana rotor palaları kaldırıldı. Sponsonlardaki iki yakıt hücresi, kabin tavanındaki motorlar ve "
        "ana dişli kutusu mile yaklaşık bir metre içinde; bu, dolu ve boş yakıt arasında ağırlık merkezi bandını dar "
        "tutuyor. Kuyruk tahrik mili kuyruk konisinin üstünden dikey kuyruktaki dişli kutusuna gidiyor; ana tekerler "
        "yakıt hücrelerinin arkasından, acil durum yüzdürücülerini de taşıyan sponsonlara geriye doğru katlanıyor.",
    )


def z03_tail_wheel(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Tail bumper, protective tail wheel and a taildragger compared (ADR 0017)."""
    tri, tail = d["gear_options"]["tricycle"], d["gear_options"]["taildragger"]
    c = d["clearance"]
    load_up = tail["front_share"][0] / (1.0 - tri["front_share"][1]) - 1.0
    shift = MAIN_GEAR_X_M - tail["x_front_m"]
    sponson = (SPONSON_BOX_M[0] - shift, SPONSON_BOX_M[1] - shift)
    xm, xt = tail["x_front_m"], tail["x_rear_m"]
    cg_fwd, cg_aft = (xt - k * (xt - xm) for k in tail["front_share"])
    z_cg = (cg_fwd - xm) / math.tan(math.radians(TAILDRAGGER_MAIN_ANGLE_DEG))
    aft_deg = math.degrees(math.atan((cg_aft - xm) / z_cg))  # aft-CG angle, level attitude
    s = k.slide(
        "Landing Gear · Tail wheel",
        "A wheel in place of the bumper changes little; a tail-wheel layout tilts the cabin "
        f"{f1(tail['pitch_deg'])}° nose-up",
        f"Statics (lever rule) · Raymer (2018) Ch. 11, {f0(TAILDRAGGER_MAIN_ANGLE_DEG)}-25° main-gear angle "
        "(fixed-wing rule) · ADR 0017",
    )
    rows = [
        ["", "Tricycle + bumper (adopted)", "(a) Tail wheel at the bumper", "(b) Taildragger"],
        [
            "Front gear",
            f"nose at {f2(tri['x_front_m'])} m",
            "same",
            f"mains at {f2(tail['x_front_m'])} m",
        ],
        [
            "Rear gear",
            f"mains at {f2(tri['x_rear_m'])} m",
            "same + tail wheel",
            f"tail wheel at {f2(tail['x_rear_m'])} m",
        ],
        ["Front share, fwd / aft CG", _pct(tri["front_share"]), "same", _pct(tail["front_share"])],
        ["Static attitude", "level floor", "level floor", f"{f1(tail['pitch_deg'])}° nose-up"],
        [
            "Tail-down / TR strike",
            f"{f1(c['tail_down_deg'])}° / {f1(c['tail_rotor_strike_deg'])}°",
            "same contact point",
            "tail wheel always down",
        ],
        ["Main-gear load", "baseline", "same", f"+{100 * load_up:.0f} % per strut"],
        [
            "Sponsons, floats",
            f"{f2(SPONSON_BOX_M[0])}-{f2(SPONSON_BOX_M[1])} m",
            "same",
            f"{f2(sponson[0])}-{f2(sponson[1])} m: under the doors",
        ],
    ]
    k.table(
        s,
        0.83,
        1.95,
        [2.6, 2.9, 2.75, 3.45],
        rows,
        size=12,
        row_h=0.4,
        tint_rows=(1, 2, 3, 4, 5, 6, 7),
    )
    k.bullets(
        s,
        0.83,
        5.3,
        11.7,
        1.55,
        [
            "(a) only changes the contact: it rolls instead of scraping on a moving deck; mass and drag small, not sized.",
            f"(b) needs a {f2(tail['extension_m'])} m longer tail strut for ≤ {f0(MAX_STATIC_PITCH_DEG)}° nose-up, "
            f"moves the sponsons into the door zone ({f2(CABIN_X_M[0])} m on) and loses nose-wheel towing on deck.",
            "Keep the tricycle and the bumper: the offshore types (S-92, AW189, H175) are tricycles.",
        ],
        size=13,
    )
    k.notes(
        s,
        "EN: Option a keeps the geometry: a small castoring wheel replaces the skid shoe at the ventral-fin heel, so the "
        "tail-down and strike angles do not change. It helps only if the tail touches while the aircraft moves. Option b "
        f"is the S-61N and UH-60 layout. The mains must sit {f0(TAILDRAGGER_MAIN_ANGLE_DEG)} degrees ahead of the "
        f"forward CG, so they move {f1(shift)} m forward, out of the sponsons, and carry almost all the weight. With "
        f"the high tail boom the aircraft would sit {f1(tail['pitch_deg'])} degrees nose-up unless the tail strut grows "
        f"by {f2(tail['extension_m'])} m. Raymer asks for 16 to 25 degrees at both CG limits: the aft CG sits at "
        f"{f1(aft_deg)} degrees level but {f1(aft_deg + tail['pitch_deg'])} degrees in the three-point attitude. The weight "
        "model cannot separate the options: the AFDD gear mass scales with MGW and the gear count is three in all "
        "cases.\n"
        "TR: a seçeneği geometriyi korur: ventral kuyruk topuğundaki takoz pabucunun yerine küçük, serbest dönen bir "
        "teker gelir; kuyruk-aşağı ve çarpma açıları değişmez. Yalnızca kuyruk hareket halindeyken yere değerse fayda "
        f"sağlar. b seçeneği S-61N ve UH-60 düzenidir. Ana tekerler ön ağırlık merkezinin {f0(TAILDRAGGER_MAIN_ANGLE_DEG)} "
        f"derece önünde olmalı; {f1(shift).replace('.', ',')} m öne, sponsonların dışına çıkar ve neredeyse tüm "
        f"ağırlığı taşır. Yüksek kuyruk konisi yüzünden kuyruk dikmesi {f2(tail['extension_m']).replace('.', ',')} m "
        f"uzamazsa helikopter {f1(tail['pitch_deg']).replace('.', ',')} derece burun yukarı oturur. Raymer her iki ağırlık "
        f"merkezi sınırı için 16-25 derece ister: arka ağırlık merkezi düz duruşta {f1(aft_deg).replace('.', ',')} "
        f"derece, üç nokta duruşunda {f1(aft_deg + tail['pitch_deg']).replace('.', ',')} derecedir. Ağırlık modeli iki seçeneği "
        "ayıramaz: AFDD iniş takımı kütlesi MGW ile ölçeklenir ve her durumda üç takım vardır.",
    )


def _geometry_rows(d: Data) -> list[list[str]]:
    m, t = d["dimensions"], d["tail_geometry"]
    return [
        ["Geometry", "Value"],
        ["D-value (rotors turning)", f"{f2(d['turning_d_value_m'])} m (≤ 20.88)"],
        [
            "Fuselage length × width",
            f"{f2(m['fuselage_length_m'])} × {f2(m['fuselage_width_m'])} m",
        ],
        ["Span over sponsons", f"{f2(m['sponson_span_m'])} m"],
        ["Hub height / TR tip height", f"{f2(m['hub_height_m'])} / {f2(m['tail_rotor_top_m'])} m"],
        ["Tail arm / TR offset", f"{f2(m['tail_arm_m'])} / {f2(TAIL_LATERAL_OFFSET_M)} m"],
        ["Wheelbase / track", f"{f2(m['wheelbase_m'])} / {f2(m['track_m'])} m"],
        [
            "Cabin L × W × H",
            f"{f2(m['cabin_length_m'])} × {f2(m['cabin_width_m'])} × {f2(m['cabin_height_m'])} m",
        ],
        [
            "Seats / aisle",
            f"{len(SEAT_ROW_X_M) * len(SEAT_COLUMN_Y_M)} + 2 crew / {f2(m['aisle_width_m'])} m",
        ],
        ["Fin / stabiliser area", f"{f2(t['fin_area_m2'])} / {f2(HORIZONTAL_TAIL_AREA_M2)} m²"],
        ["Gear", "retractable tricycle, tail bumper"],
    ]


def _system_rows(d: Data) -> list[list[str]]:
    h, r = d["hover"], d["ratings"]
    return [
        ["Rotors, engines, mass", "Value"],
        [
            "Main rotor",
            f"{MR_BLADES} blades, Ø{f2(2 * MR_RADIUS_M)} m, {f0(d['drivetrain']['rotor_rpm'])} rpm",
        ],
        [
            "Chord root / tip, σ",
            f"{f2(h['root_chord_m'])} / {f2(h['tip_chord_m'])} m, {h['sigma_geo']:.3f}",
        ],
        [
            "Twist, taper, tip",
            f"{f0(MR_TWIST_DEG)}°, {MR_TAPER_RATIO}, {f0(MR_TIP_SWEEP_DEG)}° / {f0(MR_TIP_ANHEDRAL_DEG)}°",
        ],
        [
            "Tip speed, DL, FM",
            f"{f0(h['tip_speed_m_s'])} m/s, {f1(h['disk_loading_kg_m2'])} kg/m², {h['fm']:.2f}",
        ],
        [
            "Tail rotor",
            f"{TAIL_BLADES} blades, Ø{f2(d['dimensions']['tail_rotor_diameter_m'])} m, {f0(TAIL_RPM)} rpm, c {f2(TAIL_CHORD_M)} m",
        ],
        ["Engines", "2 × CT7-8A6 turboshaft"],
        [
            "MCP / TOP (AEO), OEI 30 s",
            f"{f0(r['mcp_aeo_kw'])} / {f0(r['top_aeo_kw'])} kW, {f0(r['oei30_kw'])} kW",
        ],
        ["MGW / empty", f"{f0(d['mgw_kg'])} / {f0(d['empty_kg'])} kg"],
        [
            "Fuel needed / cells hold",
            f"2 × {f0(d['tank_l'] / 2)} / 2 × {f0(d['packaging']['fuel_cell_usable_l'] / 2)} L",
        ],
    ]


def z04_final_table(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """One-page design summary table (geometry, rotors, engines, mass)."""
    s = k.slide(
        "Summary · Final design",
        f"Final design: {f0(d['mgw_kg'])} kg, six-blade Ø{f2(2 * MR_RADIUS_M)} m rotor, "
        f"two CT7-8A6, {f2(d['turning_d_value_m'])} m D-value",
        "output/review.json (core.layout.principal_dimensions, rotor, powerplant ratings at SL ISA+15) · RFP §2.2",
    )
    k.table(
        s,
        0.83,
        1.95,
        [2.85, 2.95],
        _geometry_rows(d),
        size=12,
        row_h=0.4,
        tint_rows=(1,),
        right_cols=(),
    )
    k.table(
        s,
        6.85,
        1.95,
        [2.35, 3.5],
        _system_rows(d),
        size=12,
        row_h=0.44,
        tint_rows=(8,),
        right_cols=(),
    )
    k.notes(
        s,
        "EN: One table for the team: every value is read from the review results or the layout constants, so it "
        "changes with the design. Ratings are both engines at sea level, ISA+15; the OEI 30-second rating is one engine. "
        f"The missions need {f0(d['tank_l'])} L ({f0(d['tank_kg'])} kg); the two sponson cells hold "
        f"{f0(d['packaging']['fuel_cell_usable_l'])} L usable.\n"
        "TR: Ekip için tek tablo: her değer review sonuçlarından ya da yerleşim sabitlerinden okunuyor, tasarımla "
        "birlikte değişiyor. Güçler deniz seviyesi ISA+15'te iki motor içindir; OEI 30 saniye değeri tek motordur. "
        "Görevler 2.359 L (1.922 kg) istiyor; iki sponson hücresi 2.504 L kullanılabilir yakıt alıyor.",
    )
