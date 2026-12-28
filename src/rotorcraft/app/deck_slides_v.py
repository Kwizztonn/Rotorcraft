"""Static stability, the study of a larger stabiliser and the extra dollar estimate."""

from pathlib import Path
from typing import Any

from rotorcraft.app.charts_stability import LARGER_M2, stabiliser_case
from rotorcraft.app.deck_content import f0, f1
from rotorcraft.app.deck_kit import DeckKit

__all__ = ["v01_stability", "v02_stabiliser_size", "v03_dollars"]

Data = dict[str, Any]
Figs = dict[str, Path]


def _knm(value_nm: float) -> str:
    return f"{value_nm / 1000.0:+.0f}".replace("-", "−")


def _worst(case: Data) -> float:
    return max(p[3] for p in case["pitch"])


def v01_stability(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show pitch and yaw stability with fixed controls."""
    rows = d["static_stability"]
    mid = next(r for r in rows if r["speed_kt"] == 135.0 and r["x_cg_m"] == max(d["cg_x_band_m"]))
    p, y = mid["pitch_nm_rad"], mid["yaw_nm_rad"]
    yaw = [r["yaw_nm_rad"]["total"] for r in rows]
    s = k.slide(
        "Configuration · Static Stability",
        "The aircraft is stable in yaw; in pitch it needs the automatic flight control system",
        "rotorcraft.core.static_stability · Bramwell (2001) ch. 5 · Prouty (1990) ch. 8 · 1,830 m, ISA+15, fixed controls, constant speed",
    )
    k.picture(s, figs["pitch_stability"], 0.83, 1.9, w=6.9, h=4.95)
    table = [
        ["At 135 kt, MGW, rear CG", "kN m/rad"],
        ["Pitch: rotor thrust behind the CG", _knm(p["thrust_offset"])],
        ["Pitch: thrust tilt, blade drag, hub", _knm(p["thrust_tilt"] + p["h_force"] + p["hub"])],
        ["Pitch: fuselage", _knm(p["fuselage"])],
        ["Pitch: stabiliser, 3.0 m²", _knm(p["stabiliser"])],
        ["Pitch, total (negative is stable)", _knm(p["total"])],
        [
            "Yaw: tail rotor, fin, fuselage",
            " ".join(_knm(y[n]) for n in ("tail_rotor", "fin", "fuselage")),
        ],
        ["Yaw, total (positive is stable)", _knm(y["total"])],
    ]
    k.table(
        s, 7.95, 1.95, [3.05, 1.6], table, size=12, row_h=0.36, tint_rows=(5, 7), right_cols=(1,)
    )
    k.bullets(
        s,
        7.95,
        5.05,
        4.65,
        1.8,
        [
            "With 3.0 m² the pitch is stable only at the front CG and below about 90 kt.",
            f"Yaw is stable in every case: {_knm(min(yaw))} to {_knm(max(yaw))} kN m/rad.",
            "Damping and the motion with time are not calculated yet.",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: Static stability asks what happens right after a small disturbance with fixed controls. In yaw the tail rotor "
        "and the fin turn the nose back into the wind. In pitch the rotor and the fuselage push the nose further up, and "
        "the 3.0 square metre stabiliser does not fully balance them, so the flight control system must hold the pitch. "
        "Prouty's example helicopter behaves in the same way.\n"
        "TR: Statik kararlılık, kumandalar sabitken küçük bir bozucudan hemen sonra ne olduğunu sorar. Sapmada kuyruk rotoru "
        "ve dikey kuyruk burnu rüzgâra geri döndürüyor. Yunuslamada rotor ve gövde burnu daha da yukarı itiyor; 3,0 m²'lik "
        "yatay kuyruk bunu tam dengelemiyor. Bu yüzden yunuslamayı otomatik uçuş kontrol sistemi tutmalı. Prouty'nin örnek "
        "helikopteri de aynı davranıyor.",
    )


def v02_stabiliser_size(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Show the cost and the effect of a larger stabiliser."""
    base, larger = stabiliser_case(d, 3.0), stabiliser_case(d, LARGER_M2)
    added = larger["mgw_kg"] - base["mgw_kg"]
    s = k.slide(
        "Configuration · Stabiliser Size",
        f"A {f1(LARGER_M2)} m² stabiliser would remove most of the pitch instability for {f0(added)} kg of take-off mass",
        "scripts/stabiliser_study.py (full re-sizing, same gap to the tail rotor) · UH-60A: Hilbert (1984) NASA TM-85890, Table 1",
    )
    table = [
        [
            "Area",
            "Span",
            "Tail mass",
            "MGW",
            "M1 trip fuel",
            "M2 margin",
            "OEI hover margin",
            "Highest dM/dα",
        ],
        ["m²", "m", "kg", "kg", "kg", "kg", "kW", "kN m/rad"],
    ]
    for area in (3.0, 4.0, 5.0, 6.0, 8.0):
        r = stabiliser_case(d, area)
        table.append(
            [
                f1(area) + (" (design)" if area == base["area_m2"] else ""),
                f"{r['span_m']:.2f}",
                f0(r["tail_kg"]),
                f0(r["mgw_kg"]),
                f0(r["trip_fuel_kg"][0]),
                f"+{r['m2_margin_kg']:.0f}",
                f"+{r['oei_hover_margin_kw']:.0f}",
                _knm(_worst(r)),
            ]
        )
    widths = [1.5, 1.0, 1.25, 1.2, 1.5, 1.4, 1.95, 1.9]
    k.table(
        s,
        0.83,
        1.95,
        widths,
        table,
        size=14,
        row_h=0.4,
        bold_rows=(4,),
        tint_rows=(4,),
        right_cols=range(1, 8),
    )
    k.bullets(
        s,
        0.83,
        4.95,
        11.7,
        1.9,
        [
            "The design stays frozen at 3.0 m². We recommend 5.0 m² for the next revision: tail volume 0.022, the same as the UH-60A (3.0 m²: 0.013).",
            "Mission 2 keeps 10 passengers and the D-value does not change. The heavier tail moves the CG up to 21 mm aft at MGW, "
            "so more area alone does not make the light aircraft fully stable.",
            "The flight control system is still needed. A larger fixed surface also gives a larger trim change when the rotor wake reaches it.",
        ],
        size=14,
    )
    k.notes(
        s,
        f"EN: We sized the whole aircraft again for each area. Five square metres cost {f0(larger['tail_kg'] - base['tail_kg'])} "
        f"kilograms of tail and {f0(added)} kilograms of take-off mass. The highest instability falls from "
        f"{_knm(_worst(base))} to {_knm(_worst(larger))} kilonewton metres per radian. Above six square metres the gain is small, "
        "because the heavy tail pulls the centre of gravity aft. This is a recommendation; the numbers of this deck use 3.0.\n"
        f"TR: Her alan için uçağı baştan boyutlandırdık. 5 m², kuyrukta {f0(larger['tail_kg'] - base['tail_kg'])} kg, kalkış "
        f"kütlesinde {f0(added)} kg ekliyor. En yüksek kararsızlık {_knm(_worst(base))}'den {_knm(_worst(larger))} kN m/rad'a "
        "iniyor. 6 m²'nin üstünde kazanç az, çünkü ağır kuyruk ağırlık merkezini arkaya çekiyor. Bu bir öneri; sunumdaki "
        "bütün sayılar 3,0 m² ile.",
    )


def v03_dollars(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Extra cost estimate in dollars; the mission cost factors stay the answer to the RFP."""
    c, fleet = d["cost"], d["fleet"]["calm"]["aircraft"]
    low, high = (v / 1e6 for v in c["price_2025_range"])
    hourly = c["maintenance_2025_per_fh"] + c["fuel_2025_per_fh"]
    share = c["maintenance_2025_per_fh"] / hourly
    s = k.slide(
        "Backup · Dollar Estimate",
        f"Extra estimate: one aircraft costs about {f0(c['price_2025'] / 1e6)} million US$ of 2025",
        "Harris & Scully (1998) Eqs. (7)-(8) · Johnson (2012) NDARC cost model · U.S. BLS CPI-U · U.S. EIA jet fuel, 2025 average",
    )
    table = [
        ["Item, 2025 US$", "Value", "Remark"],
        [
            "Price of one aircraft",
            f"{f0(c['price_2025'] / 1e6)} million",
            f"range {f0(low)} to {f0(high)} million",
        ],
        [
            f"Price of {fleet} aircraft",
            f"{f0(c['fleet_price_2025'] / 1e6)} million",
            "without spare aircraft",
        ],
        ["Maintenance per flight hour", f0(c["maintenance_2025_per_fh"]), "parts and labour"],
        ["Fuel per flight hour", f0(c["fuel_2025_per_fh"]), "average of the operating day"],
        [
            "Maintenance and fuel per passenger",
            f0(c["fuel_and_maintenance_2025_per_passenger"]),
            "400 passengers per day",
        ],
    ]
    k.table(s, 0.83, 1.95, [4.6, 2.6, 4.5], table, size=15, row_h=0.46, right_cols=(1,))
    k.bullets(
        s,
        0.83,
        5.0,
        11.7,
        1.8,
        [
            "The RFP asks for mission cost factors and not for dollars, so the cost-factor slide stays our cost result.",
            f"Maintenance is {100 * share:.0f} % of the hourly sum: a reliable aircraft saves more money than a small cut in fuel.",
            "Crew, insurance, finance and loss of value are not included. General inflation is a weak guide for helicopter prices.",
        ],
        size=14,
    )
    k.notes(
        s,
        "EN: This is an extra, not the answer to the brief. The price equation comes from 1994 prices and is brought to 2025 "
        "with consumer inflation, so only the order of magnitude is reliable.\n"
        "TR: Bu ek bir tahmin, brief'in istediği sonuç değil. Fiyat denklemi 1994 fiyatlarından geliyor ve tüketici "
        "enflasyonuyla 2025'e taşındı; yalnız büyüklük mertebesi güvenilir.",
    )
