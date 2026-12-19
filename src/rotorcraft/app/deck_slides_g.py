"""Systems slides: hydraulic block schematic and the ditching scenario (RFP §2.4)."""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, f2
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
        "Systems · Hydraulics",
        f"Two MGB-driven hydraulic systems feed every flight servo; hydraulics weigh {f0(hyd)} kg",
        "NASA NDARC Theory §19-7 (AFDD flight-control and hydraulic weights) · UUM 527E Systems lecture · "
        "rotorcraft.core.airframe_weights",
    )
    k.picture(s, figs["hydraulics"], 0.83, 1.85, w=7.2)
    rows = [["AFDD item", "kg"]]
    rows += [[name, f1(items[key])] for key, name in _HYD_ITEMS]
    rows.append(
        ["Flight controls and hydraulics group", f1(sum(items[key] for key, _ in _HYD_ITEMS[:-1]))]
    )
    k.table(s, 8.35, 1.9, [3.3, 0.9], rows, size=10.5, row_h=0.31, tint_rows=(1, 3, 4, 9))
    k.text(
        s,
        0.83,
        5.4,
        11.7,
        1.4,
        [
            ("Why this layout", {"size": 12.5, "color": GREY}),
            (
                "Pumps on the MGB accessory drive keep pressure in autorotation and after an engine failure. Each "
                "system drives one stage of the three dual-tandem main-rotor servos and the tail servo, so one "
                "system loss leaves full control at reduced rate; gear, brakes and rotor brake sit behind a "
                "priority valve on System 2.",
                {"bold": False, "size": 11.5},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The hydraulic layout follows the usual medium-twin practice from the Systems lecture: two independent "
        "systems, both driven from the main gearbox so they work with the engines out, each feeding one stage of every "
        "flight-control servo. Utility loads take only System 2 behind a priority valve, so a utility leak cannot drain "
        "the flight controls. The masses are the AFDD items of our empty-mass build-up; the boost, hydraulic and "
        "equipment items are the hydraulics share.\n"
        "TR: Hidrolik düzen Systems dersindeki orta sınıf çift motorlu uygulamayı izliyor: iki bağımsız sistem, ikisi de "
        "ana dişli kutusundan tahrikli, böylece motorlar dursa da çalışıyor; her biri her uçuş servosunun bir kademesini "
        "besliyor. Yardımcı yükler yalnız 2. sistemde ve öncelik valfinin arkasında; yardımcı hattaki bir kaçak uçuş "
        "kumandalarını boşaltamıyor. Kütleler boş ağırlık hesabımızdaki AFDD kalemleri.",
    )


def h02_ditching(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Ditching scenario: float sizing, deployment, upright and inverted egress, mass statement."""
    f = d["ditching"]
    s = k.slide(
        "Systems · Ditching",
        f"{f1(f['total_m3'])} m³ of floats hold MGW + 25 % with buoyancy under the CG; roof floats stop inversion",
        "RFP §2.4 OGP kits and ditching scenario (calm sea) · Archimedes and moment balance · "
        "rotorcraft.core.ditching · raft mass team-cited",
    )
    k.picture(s, figs["ditching"], 0.83, 1.8, w=11.7)
    k.text(
        s,
        0.83,
        5.55,
        5.7,
        1.4,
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
        6.85,
        5.55,
        5.7,
        1.4,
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
        "the maximum gross weight plus 25 % excess buoyancy (FAA AC 29-2C guidance, secondary quote, unverified); the "
        "hull buoyancy comes on top. The nose and sponson pairs share the volume so "
        "the centre of buoyancy sits under the take-off CG, so the aircraft floats level. For inversion we add two "
        "roof-edge floats: if the aircraft rolls, it stops on its side with one row of exits above water instead of "
        "turning over. Their 40 kg is a team allowance taken from the maturity allowance; we found no sourced float "
        "mass, so this number is open.\n"
        "TR: RFP sakin denizde kavramsal bir suya iniş senaryosu istiyor. Şamandıraları tek başlarına maksimum brüt "
        "ağırlığın %25 fazlasını taşıyacak hacimde boyutlandırdık (FAA AC 29-2C, ikincil kaynak, doğrulanmadı); gövdenin "
        "kaldırması bunun üstüne ek pay. Burun ve sponson çiftleri hacmi "
        "kaldırma merkezi kalkış ağırlık merkezinin altında kalacak şekilde paylaşıyor, uçak düz yüzüyor. Ters dönmeye "
        "karşı iki tavan kenarı şamandırası ekledik: uçak yuvarlanırsa ters dönmek yerine yan yatıp bir sıra çıkışı su "
        "üstünde tutuyor. Bunların 40 kg'ı olgunluk payından alınan ekip varsayımı; kaynaklı bir şamandıra kütlesi "
        "bulamadık, bu sayı açık.",
    )
