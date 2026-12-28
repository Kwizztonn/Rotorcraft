"""Mass pages: allocation by subsystem, mass by zone and the structural concept.

Figures come from ``app/figures_mass_cad.py`` (``FIGURES`` names ``mass_allocation``,
``mass_zones``, ``structure``); numbers from ``output/review.json`` and ``app/cad_mass.py``.
"""

from pathlib import Path
from typing import Any

from rotorcraft.app.cad_mass import UPPER_DECK, zone_masses
from rotorcraft.app.deck_content import f0, f1
from rotorcraft.app.deck_kit import GREY, DeckKit
from rotorcraft.app.figures_mass_cad import mgw_categories
from rotorcraft.common.constants import STRUCTURE_FRAMES_M

__all__ = ["m01_mass_allocation", "m02_mass_zones", "m03_structure"]

Data = dict[str, Any]
Figs = dict[str, Path]
_USEFUL = ("Crew", "Passengers and bags", "Fuel")


def m01_mass_allocation(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Donut of the M1 take-off mass by subsystem with the matching coloured side view."""
    cats = mgw_categories(d)
    total = sum(kg for *_, kg in cats)
    useful = sum(kg for label, _, kg in cats if label in _USEFUL)
    top = sorted((c for c in cats if c[0] not in _USEFUL), key=lambda c: -c[2])[:3]
    s = k.slide(
        "Mass · Allocation",
        f"Empty mass is {f1(100 * (total - useful) / total)} % of the {f0(total)} kg take-off mass; "
        "airframe, drive and rotor lead",
        "output/review.json: AFDD weight groups (table of group weights) and M1 useful load · RFP §2.3",
    )
    k.picture(s, figs["mass_allocation"], 0.83, 1.9, w=7.3, h=4.95)
    big = ", ".join(f"{label.lower()} {f0(kg)} kg" for label, _, kg in top)
    k.text(
        s,
        8.35,
        1.95,
        4.25,
        3.0,
        [
            f"Largest groups: {big}.",
            f"Useful load (crew, passengers, fuel): {f0(useful)} kg ({f1(100 * useful / total)} %).",
        ],
        size=14,
        color=GREY,
        bold=False,
    )
    k.notes(
        s,
        "EN: The ring splits the M1 take-off mass into the AFDD weight groups plus crew, passengers with "
        "baggage and fuel. The side view uses the same colours and puts a dot at every group's CG: the heavy "
        "groups (rotor, gearbox, engines, fuel) sit within about one metre of the mast, which is why the CG "
        "band stays narrow.\n"
        "TR: Halka M1 kalkış kütlesini AFDD ağırlık gruplarına, mürettebata, bagajlı yolculara ve yakıta "
        "ayırıyor. Yan görünüş aynı renkleri kullanıyor ve her grubun ağırlık merkezine bir nokta koyuyor: "
        "ağır gruplar (rotor, dişli kutusu, motorlar, yakıt) mile yaklaşık bir metre içinde; ağırlık merkezi "
        "bandı bu yüzden dar.",
    )


def m02_mass_zones(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Cut the aircraft into zones and show the empty and useful-load mass of each."""
    zones, cg_zone, cg_model = zone_masses(d)
    deck = next(z for z in zones if z.name == UPPER_DECK)
    cabin = max(zones, key=lambda z: z.empty_kg + z.useful_kg)
    s = k.slide(
        "Mass · Zones",
        f"The cabin zone carries {f0(cabin.empty_kg + cabin.useful_kg)} kg and the upper deck "
        f"{f0(deck.empty_kg)} kg: the mass sits around the mast",
        "core/zones.py (skin-area spread of the shell, lever-rule gear split) · app/cad_mass.py · ADR 0018",
    )
    k.picture(s, figs["mass_zones"], 1.2, 1.85, w=11.6, h=4.6)
    k.text(
        s,
        0.83,
        6.55,
        11.6,
        0.4,
        [
            f"Zone picture CG x = {cg_zone:.3f} m vs weight model {cg_model:.3f} m: the shell mass is spread "
            "by skin area here, so the picture sits a few centimetres aft; CG limits use the weight model."
        ],
        size=11,
        color=GREY,
        bold=False,
    )
    k.notes(
        s,
        "EN: Every kilogram of the take-off mass is placed in one zone. The airframe shell is spread over the "
        "zones by skin area, the nose and main gear by the lever rule, and the tail drive shafts go to the boom; "
        "the rotor, gearbox and engines form the upper deck. The zone picture keeps the total mass; its CG is "
        "a few centimetres aft of the weight model only because of the skin-area spread.\n"
        "TR: Kalkış kütlesinin her kilogramı bir bölgeye konuyor. Gövde kabuğu bölgelere yüzey alanına göre, "
        "burun ve ana iniş takımı kaldıraç kuralıyla dağıtılıyor, kuyruk tahrik milleri kuyruk konisine gidiyor; "
        "rotor, dişli kutusu ve motorlar üst güverteyi oluşturuyor. Bölge resmi toplam kütleyi koruyor; ağırlık "
        "merkezinin ağırlık modelinden birkaç santim geride olmasının tek nedeni yüzey alanına göre dağıtım.",
    )


def m03_structure(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Concept primary structure: frames at load inputs, keel, floor, deck, boom and fin."""
    items = d["mass"]["items"]
    shell = items["body"] + items["body_crash"]
    s = k.slide(
        "Systems · Structure",
        f"Ten frames take the concentrated loads into a {f0(shell)} kg semi-monocoque shell",
        "Concept layout, only the F4 door surround is sized (ADR 0025) · frame stations common.constants.STRUCTURE_FRAMES_M · "
        "shell mass AFDD body + crashworthiness (output/review.json)",
    )
    k.picture(s, figs["structure"], 1.55, 1.85, w=11.6, h=4.4)
    frames = [f"F{i} {x:.2f} m {what}" for i, (x, what) in enumerate(STRUCTURE_FRAMES_M, 1)]
    k.text(
        s,
        0.83,
        6.3,
        11.6,
        0.6,
        [" · ".join(frames[:5]), " · ".join(frames[5:])],
        size=10,
        color=GREY,
        bold=False,
    )
    k.notes(
        s,
        "EN: A frame sits wherever a concentrated load enters the shell: gear trunnions, the two main lift frames "
        "under the gearbox mounts, the cabin bulkheads, the boom attachment and the tail surfaces. Keel beams "
        "under the floor carry the crash and float loads, the roof beams carry the engines and gearbox, and four "
        "longerons run along the boom. This is a layout concept for the CAD model; only the members around the aft door at F4 have a preliminary size, on the next slide.\n"
        "TR: Yoğun bir yükün kabuğa girdiği her yerde bir çerçeve var: iniş takımı bağlantıları, dişli kutusu "
        "bağlantılarının altındaki iki ana taşıyıcı çerçeve, kabin perdeleri, kuyruk konisi bağlantısı ve kuyruk "
        "yüzeyleri. Taban altındaki omurga kirişleri çarpma ve yüzdürücü yüklerini, tavan kirişleri motorları ve "
        "dişli kutusunu taşıyor, kuyruk konisi boyunca dört uzun eleman var. Bu CAD modeli için bir yerleşim "
        "konsepti; yalnızca F4'teki arka kapının çevresi ön boyutlandırıldı, sonraki slaytta.",
    )
