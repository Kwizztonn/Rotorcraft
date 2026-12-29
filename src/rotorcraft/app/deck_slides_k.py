"""Freeze record (ADR 0021): textbook check by chapter and the book operating limits."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2, pg
from rotorcraft.app.deck_kit import DeckKit
from rotorcraft.common.constants import G_M_S2, MR_RADIUS_M, TAIL_DIAMETER_M
from rotorcraft.common.units import m_s_to_kt, m_to_ft
from rotorcraft.core.closed_form import PROFILE_K_NOTES
from rotorcraft.core.ops_limits import seddon_vmax_m_s

__all__ = ["k01_book_check", "k02_ops_limits"]

Data = dict[str, Any]
Figs = dict[str, Path]


def _book_rows(d: Data) -> list[list[str]]:
    h, fl, sl = d["hover"], d["flapping"], d["point"]["sea_level"]
    drag = d["drag"]
    vmax_seddon = m_s_to_kt(seddon_vmax_m_s(sl["mcp_kw"], h["density"], drag["total_m2"]))
    roll = max(abs(fl["hover_roll_min_deg"]), abs(fl["hover_roll_max_deg"]))
    return [
        ["Check (chapter)", "Book value", "Team 3 Rev3.9", "Verdict"],
        ["Hover FM (Leishman Ch. 2-3)", "0.70-0.80 good rotors", f2(h["fm"]), "inside"],
        [
            "Mean C_L = 6 C_T/σ (Seddon Ch. 3)",
            "0.3-0.6 (Leishman 0.4-0.7)",
            f2(6 * h["ct_sigma"]),
            "inside",
        ],
        [
            "Tip speed (Leishman Ch. 6)",
            "≥ 207 m/s, 200-230 typical",
            f"{f0(h['tip_speed_m_s'])} m/s",
            "inside",
        ],
        [
            "Disk loading (Leishman App.)",
            "Puma 443, UH-60 447 N/m²",
            f"{f0(h['disk_loading_kg_m2'] * G_M_S2)} N/m²",
            "on the class",
        ],
        [
            "MR / TR diameter (Leishman App.)",
            "4.88 (UH-60) to 7.19",
            f2(2 * MR_RADIUS_M / TAIL_DIAMETER_M),
            "slightly below",
        ],
        [
            "TR power / MR hover (Seddon Ch. 7)",
            "10-15 %",
            f"{100 * h['tail_kw'] / h['shaft_kw']:.1f} %",
            "inside",
        ],
        [
            "Hub share of f (Johnson §8.6)",
            "25-50 %",
            f"{100 * drag['components_m2']['main_hub'] / drag['subtotal_m2']:.0f} %",
            "inside",
        ],
        [
            "V_max ≈ (P/ρf)^⅓ (Seddon Ch. 7)",
            f"{f0(vmax_seddon)} kt",
            f"{f0(sl['vmax_kt'])} kt trimmed",
            f"{100 * (sl['vmax_kt'] / vmax_seddon - 1):+.0f} %",
        ],
        ["Profile factor k (Seddon Ch. 5)", "4.5-4.7", f2(PROFILE_K_NOTES), "inside"],
        [
            "Hover roll (Seddon Ch. 8, Bramwell eq. 4.17)",
            "2-3° typical",
            f"{f1(roll)}° (force only {f1(abs(h['roll_deg']))}°)",
            "slightly above",
        ],
        [
            "Hinge offset (Seddon Ch. 8)",
            "3-4 % articulated",
            f"{100 * d['dynamics']['hinge_offset']:.1f} %",
            "slightly above",
        ],
    ]


def k01_book_check(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Textbook ranges against the frozen Rev3.9 numbers, one row per chapter check."""
    s = k.slide(
        "Book Check by Chapter",
        "Rev3.9 numbers sit in the textbook ranges: two slightly above, one slightly below",
        "Leishman (2006) Ch. 2-3, 6, App. · Seddon & Newman (2011) Ch. 3, 5, 7, 8 · Johnson (2013) §8.6 · "
        "Bramwell (2001) eqs. 4.16-4.17 · ADR 0021, docs/chapter_audit.md",
    )
    rows = _book_rows(d)
    k.table(s, 0.83, 1.9, [4.3, 3.0, 2.8, 1.6], rows, size=11.5, row_h=0.37, right_cols=())
    k.notes(
        s,
        "EN: One row per textbook check. The two rows above the book band are the hover roll and the hinge "
        "offset; the main-to-tail rotor diameter ratio of 4.85 sits just under the 4.88 of the UH-60. With the hub moment and the tail rotor 3.10 m above the ground the hover roll drops from about "
        f"4 to about {f1(abs(d['flapping']['hover_roll_min_deg']))} degrees; the 4.7 % offset gives that hub moment and the flapping stays inside the stops. "
        "Neither changes the sizing. Prouty Ch. 1 is a scanned PDF without a text layer and was not read.\n"
        "TR: Her satır bir kitap kontrolü. Bandın biraz üstündeki iki satır hover yatışı ve menteşe kaçıklığı; 4,85'lik ana/kuyruk rotoru çap oranı da UH-60'ın 4,88'inin hemen altında. "
        "Göbek momenti ve yerden 3,10 m yüksekteki kuyruk rotoruyla hover yatışı yaklaşık 4 dereceden 3,4 "
        "dereceye iniyor; %4,7 kaçıklık bu göbek momentini veriyor ve çırpma durdurucuların içinde kalıyor. "
        "İkisi de boyutlandırmayı değiştirmiyor. Prouty Bölüm 1 metin katmanı olmayan taranmış PDF, okunmadı.",
    )


def k02_ops_limits(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Operating limits from Prouty Ch. 2 and the RFP, for the flight manual draft."""
    o, sl = d["hover"]["ops"], d["point"]["sea_level"]
    nr = 100 * d["oei"]["landing"]["m1"]["nr_min"]
    s = k.slide(
        "Operating Limits",
        f"Avoid {f1(o['vrs_low_m_s'])}-{f1(o['vrs_high_m_s'])} m/s vertical descent below 25 kt; "
        f"autorotate at {f0(sl['min_descent_kt'])} kt, not vertically",
        "Prouty (1990) Ch. 2 (vortex ring, autorotation, rotor-speed limits), p. 116 (tail drive) · "
        "RFP §2.4 · rotorcraft.core.ops_limits",
    )
    rows = [
        ["Limit", "Book rule", "Team 3 value"],
        ["Hover induced velocity v_h", "√(T/2ρA), MGW, SL ISA+15", f"{f1(o['v_h_m_s'])} m/s"],
        [
            "Vortex-ring band (vertical descent)",
            "0.23-1.25 v_h; leave with 10-25 kt",
            f"{f1(o['vrs_low_m_s'])}-{f1(o['vrs_high_m_s'])} m/s "
            f"({f0(m_to_ft(60 * o['vrs_low_m_s']))}-{f0(m_to_ft(60 * o['vrs_high_m_s']))} ft/min)",
        ],
        [
            "Vertical autorotation descent",
            "≈ 2 v_h (Castles & Gray)",
            f"{f1(o['autorotation_vertical_m_s'])} m/s",
        ],
        [
            "Minimum-descent autorotation",
            "forward flight, power-curve bucket",
            f"{f1(sl['min_descent_m_s'])} m/s at {f0(sl['min_descent_kt'])} kt",
        ],
        [
            "Rotor speed in autorotation",
            "+10-20 % / -20-30 % of 100 %",
            "stops set in detail design",
        ],
        [
            "Rotor speed after OEI at the LDP",
            "RFP §2.5: no lower than 90 %",
            f"{f1(nr)} % (landing, Brief rating)",
        ],
        [
            "Tail-rotor drive design torque",
            "2 × largest hover TR torque",
            f"{f0(o['tail_drive_design_torque_nm'])} N·m (hover {f0(o['tail_hover_torque_nm'])} N·m)",
        ],
        [
            "RFP descent: 120 KTAS, 500 ft/min",
            "forward speed > 25 kt",
            "outside the vortex-ring band",
        ],
    ]
    k.table(s, 0.83, 1.9, [4.2, 3.9, 3.6], rows, size=12, row_h=0.45)
    k.notes(
        s,
        "EN: These are the operating limits the books give for this rotor. The vortex-ring band is the vertical "
        "descent rate between 0.23 and 1.25 times the hover induced velocity; any forward speed above about 25 kt "
        "leaves it, so the RFP descent at 120 KTAS is far away. A vertical autorotation would come down at about "
        f"twice v_h; the forward autorotation at the power-curve bucket is less than half of that. The tail drive is "
        f"sized for twice the hover torque. The OEI landing keeps NR at {f1(nr)} %, page {pg(d, 's23_oei')}.\n"
        "TR: Bunlar kitapların bu rotor için verdiği işletme sınırları. Vorteks halka bandı, askı indüklenmiş "
        "hızının 0,23 ile 1,25 katı arasındaki dikey alçalma hızı; yaklaşık 25 kt üstündeki her ileri hız bandın "
        "dışına çıkarıyor, RFP'nin 120 KTAS alçalması çok uzakta. Dikey otorotasyon yaklaşık 2 v_h ile iner; güç "
        "eğrisi çukurundaki ileri otorotasyon bunun yarısından az. Kuyruk aktarması askı torkunun iki katına göre "
        "boyutlanıyor.",
    )
