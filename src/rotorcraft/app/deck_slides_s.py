"""Systems slides: system masses, cockpit and avionics, controls and electrical power, installation.

Renders come from the Sunumatik three.js kit (viz/sunumatik, ADR 0013). The kit models a
light-twin class helicopter, so every render is captioned as an illustration, not Team 3
geometry. System masses are the AFDD groups of the Rev3.9 baseline [Johnson2012NDARC, §19].
"""

from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import f0, f1, pg
from rotorcraft.app.deck_kit import GREY, ORANGE, TEAL, TINT, WHITE, DeckKit
from rotorcraft.common.constants import CT7_8A6_DRY_MASS_KG

__all__ = ["s1_systems", "s2_cockpit", "s3_controls_power", "s4_installation"]

Data = dict[str, Any]
Figs = dict[str, Path]
_MODEL_NOTE = "Team 3 model render, built from the layout constants"
_BAY_NOTE = "Team 3 engine-bay render (team 3-D model)"
_SYSTEMS = (
    ("Flight controls", "Flight controls and hydraulics"),
    ("Avionics", "Avionics, electrical, APU, wiring"),
    ("Fuel system", "Fuel system and tanks"),
    ("Wheeled", "Retractable landing gear"),
    ("Cabin", "Cabin, seats, doors, furnishing"),
    ("OGP", "Offshore (OGP) kits"),
)


def _render(
    k: DeckKit,
    s: object,
    assets: Path,
    name: str,
    x: float,
    y: float,
    w: float,
    note: str = _MODEL_NOTE,
) -> None:
    pic = k.picture(s, assets / name, x, y, w=w)
    bottom = (pic.top + pic.height) / 914400  # type: ignore[attr-defined]  # EMU per inch
    k.text(s, x, bottom + 0.03, w, 0.3, [note], size=11, color=GREY, bold=False)


def _group(d: Data, prefix: str) -> dict[str, Any]:
    return dict(next(g for g in d["mass"]["groups"] if g["name"].startswith(prefix)))


def s1_systems(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """System masses against the empty mass, with the AFDD range of the fixed groups."""
    groups = [(label, _group(d, p)) for p, label in _SYSTEMS]
    total = sum(g["mass_kg"] for _, g in groups)
    empty = d["empty_kg"]
    s = k.slide(
        "Systems · Overview",
        f"Systems and equipment weigh {f0(total)} kg, {100 * total / empty:.0f} % of the empty mass",
        "Johnson, NDARC Theory 1.6 §19 (AFDD82 equations, Tables 19-20 fixed groups) · RFP §2.4 OGP kits",
    )
    rows = [["System group", "kg", "% empty", "AFDD range kg"]]
    for label, g in groups:
        rng = g["range_kg"]
        rows.append(
            [
                label,
                f0(g["mass_kg"]),
                f"{100 * g['mass_kg'] / empty:.1f}",
                "–" if rng is None else f"{f0(rng[0])}-{f0(rng[1])}",
            ]
        )
    rows.append(["Total", f0(total), f"{100 * total / empty:.1f}", ""])
    k.table(
        s,
        0.83,
        1.95,
        [3.6, 1.0, 1.1, 1.6],
        rows,
        size=14,
        row_h=0.46,
        bold_rows=[len(rows) - 1],
        tint_rows=[len(rows) - 1],
    )
    k.text(
        s,
        0.83,
        5.85,
        7.3,
        0.9,
        [
            ("How to read it", {"size": 14, "color": TEAL}),
            (
                "Equations give the controls, fuel system and gear; avionics and furnishing are fixed groups, "
                "so we carry the low end of the AFDD range and keep a 165 kg maturity allowance.",
                {"bold": False, "size": 14},
            ),
        ],
    )
    k.picture(s, assets / "renders" / "team3_exterior.png", 8.45, 2.1, w=4.4)
    k.notes(
        s,
        "EN: Six groups make up the systems. The avionics and furnishing masses are fixed values; the table shows the AFDD "
        "range so the reader sees which numbers are least certain. Render: Team 3 geometry; cutaway on the next slide.\n"
        "TR: Sistemler altı gruptan oluşur. Aviyonik ve döşeme sabit değerdir; tablo AFDD aralığını gösterir, böylece en "
        "belirsiz sayılar görünür. Görsel Team 3 geometrisinden; kesit bir sonraki slaytta.",
    )


def s2_cockpit(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Two-pilot IFR cockpit, avionics fit and offshore safety equipment (design choices)."""
    avio = _group(d, "Avionics")
    s = k.slide(
        "Systems · Cockpit and Avionics",
        "A two-pilot IFR glass cockpit flies night and IMC approaches to the FPSO",
        "Team 3 avionics fit (design choice) · RFP §2.4 (OGP kits: weather radar, auto ELT) · NDARC Table 19-20 fixed masses",
    )
    _render(k, s, assets, "renders/team3_cutaway.png", 0.83, 2.3, 6.1)
    cols = (
        (
            "Displays",
            [
                "4 multi-function displays (PFD and ND each side)",
                "Standby attitude, airspeed, altitude",
            ],
        ),
        (
            "Flight",
            ["4-axis AFCS: coupled approach and hover hold", "Dual GNSS / FMS, weather radar"],
        ),
        ("Safety", ["HTAWS, TCAS, auto-deploy ELT", "Health and usage monitoring (HUMS), CVFDR"]),
    )
    y = 1.95
    for head, items in cols:
        k.text(s, 7.25, y, 5.3, 0.35, [head], size=16, color=TEAL)
        k.bullets(s, 7.25, y + 0.38, 5.3, 0.9, items, size=14)
        y += 1.4
    k.text(
        s,
        7.25,
        y + 0.05,
        5.3,
        0.7,
        [
            (
                f"Mass: {f0(avio['mass_kg'])} kg incl. electrical and an unused APU allowance (AFDD range up to {f0(avio['range_kg'][1])} kg)",
                {"bold": False, "size": 13, "color": GREY},
            )
        ],
    )
    k.notes(
        s,
        "EN: The fit is our choice for offshore night and instrument flight; the RFP names the weather radar and the "
        "automatic ELT. The mass is the low end of the AFDD fixed range, an open risk listed on the limitations slide.\n"
        "TR: Donanım, açık denizde gece ve aletli uçuş için bizim seçimimizdir; RFP hava radarı ve otomatik ELT'yi ister. "
        "Kütle AFDD sabit aralığının alt ucudur; açık risk olarak sınırlamalar slaytında yer alır.",
    )


def s3_controls_power(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Hydraulic swashplate controls and the two-channel electrical system."""
    s = k.slide(
        "Systems · Controls and Power",
        "Two hydraulic systems move the swashplate; two generators feed separate buses",
        "Johnson (2013) §1.1 Fig. 1.3 (swashplate), §2.2 (θ = θ0 + θ1c cos ψ + θ1s sin ψ) · Team 3 electrical load table (28 V DC) · Team 3 architecture (design choice)",
    )
    _render(k, s, assets, "renders/team3_blade.png", 0.83, 2.6, 4.6)
    k.text(
        s,
        0.83,
        5.05,
        4.6,
        1.6,
        [
            ("θ(ψ) = θ0 + θ1c cos ψ + θ1s sin ψ", {"size": 16}),
            (
                "Collective θ0 sets thrust; cyclic θ1c, θ1s tilt the disc. Three dual-chamber servos drive the swashplate; a fourth drives the tail pitch.",
                {"bold": False, "size": 13},
            ),
        ],
    )
    gen = [("Starter-gen 1\n28 V, 300 A", 1.95), ("Starter-gen 2\n28 V, 300 A", 4.35)]
    for label, y in gen:
        k.box(s, 6.0, y, 1.6, 0.8, label, size=13)
        k.arrow(s, 7.6, y + 0.4, 8.2, y + 0.4)
    k.box(s, 8.2, 1.95, 1.7, 0.8, "DC bus 1", size=13)
    k.box(s, 8.2, 4.35, 1.7, 0.8, "DC bus 2", size=13)
    k.box(s, 8.2, 3.15, 1.7, 0.8, "Essential bus\nbattery", fill=ORANGE, color=WHITE, size=13)
    k.arrow(s, 9.05, 2.75, 9.05, 3.15)
    k.arrow(s, 9.05, 4.35, 9.05, 3.95)
    k.box(s, 10.5, 3.15, 1.9, 0.8, "External power\nground start", fill=TINT, size=13)
    k.arrow(s, 10.5, 3.55, 9.9, 3.55)
    k.text(
        s,
        6.0,
        5.45,
        6.5,
        1.2,
        [
            ("Why two of everything", {"size": 14, "color": TEAL}),
            (
                "Each hydraulic system and each generator alone keeps the aircraft controllable. One 28 V × 300 A generator (8.4 kW) carries the 5.33 kW one-source peak of the team load table.",
                {"bold": False, "size": 14},
            ),
        ],
    )
    k.notes(
        s,
        "EN: The swashplate turns stick inputs into blade pitch. Two hydraulic systems and two generators make each "
        f"channel redundant; hydraulic details are on slide {pg(d, 'h01_hydraulics')}. Render: Team 3 model.\n"
        "TR: Salınım plakası pilot girdisini pala hatvesine çevirir. İki hidrolik sistem ve iki jeneratör her kanalı yedekli "
        f"yapar; hidrolik ayrıntılar slayt {pg(d, 'h01_hydraulics')}'de. Görsel Team 3 modelinden.",
    )


def s4_installation(k: DeckKit, d: Data, figs: Figs, assets: Path) -> None:
    """Engine and main-gearbox installation above the cabin."""
    dt = d["drivetrain"]
    eng = _group(d, "Two engines")
    drive = _group(d, "MGB")
    s = k.slide(
        "Systems · Powerplant Installation",
        f"Both engines feed one {dt['ratio_main']:.1f}:1 main gearbox on the cabin roof",
        "EASA TCDS E.010 (CT7-8A6, 21,945 rpm) · NDARC Table 29-13 (N_gb) · team layout",
    )
    _render(k, s, assets, "engine_bay_render.png", 0.83, 1.95, 3.9, _BAY_NOTE)
    _render(k, s, assets, "renders/team3_cutaway.png", 4.95, 2.3, 3.9)
    stats = (
        (f"{f0(eng['mass_kg'])} kg", "two engines and installation"),
        (f"{f0(drive['mass_kg'])} kg", "gearboxes, shafts and rotor brake"),
        (f"{f1(CT7_8A6_DRY_MASS_KG)} kg", "dry mass of one CT7-8A6"),
    )
    for i, (value, label) in enumerate(stats):
        k.stat(s, 9.3, 1.95 + 1.3 * i, value, label)
    k.text(
        s,
        0.83,
        5.25,
        8.0,
        1.3,
        [
            ("Layout", {"size": 14, "color": TEAL}),
            (
                "Engines sit side by side behind the MGB with a firewall between them; the MGB drives the mast, the tail shaft "
                "through the intermediate and tail gearboxes, and the two hydraulic pumps. Each engine drives its own starter-generator.",
                {"bold": False, "size": 14},
            ),
        ],
    )
    k.notes(
        s,
        f"EN: The engines run at {f0(dt['engine_rpm'])} rpm and the rotor at {f0(dt['rotor_rpm'])} rpm. Masses are the AFDD "
        f"groups; the drive train slide ({pg(d, 's10_drivetrain')}) gives the speeds and torques. Renders: Team 3 engine bay and model cutaway.\n"
        f"TR: Motorlar {f0(dt['engine_rpm'])} d/dk, rotor {f0(dt['rotor_rpm'])} d/dk döner. Kütleler AFDD gruplarıdır; hızlar "
        f"ve torklar güç aktarma slaytında ({pg(d, 's10_drivetrain')}). Görseller Team 3 motor bölmesi ve model kesitinden.",
    )
