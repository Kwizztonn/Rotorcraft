"""Agenda and section dividers: the storyline of the presenter deck.

Each section opens with a divider that states its answer in one sentence and
three numbers from the results; the agenda lists the sections with their pages.
Detail slides sit in the backup section after the summary (ADR 0014).
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1
from rotorcraft.app.deck_kit import GREY, NAVY, ORANGE, DeckKit
from rotorcraft.common.constants import H175_SCHEDULED_MH_PER_FH

__all__ = ["SECTIONS", "agenda", "dividers"]

Data = dict[str, Any]
Figs = dict[str, Path]
Builder = Callable[[DeckKit, Data, Figs, Path], None]


@dataclass(frozen=True)
class Section:
    """One part of the storyline: title, the question it answers and its first and last slide."""

    title: str
    question: str
    answer: str
    first: str
    last: str
    stats: Callable[[Data], list[tuple[str, str]]]


def _span(d: Data, sec: Section) -> str:
    return f"{d['_pages'][sec.first]}-{d['_pages'][sec.last]}"


def _group(d: Data, prefix: str) -> float:
    return float(next(g["mass_kg"] for g in d["mass"]["groups"] if g["name"].startswith(prefix)))


def _systems_kg(d: Data) -> float:
    prefixes = ("Flight controls", "Avionics", "Fuel system", "Wheeled", "Cabin", "OGP")
    return sum(_group(d, p) for p in prefixes)


def _ct7(d: Data) -> dict[str, Any]:
    return next(e for e in d["rev3"]["engines"] if e["name"] == "CT7-8A6")


SECTIONS: tuple[Section, ...] = (
    Section(
        "Requirements and configuration",
        "What does the RFP ask for, and which layout answers it?",
        "A conventional twin with one main and one tail rotor fits the 20.88 m envelope and has the strongest offshore precedent.",
        "s02_response",
        "p01_dimensions",
        lambda d: [
            (f"{d['turning_d_value_m']:.2f} m", "D-value (RFP limit 20.88 m)"),
            ("16 pax", "M1, 193 km to the FPSO"),
            ("1 + 1", "main and tail rotor, twin engine"),
        ],
    ),
    Section(
        "Mass and fuel",
        "How heavy is the aircraft, and how much fuel do the missions burn?",
        "The mass loop closes when M1 lands with exactly its reserve; M2 with 10 passengers sets the tank size.",
        "s07_closure",
        "s13_cruise",
        lambda d: [
            (f"{f0(d['mgw_kg'])} kg", "design gross mass (MGW)"),
            (
                f"{f0(d['empty_kg'])} kg",
                f"empty mass, {100 * d['empty_kg'] / d['mgw_kg']:.0f} % of MGW",
            ),
            (f"{f0(d['tank_kg'])} kg", "fuel tank, set by M2"),
        ],
    ),
    Section(
        "Main rotor and blade",
        "Which rotor and blade carry 9.6 t at the lowest power without stalling?",
        "Six blades on a 16.40 m rotor keep the advancing tip at drag divergence and the retreating blade below stall at V_LRC.",
        "s14_rotor",
        "p03_lift_drag",
        lambda d: [
            ("Ø16.40 m", "6 blades, 213 m/s tip speed"),
            (f"{f0(d['hover']['installed_kw'])} kW", "installed hover power, OGE"),
            (f"FM {d['hover']['fm']:.2f}", "−18° twist, taper 0.68, swept tip"),
        ],
    ),
    Section(
        "Control, tail and clearance",
        "Can the pilot trim the aircraft in wind, and do the blades clear the cabin?",
        "A 3.38 m tail rotor holds heading in 35 kt from any side; mast tilt and the raised hub keep flapping and blade clearance in limits.",
        "s19_yaw",
        "g01_clearance",
        lambda d: [
            ("Ø3.38 m", "tail rotor, 35 kt from any direction"),
            (f"{d['flapping']['mast_tilt_deg']:g}°", "forward mast tilt"),
            (
                f"{d['clearance']['design']['gap_stop_m']:.2f} m",
                "blade-to-cabin gap at the flapping stop",
            ),
        ],
    ),
    Section(
        "Powerplant, OEI and performance",
        "Which engine, is the aircraft safe when one fails at the deck, and how far and high can it fly?",
        "Two CT7-8A6 engines give a one-engine margin at the FPSO; the Category A landing keeps rotor speed above 90 %.",
        "l07_powerplant",
        "p06_speed_altitude",
        lambda d: [
            ("2 × CT7-8A6", f"{f0(_ct7(d)['mcp_aeo_kw'] / 2)} kW installed MCP each"),
            (f"{f0(_ct7(d)['hover_oei_mass_kg'])} kg", "one-engine hover mass (30 s)"),
            ("88.5 : 1", "main gearbox ratio, three gearboxes"),
        ],
    ),
    Section(
        "Cabin and systems",
        "How are the 16 passengers, the crew and the aircraft systems packaged?",
        "A four-abreast cabin, a two-pilot IFR cockpit and the offshore kits are carried in the AFDD system mass groups.",
        "s26_cabin",
        "h02_ditching",
        lambda d: [
            (
                f"{f0(_systems_kg(d))} kg",
                f"systems and equipment, {100 * _systems_kg(d) / d['empty_kg']:.0f} % of empty",
            ),
            ("2 pilots", "IFR glass cockpit, 4-axis AFCS"),
            (f"{f1(d['ditching']['total_m3'])} m³", "emergency float volume"),
        ],
    ),
    Section(
        "Cost and closure",
        "What does the fleet cost to run, and what is still open?",
        "Mission cost factors replace dollars, as the RFP asks; the open items are listed with the check that closes each.",
        "s27_fleet",
        "s31_summary",
        lambda d: [
            (str(d["fleet"]["calm"]["aircraft"]), "aircraft in the fleet"),
            (f1(H175_SCHEDULED_MH_PER_FH), "maintenance hours per flight hour (H175)"),
            ("Table XX", "SI and US units"),
        ],
    ),
)
BACKUP = Section(
    "Backup",
    "Inputs, checks and literature behind the main slides",
    "Each number on a main slide traces back to an input, a sweep or a source here.",
    "s03_compliance",
    "s32_references",
    lambda d: [],
)


def agenda(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Agenda: one line per section with the question it answers and its pages."""
    s = k.slide(
        "Agenda",
        "Seven questions, answered in order; inputs and checks sit in the backup",
        "Team 3 · Rev3.8",
    )
    y = 1.95
    for i, sec in enumerate((*SECTIONS, BACKUP), start=1):
        number = f"{i:02d}" if sec is not BACKUP else "B"
        k.text(s, 0.83, y, 0.7, 0.5, [number], size=22, color=ORANGE)
        k.text(s, 1.55, y + 0.04, 4.1, 0.5, [sec.title], size=17)
        k.text(s, 5.75, y + 0.07, 5.9, 0.5, [sec.question], size=14, color=GREY, bold=False)
        k.text(
            s,
            11.6,
            y + 0.07,
            0.95,
            0.5,
            [_span(d, sec)],
            size=14,
            color=GREY,
            bold=False,
        )
        y += 0.58
    k.notes(
        s,
        "EN: The talk follows seven questions. Each section opens with its answer and three numbers; the backup holds the "
        "inputs, sweeps and literature for questions.\n"
        "TR: Sunum yedi soruyu sırayla cevaplar. Her bölüm cevabı ve üç sayıyla açılır; girdiler, taramalar ve literatür "
        "sorular için yedek (backup) bölümündedir.",
    )


def _divider(n: int, sec: Section) -> Builder:
    def build(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
        label = f"{n:02d}" if n else "B"
        s = k.slide(f"Section {label}", sec.question, f"Slides {_span(d, sec)}")
        k.text(s, 0.83, 2.25, 1.6, 1.2, [label], size=66, color=ORANGE)
        k.text(s, 2.55, 2.6, 10.0, 0.8, [sec.title], size=34, color=NAVY)
        k.text(s, 0.83, 3.55, 11.7, 0.8, [sec.answer], size=18, color=GREY, bold=False)
        for j, (value, caption) in enumerate(sec.stats(d)):
            k.stat(s, 0.83 + 4.0 * j, 4.75, value, caption)
        k.notes(
            s,
            f"EN: Section {label}, {sec.title}. {sec.question} {sec.answer}\nTR: Bölüm {label}: {sec.title}.",
        )

    build.__name__ = f"divider_{n}"
    return build


def dividers() -> list[Builder]:
    """Divider builders for sections 1-7 and the backup (index 0 = backup)."""
    return [_divider(0, BACKUP), *(_divider(i, sec) for i, sec in enumerate(SECTIONS, start=1))]
