"""Rev3.8 text edits on the team's own slides in ``templates/team_base.pptx``.

The base deck holds the title, the team systems slides (2-5), the CAD section 08
(6-19) and the structures slides that go to the backup (20-27), all taken from the
team's Rev3.7 deck. Their text still names the Rev3.4/3.7 numbers and the
under-floor fuel; these edits bring it to the Rev3.8 review data and shorten the
bullet subtitles to one line. Slide numbers are 1-based in the base deck.
"""

from typing import Any

from rotorcraft.common.constants import FUEL_X_M

__all__ = ["PLACEHOLDER_PREFIXES", "base_edits", "base_notes"]

Edits = dict[int, list[tuple[str, str]]]

_TR_DIGITS = str.maketrans(",.", ".,")  # 9,613.7 -> 9.613,7 (Turkish notes)
PLACEHOLDER_PREFIXES = ("IMAGE PLACEHOLDER",)  # banners over pictures that are already there
_TEAM_AIRFRAME_KG = (685, 238, 317)  # team CAD split of the Rev3.7 1,240 kg airframe
_CAD_FOOTER = (
    "PTC Creo Parametric · Master-Skeleton Assembly · model at Rev3.7 (under-floor fuel, "
    "old floats); Rev3.8 moves the fuel cells into the sponsons"
)
# Base CAD slides 7-14 shared one title and subtitle; each now says what its picture shows.
_CAD_VIEWS = {
    7: ("Creo Product Tree", "The model tree holds every sub-assembly under one master skeleton"),
    8: (
        "Master-Skeleton Workflow",
        "One skeleton drives the loft, the frame stations and the mass roll-up",
    ),
    9: (
        "Sub-Assemblies and Mass Blocks",
        "Frames, seats, fuel and engine blocks sit in the shell as separate parts",
    ),
    10: (
        "Full Assembly, Isometric",
        "The transparent shell shows the seats, the frames and the roof-mounted drive",
    ),
    11: (
        "Frames Inside the Shell",
        "The main frames take the rotor, drive and gear loads into the shell",
    ),
    12: (
        "Plan and Underside Views",
        "From above and below: cabin frames, side bodies and the tail boom on the centre line",
    ),
    13: ("Side View", "Side view: cabin, roof deck, tail boom and tail rotor"),
    14: (
        "Frame Skeleton, Exploded",
        "The frame skeleton splits into nose, cabin, aft-body and tail-boom parts",
    ),
}
_CAD_SUB_OLD = "Top-down parametric assembly in Creo synchronizes outer loft, structural frames, and mass roll-up with the 1,240 kg budget"
_SUB_AIRFRAME = (
    "•  The fuselage skeleton carries the transmission deck; a 10.20 m tail arm carries the tail"
)
_SUB_STRUCT = "•  Frames, bulkheads, longerons, stringers and skin form one load-bearing skeleton"
_SUB_MATERIAL = (
    "•  Aluminium alloys, carbon-epoxy fairings and marine coatings for fatigue and salt spray"
)


def _airframe_kg(data: dict[str, Any]) -> float:
    group = next(g for g in data["mass"]["groups"] if g["name"].startswith("Fuselage"))
    return float(group["mass_kg"])


def _team_split(total_kg: float) -> list[int]:
    """Scale the team's CAD airframe split to ``total_kg``; the last zone takes the rounding."""
    scale = total_kg / sum(_TEAM_AIRFRAME_KG)
    head = [round(kg * scale) for kg in _TEAM_AIRFRAME_KG[:-1]]
    return [*head, round(total_kg) - sum(head)]


def base_edits(data: dict[str, Any]) -> Edits:
    """Return (old, new) paragraph substitutions per base slide; each must match on its slide."""
    mgw, tank = data["mgw_kg"], data["tank_kg"]
    cell_l = data["tank_l"] / 2
    airframe = _airframe_kg(data)
    split = _team_split(airframe)
    share = f"{100 * airframe / mgw:.1f} %"
    mass = [("1,240 kg", f"{airframe:,.0f} kg")]
    footer = [
        (
            "PTC Creo Parametric · Master-Skeleton Assembly · AFDD Airframe Mass Audit (Ref: Slides 13–16)",
            _CAD_FOOTER,
        )
    ]
    cad = {
        n: [
            ("CAD Architecture & Product Tree", f"CAD · {title}"),
            (_CAD_SUB_OLD, sub),
            *footer,
        ]
        for n, (title, sub) in _CAD_VIEWS.items()
    }
    airframe_sub = [
        (
            "Internal fuselage skeleton supports the upper transmission deck, while a 10.20 m tail boom carries profiled empennage surfaces",
            _SUB_AIRFRAME[3:],
        )
    ]
    routing = [
        (
            "Under-Floor Routing: Electrical & Fuel Integration",
            "Sub-Floor Electrical Routing & Fuel Segregation",
        ),
        (
            "Dedicated sub-floor conduits and isolated structural bays route electrical harnesses and 1,976.5 kg fuel tanks clash-free",
            "Sub-floor raceways carry the harnesses; the fuel now sits in two sponson cells outside the cabin",
        ),
        (
            "Dual underfloor fuel cells (1,976.5 kg usable capacity) sit inside sealed inter-frame bays isolated by vapor-tight bulkheads and physical clearance from high-current electrical lines.",
            f"Two sponson fuel cells ({tank:,.1f} kg usable) sit outside the cabin behind vapour-tight sponson walls, clear of the sub-floor raceways. The render still shows the Rev3.7 under-floor bay.",
        ),
        (
            "Fuel System (2 × 1,213 L at x = 6.80 m)",
            f"Fuel System (2 × {cell_l:,.0f} L sponson cells at x = {FUEL_X_M:.2f} m)",
        ),
    ]
    routing_skeleton = [
        ("Under-Floor Routing: Electrical & Fuel Integration", "Sub-Floor Routing · Skeleton View"),
        (
            "Dedicated sub-floor conduits and isolated structural bays route electrical harnesses and 1,976.5 kg fuel tanks clash-free",
            "The same raceways drawn on the bare frame skeleton, skin hidden",
        ),
        ("Dedicated Under-Floor Harness Channels", "Raceways on the Frame Skeleton"),
        (
            "Outboard longitudinal raceways beneath the cabin floor carry primary power feeders and redundant avionics/flight-control harnesses from the nose bay to the upper deck and tail boom.",
            "The raceways run along the floor beams from the cockpit harness origin to the tail-boom harness extension.",
        ),
        ("Structural Frame Pass-Through Integrity", "Pass-Throughs Marked"),
        (
            "Reinforced flanged cutouts in transverse subfloor frames preserve shear stiffness while P-clamps and chafing sleeves isolate harnesses from metallic edges and rotor vibration.",
            "The labels mark where each harness crosses a sub-floor frame; the cutout detail is on the previous slide.",
        ),
        ("Fuel & Ignition-Zone Segregation", "Fuel Bay Now Empty"),
        (
            "Dual underfloor fuel cells (1,976.5 kg usable capacity) sit inside sealed inter-frame bays isolated by vapor-tight bulkheads and physical clearance from high-current electrical lines.",
            "Rev3.8 moves both fuel cells into the sponsons, so this bay carries wiring only; the skeleton still shows the Rev3.7 bay.",
        ),
        routing[-1],
    ]
    structure_sub = [
        (
            "Semi-monocoque construction distributes concentrated rotor, drive, and landing loads while preserving large cabin cutouts",
            "Semi-monocoque structure spreads rotor, drive and landing loads around large cabin cutouts",
        )
    ]
    elements_sub = [
        (
            "Frames, bulkheads, longerons, stringers, and outer skin form an integrated load-bearing skeleton from nose to tail",
            _SUB_STRUCT[3:],
        )
    ]
    material_sub = [
        (
            "Aerospace aluminium alloys, carbon-epoxy fairings, and marine coatings balance fatigue life and offshore corrosion resistance",
            _SUB_MATERIAL[3:],
        )
    ]
    edits: Edits = {
        1: [("Rev. 3.7", "Rev. 3.8")],
        2: [
            ("DDN 4-5 · Layout", "Layout · Component Positions"),
            ("Fuel tanks (2 × 1,213 L)", f"Fuel cells (2 × {cell_l:,.0f} L)"),
            ("Under the floor, x = 6.80 m", f"In the sponsons, x = {FUEL_X_M:.2f} m"),
            ("Low mass, protected in a crash", "Outside the cabin, as on the S-92"),
            ("the two underfloor tanks", "the two sponson fuel cells"),
            ("taban altındaki iki tankı", "sponsonlardaki iki yakıt hücresini"),
        ],
        3: [
            ("Two underfloor tanks", "Two sponson fuel cells"),
            ("9,650.4 kg MGW", f"{mgw:,.1f} kg MGW"),
            ("9,650.4 kilograms", f"{mgw:,.1f} kilograms"),
            ("9.650,4 kilogramlık", f"{mgw:,.1f}".translate(_TR_DIGITS) + " kilogramlık"),
            ("the underfloor tanks", "the sponson fuel cells"),
            ("taban altındaki tankları", "sponson yakıt hücrelerini"),
            (
                "Team 3 Rev3.4, slides 10, 39–41 and 43  ·  Design Brief §2.4  ·  03 December 2026",
                "Team 3 Rev3.8  ·  Design Brief §2.4",
            ),
            ("Rev3.4", "Rev3.8"),
        ],
        4: [
            (
                "Team 3 Rev3.4, slides 13, 16, 39–40 and 43  ·  Design Brief DDN 5",
                "Team 3 Rev3.8  ·  Design Brief DDN 5",
            )
        ],
        5: [("Team 3 Rev3.4, slides 22 and 41", "Team 3 Rev3.8"), ("Rev3.4", "Rev3.8")],
        6: [
            (
                "Which structural philosophy and materials carry the loads, and how are they represented in the preliminary CAD?",
                "How does the preliminary Creo CAD model represent the Rev3.8 layout?",
            ),
            ("CAD Model and Structural Subsystem", "CAD Model and Integration"),
            ("carries the 9.65 t MGW loads", f"carries the {mgw / 1000:.2f} t MGW loads"),
            ("12.9 % of MGW", f"{share} of MGW"),
            ("Slides 13–20 · Team 3 · Rev. 3.7", "Team 3 · Rev3.8"),
            *mass,
        ],
        **cad,
        8: [
            *cad[8],
            ("~685 kg", f"~{split[0]} kg"),
            ("~238 kg", f"~{split[1]} kg"),
            ("~317 kg", f"~{split[2]} kg"),
            ("12.9 % MGW", f"{share} MGW"),
            *mass,
        ],
        15: [
            *airframe_sub,
            ("9,650 kg flight loads", f"{mgw:,.0f} kg flight loads"),
            ("(317 kg zone)", f"({split[2]} kg zone)"),
        ],
        16: [
            ("Primary Airframe & Tail Structure", "Airframe · Skeleton and Tail-Boom Views"),
            (
                airframe_sub[0][0],
                "The fuselage skeleton with the skin hidden, and the tail boom from three angles",
            ),
        ],
        17: routing,
        18: routing_skeleton,
        19: [
            ("Ref: Slides 8, 15, 16, 29–33, 55c · ", ""),
            (
                "Detailed oleo-pneumatic shock struts",
                "Oleo struts, aft-retracting gear bay and sponson fuel cells.",
            ),
            *mass,
        ],
        20: [*structure_sub, ("MGW 9,650 kg", f"MGW {mgw:,.0f} kg"), *mass],
        21: [
            ("Structural Philosophy & Load Paths", "Load Paths · Literature Figures"),
            (
                structure_sub[0][0],
                "Published figures: load introduction, frame stations and section properties",
            ),
        ],
        22: elements_sub,
        23: [
            ("Primary Structural Elements", "Structural Elements · Manufacturing Types"),
            (
                elements_sub[0][0],
                "Sheet-metal, NC-machined and extruded parts make up the frame skeleton",
            ),
        ],
        24: [
            ("Primary Structural Elements", "Structural Elements · Shop Examples"),
            (
                elements_sub[0][0],
                "Example frame and stringer assemblies (photos of other aluminium airframes)",
            ),
        ],
        25: [
            (
                "A 4.40 × 2.55 × 1.78 m cabin packages 16 offshore passengers with emergency egress above an energy-absorbing subfloor",
                "A 4.40 × 2.55 × 1.78 m cabin seats 16 passengers above an energy-absorbing subfloor",
            ),
            (
                "while shielding underfloor fuel tanks and supporting the 3.70 m track wheeled gear.",
                "while shielding the sub-floor raceways; the main gear on a 3.70 m track retracts aft into the sponsons.",
            ),
            (" · Slide 55c", ""),
        ],
        26: material_sub,
        27: [
            ("Material Selection, Fasteners & Protection", "Materials · Shop Examples"),
            (
                material_sub[0][0],
                "Example bulkhead, rib and spar parts (photos of other airframes)",
            ),
        ],
    }
    return edits


def base_notes(data: dict[str, Any]) -> dict[int, str]:
    """Return speaker notes that replace stale notes on base slides."""
    tank, cell_l = data["tank_kg"], data["tank_l"] / 2
    return {
        4: (
            "English\n"
            f"The cross-section shows the two fuel cells in the sponsons, centred at x = {FUEL_X_M:.2f} m from "
            f"the nose datum, close to the mast. Each cell holds {cell_l:,.0f} litres of the sized fuel, "
            f"{tank:,.1f} kg in total. The table links the fuel loads to the deck arrival state; burning the "
            "M1 fuel moves the CG by about 2 cm because the cells sit near the mast.\n"
            "Türkçe\n"
            f"Kesitte iki yakıt hücresi sponsonlarda, burun datumundan {FUEL_X_M:.2f} m'de, rotor direğine "
            f"yakın duruyor. Her hücre boyutlandırılan yakıtın {cell_l:,.0f} litresini taşıyor, toplam "
            f"{tank:,.1f} kg. Tablo yakıt yüklerini FPSO'ya iniş durumuna bağlıyor; hücreler direğe yakın "
            "olduğu için M1 yakıtını yakmak CG'yi yaklaşık 2 cm kaydırıyor."
        ),
    }
