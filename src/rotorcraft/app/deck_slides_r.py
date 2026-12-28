"""Round-18 layout pages: fuel location study, packaging (does it fit?), aft-body upsweep.

Numbers come from ``output/review.json`` (``packaging``, ``cg``, ``flapping``) and
``core.packaging``; the comparison aircraft and their sources are listed in ADR 0019.
"""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.app.figures_packaging import cruise_pitch_deg
from rotorcraft.common.constants import (
    BAGGAGE_X_M,
    FUEL_IMBALANCE_LIMIT_KG,
    FUEL_X_M,
    MR_HUB_STATION_M,
    UPSWEEP_ATTACHED_LIMIT_DEG,
)
from rotorcraft.core.packaging import fuel_burn_cg_shift_m

__all__ = ["r01_fuel_location", "r02_fit", "r03_upsweep"]

Data = dict[str, Any]
Figs = dict[str, Path]
_REV34_FUEL_X_M = 6.80  # Rev3.4 under-floor tank centre, shown for comparison only
# (location, comparable aircraft, fuel centroid x, consequence); sources in ADR 0019
_OPTIONS = (
    (
        "Under the cabin floor",
        "H225, Bell 525 (secondary sources); our Rev3.4",
        _REV34_FUEL_X_M,
        "belly takes the first impact; under-floor tanks linked to post-crash fire (DTIC, NTSB S-61N)",
    ),
    (
        "Sponsons beside the cabin",
        "S-92: left and right sponson crash-resistant cells",
        FUEL_X_M,
        "fuel outside the cabin, over the CG; gear and floats share the sponson (chosen)",
    ),
    (
        "Behind the cabin, round the baggage bay",
        "AW139: two main cells wrapped round the baggage bay",
        BAGGAGE_X_M,
        "high and away from the belly, but far aft of the mast",
    ),
)


def r01_fuel_location(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Where comparable offshore helicopters carry their fuel and what each place does to the CG."""
    to = d["cg"]["m1"][0]
    ours = fuel_burn_cg_shift_m(to["mass_kg"], to["x_min_m"], to["fuel_kg"], FUEL_X_M)
    rows = [
        ["Location", "Comparable aircraft", "Fuel x (m)", "CG move, M1 burn (mm)", "Consequence"]
    ]
    for name, example, x_fuel, note in _OPTIONS:
        # the take-off CG moves with the tank as well
        x_cg = to["x_min_m"] + to["fuel_kg"] * (x_fuel - FUEL_X_M) / to["mass_kg"]
        dx = fuel_burn_cg_shift_m(to["mass_kg"], x_cg, to["fuel_kg"], x_fuel)
        rows.append([name, example, f2(x_fuel), f"{1000 * dx:+.0f}", note])
    s = k.slide(
        "Layout · Fuel location",
        "Fuel moves from under the floor into the sponsons, as on the S-92: out of the crash zone, over the CG",
        "Lockheed Martin S-92A+ offshore TI (2023) · AIN, AW139 first-flight report (2007) · H225/Bell 525: "
        "secondary · DTIC AD0818330 fuel-system design study · NTSB A-10-148 (S-61N) · ADR 0019",
    )
    k.table(s, 0.83, 1.95, [2.3, 2.9, 1.0, 1.5, 4.0], rows, size=10.5, row_h=0.55, tint_rows=(2,))
    k.text(
        s,
        0.83,
        4.45,
        11.7,
        2.3,
        [
            ("Why the sponsons", {"size": 12.5, "color": GREY}),
            (
                f"Each cell holds {f0(d['tank_l'] / 2)} L of the sized tank inside a "
                f"{f0(d['packaging']['fuel_cell_usable_l'] / 2)} L usable envelope (90 % of the drawn cell shape: 2 % "
                f"expansion space, bladder and baffles). The centroid x = {f2(FUEL_X_M)} m lies inside "
                f"the CG band, {f2(MR_HUB_STATION_M - FUEL_X_M)} m ahead of the mast, so burning the M1 fuel "
                f"moves the CG by only {f0(1000 * abs(ours))} mm.",
                {"bold": False, "size": 11},
            ),
            (
                f"Boost pump per cell and cross-feed keep the left-right difference within "
                f"{f0(FUEL_IMBALANCE_LIMIT_KG)} kg (team assumption); the main gear retracts aft, away from "
                "the cells, so a gear collapse does not drive the strut into them. Gravity filler on top of "
                "each cell, single-point pressure refuel on the right sponson (design choice, DDN 5).",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The instructor asked us to place the tanks where comparable helicopters carry them. The S-92 carries "
        "its fuel in two crash-resistant cells in the sponsons, the AW139 wraps its two main cells round the "
        "baggage bay behind the cabin, and the H225 and Bell 525 use under-floor cells. A fuel-system design study "
        "for the US Army and the NTSB S-61N case both tie forward under-floor tanks to crash damage and post-crash "
        "fire. The sponsons keep the fuel out of the cabin and over the CG; the aft position would move the CG "
        "by about 0.26 m as the fuel burns, which is more than our whole CG band.\n"
        "TR: Hoca tankları benzer helikopterlerin taşıdığı yere koymamızı istedi. S-92 yakıtını sponsonlardaki iki "
        "çarpmaya dayanıklı hücrede taşıyor, AW139 iki ana hücresini kabinin arkasındaki bagaj bölmesinin etrafına "
        "sarıyor, H225 ve Bell 525 taban altı hücre kullanıyor. ABD Ordusu için yapılan bir yakıt sistemi tasarım "
        "çalışması ve NTSB S-61N olayı, öndeki taban altı tankları çarpma hasarı ve çarpma sonrası yangınla "
        "ilişkilendiriyor. Sponsonlar yakıtı kabinin dışında ve ağırlık merkezinin üstünde tutuyor; arka konum yakıt "
        "yandıkça ağırlık merkezini yaklaşık 0,26 m kaydırırdı, bu bütün CG bandımızdan fazla.",
    )


def r02_fit(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Need against have for every housed item, with the seat-row section."""
    rows = [["Item", "Need", "Have", "Fits"]]
    for r in d["packaging"]["rows"]:
        unit = "" if r["unit"] == "-" else f" {r['unit'].replace('^3', '³')}"
        fmt = f0 if r["unit"] in ("-", "L") else f2
        rows.append(
            [r["item"], fmt(r["need"]) + unit, fmt(r["have"]) + unit, "yes" if r["fits"] else "NO"]
        )
    fits = all(r["fits"] for r in d["packaging"]["rows"])
    s = k.slide(
        "Layout · Does it fit?",
        "Seats, aisle, baggage, fuel, stowed floats and all three gear legs fit the drawn airframe"
        if fits
        else "Packaging check: at least one item does not fit",
        "core/packaging.py and the sponson drawing (mm), from the layout constants · CS 29.815 aisle · baggage 0.08 m³ per bag + 15 % (team) · "
        "ADR 0019",
    )
    k.table(s, 0.83, 1.95, [3.6, 1.3, 1.3, 0.7], rows, size=10, row_h=0.31, right_cols=(1, 2))
    k.picture(s, figs["cabin_section"], 8.0, 1.9, h=4.6)
    k.notes(
        s,
        "EN: Every row compares what an item needs with what the drawn airframe gives it, read from the same "
        "constants as the mass model. The main wheel swings 90 degrees aft about its trunnion and stows between "
        "the fuel cell and the aft end of the sponson; the emergency-extension method is still open, with gravity and the oleo gas spring as the first candidate.\n"
        "TR: Her satır bir öğenin ihtiyacını çizilen gövdenin verdiği yerle karşılaştırıyor; değerler kütle modelinin "
        "kullandığı sabitlerden okunuyor. Ana teker muylusu etrafında 90 derece geriye dönüp yakıt hücresiyle "
        "sponsonun arka ucu arasına yerleşiyor; acil açma yöntemi henüz açık; ilk aday yerçekimi ve amortisör gaz yayı.",
    )


def r03_upsweep(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Aft-body belly slope against the attached-flow limit."""
    phi = d["packaging"]["belly_upsweep_deg"]
    speeds = d["advance_ratio"]
    v_max = speeds["days"]["Cruise 1830 m, ISA+15"]["vmax"]["speed_kt"]
    alpha, fast = cruise_pitch_deg(d, speeds["v_lrc_kt"]), cruise_pitch_deg(d, v_max)
    s = k.slide(
        "Layout · Aft body",
        f"A longer tail-cone fairing cuts the belly upsweep from 45° to {f1(phi)}°, so the flow stays attached at V_LRC",
        "Seddon and Newman (2011), Basic Helicopter Aerodynamics §6.6: attached flow while φ − α < 20° · "
        "α from the trim model (output/review.json) · ADR 0019",
    )
    k.picture(s, figs["upsweep"], 2.45, 1.85, w=11.6, h=4.4)
    k.text(
        s,
        0.83,
        6.35,
        11.6,
        0.6,
        [
            f"φ − α = {f1(phi)}° + {f1(-alpha)}° = {f1(phi - alpha)}° < {f0(UPSWEEP_ATTACHED_LIMIT_DEG)}° at V_LRC; "
            f"at V_max ({f0(v_max)} kt) it is {f1(phi - fast)}°, just above the rule. "
            "The Prouty drag build-up takes no credit for the fairing; its extra skin is in the AFDD body weight."
        ],
        size=12,
        color=GREY,
        bold=False,
    )
    k.notes(
        s,
        "EN: The Rev3.4 aft body rose 1 m over 1 m behind the baggage bay, a 45 degree ramp. Seddon's wind-tunnel "
        "work shows that an upswept rear fuselage flips to a high-drag vortex flow, with a download, once the "
        "surface is inclined more than about 20 degrees to the flight path. At V_LRC the fuselage flies about 7 "
        "degrees nose down, so the belly may rise at most about 13 degrees. The new sections spread the rise over "
        "4 m, keep the baggage bay inside and add about 6 m² of skin, which the AFDD body weight picks up.\n"
        "TR: Rev3.4 arka gövdesi bagaj bölmesinin arkasında 1 m'de 1 m yükseliyordu, 45 derecelik bir rampa. "
        "Seddon'un rüzgâr tüneli çalışması, yüzey uçuş yönüne yaklaşık 20 dereceden fazla eğildiğinde yukarı kalkık "
        "arka gövdenin yüksek dirençli ve aşağı kuvvet üreten girdap akışına geçtiğini gösteriyor. V_LRC'de gövde "
        "yaklaşık 7 derece burun aşağı uçuyor, bu yüzden alt yüzey en fazla yaklaşık 13 derece yükselebilir. Yeni "
        "kesitler yükselmeyi 4 m'ye yayıyor, bagaj bölmesini içeride tutuyor ve yaklaşık 6 m² kaplama ekliyor; AFDD "
        "gövde ağırlığı bunu hesaba katıyor.",
    )
