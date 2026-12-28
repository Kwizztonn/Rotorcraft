"""Systems slides: hydraulic block schematic and the ditching scenario (RFP §2.4)."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2, pg
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.common.constants import ANTI_INVERSION_FLOAT_KG, LIFE_RAFT_PACKED_KG

__all__ = ["h01_hydraulics", "h02_ditching"]

Data = dict[str, Any]
Figs = dict[str, Path]

_HYD_ITEMS = (
    ("controls_boost", "Boost mechanisms (servos)"),
    ("controls_boosted", "Boosted controls"),
    ("controls_hydraulics", "Flight-control hydraulics"),
    ("hydraulic_equipment", "Hydraulic equipment (pumps, lines)"),
    ("afcs", "AFCS"),
    ("cockpit_controls", "Cockpit controls"),
    ("controls_nonboosted", "Non-boosted controls"),
    ("gear_retraction", "Gear retraction (utility)"),
)


def h01_hydraulics(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Two independent MGB-driven hydraulic systems and their AFDD masses."""
    items = d["mass"]["items"]
    hyd = sum(
        items[key] for key in ("controls_boost", "controls_hydraulics", "hydraulic_equipment")
    )
    s = k.slide(
        "Systems · Hydraulic Masses",
        f"The AFDD control and hydraulic items: hydraulics weigh {f0(hyd)} kg of the group",
        "NASA NDARC Theory §19-7 (AFDD flight-control and hydraulic weights) · UUM 527E Systems lecture · "
        "rotorcraft.core.airframe_weights",
    )
    rows = [["AFDD item", "kg"]]
    rows += [[name, f1(items[key])] for key, name in _HYD_ITEMS]
    rows.append(
        ["Flight controls and hydraulics group", f1(sum(items[key] for key, _ in _HYD_ITEMS[:-1]))]
    )
    k.table(s, 0.83, 1.9, [6.2, 1.6], rows, size=12, row_h=0.32, tint_rows=(1, 3, 4, 9))
    k.text(
        s,
        0.83,
        5.4,
        11.7,
        1.4,
        [
            ("What counts as hydraulics", {"size": 12.5, "color": GREY}),
            (
                f"The {f0(hyd)} kg are the boost mechanisms ({f1(items['controls_boost'])}), the flight-control "
                f"hydraulics ({f1(items['controls_hydraulics'])}) and the hydraulic equipment "
                f"({f1(items['hydraulic_equipment'])}). The other rows are mechanical controls and the AFCS; gear "
                "retraction is booked in the landing-gear group. Layout and redundancy: slide "
                f"{pg(d, 'l08_hydraulics')}.",
                {"bold": False, "size": 11.5},
            ),
        ],
    )
    k.notes(
        s,
        f"EN: The layout with its two independent systems is on slide {pg(d, 'l08_hydraulics')}. "
        "The masses are the AFDD items of our empty-mass build-up; the boost, hydraulic and "
        "equipment items are the hydraulics share.\n"
        f"TR: İki bağımsız sistemli düzen {pg(d, 'l08_hydraulics')}. slaytta. "
        "Kütleler boş ağırlık hesabımızdaki AFDD kalemleri.",
    )


def h02_ditching(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Ditching scenario: float sizing, deployment, upright and inverted egress, mass statement."""
    f = d["ditching"]
    s = k.slide(
        "Systems · Ditching",
        f"{f1(f['total_m3'])} m³ of floats hold MGW + 25 % with buoyancy under the CG; roof floats stop inversion",
        "RFP §2.4 OGP kits and ditching scenario (calm sea) · Archimedes and moment balance · "
        "FAA AC 29-2C MG 10 (fresh water, 25 % excess) · rotorcraft.core.ditching · raft mass team-cited",
    )
    k.picture(s, figs["ditching"], 0.83, 1.9, w=7.1, h=4.95)
    k.text(
        s,
        8.1,
        1.95,
        4.5,
        2.3,
        [
            ("Sequence", {"size": 12.5, "color": GREY}),
            (
                f"Floats fire on water contact or pilot command: nose pair {f1(f['nose_m3'])} m³ "
                f"(Ø {f2(f['nose_diameter_m'])} m), sponson pair {f1(f['sponson_m3'])} m³ "
                f"(Ø {f2(f['sponson_diameter_m'])} m). Rotor stopped, crew opens the doors, rafts launch from "
                "both cabin doors; passengers board dry from the float tops.",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.text(
        s,
        8.1,
        4.4,
        4.5,
        2.4,
        [
            ("Upright, inverted, mass", {"size": 12.5, "color": GREY}),
            (
                f"Upright: both doors and push-out windows above water. If it rolls, two roof-edge floats "
                f"({f0(ANTI_INVERSION_FLOAT_KG)} kg allowance, inside the 165 kg maturity allowance) hold it on its "
                f"side, upper exits clear. Rafts 2 × {f0(LIFE_RAFT_PACKED_KG)} kg in the 385 kg OGP kit; MGW unchanged.",
                {"bold": False, "size": 11},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The RFP asks for a notional calm-sea ditching scenario. We size the floats so that they alone carry "
        "the maximum gross weight plus 25 % excess buoyancy in fresh water (FAA AC 29-2C, MG 10-4 item 5); the "
        "hull buoyancy comes on top. The nose and sponson pairs share the volume so "
        "the centre of buoyancy sits under the take-off CG, so the aircraft floats level. For inversion we add two "
        "roof-edge floats: if the aircraft rolls, it stops on its side with one row of exits above water instead of "
        "turning over. Their 40 kg is a team allowance taken from the maturity allowance; we found no sourced float "
        "mass, so this number is open.\n"
        "TR: RFP sakin denizde kavramsal bir suya iniş senaryosu istiyor. Şamandıraları tek başlarına maksimum brüt "
        "ağırlığın %25 fazlasını taşıyacak hacimde boyutlandırdık (FAA AC 29-2C, MG 10-4 madde 5, tatlı su); gövdenin "
        "kaldırması bunun üstüne ek pay. Burun ve sponson çiftleri hacmi "
        "kaldırma merkezi kalkış ağırlık merkezinin altında kalacak şekilde paylaşıyor, uçak düz yüzüyor. Ters dönmeye "
        "karşı iki tavan kenarı şamandırası ekledik: uçak yuvarlanırsa ters dönmek yerine yan yatıp bir sıra çıkışı su "
        "üstünde tutuyor. Bunların 40 kg'ı olgunluk payından alınan ekip varsayımı; kaynaklı bir şamandıra kütlesi "
        "bulamadık, bu sayı açık.",
    )
