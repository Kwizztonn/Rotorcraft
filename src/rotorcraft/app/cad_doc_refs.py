"""Table and figure numbers, captions and lengths in the text of the CAD hand-over document.

The two name tuples are in the order of the document, so a number in the text always fits the
caption it points to.
"""

from pathlib import Path

from rotorcraft.app.figures_cad_sheet import mm

__all__ = ["DRAWINGS", "RENDERS", "at", "drawing", "fig", "figs", "tab", "tabs", "u"]

DRAWINGS = (
    "cad_body_plan",
    "cad_side",
    "cad_plan",
    "cad_cabin",
    "door_surround",
    "cad_sponson",
    "cad_blade",
    "cad_tail",
)
RENDERS = {
    "team3_exterior": "Exterior",
    "team3_cutaway": "Cutaway with the systems",
    "team3_blade": "Blade and tip",
}
_FIGURE_NO = {name: i for i, name in enumerate((*DRAWINGS, *RENDERS), 1)}
_TABLE_NO = {
    name: i
    for i, name in enumerate(
        (
            "reading",
            "steps",
            "principal",
            "stations",
            "boxes",
            "cowling",
            "frames",
            "cabin",
            "door",
            "gear",
            "sponson_skin",
            "sponson",
            "floats",
            "mast",
            "blade",
            "tail",
            "outline",
            "shaft",
            "checks",
            "missing",
        ),
        1,
    )
}


def u(length_m: float) -> str:
    """Length for running text: whole millimetres with the unit, '6850 mm'."""
    return f"{mm(length_m)} mm"


def tab(name: str) -> str:
    """Refer to a table, 'Table 4'."""
    return f"Table {_TABLE_NO[name]}"


def tabs(first: str, link: str, last: str) -> str:
    """Refer to several tables, 'Tables 9 to 11'."""
    return f"Tables {_TABLE_NO[first]} {link} {_TABLE_NO[last]}"


def fig(name: str) -> str:
    """Refer to a figure, 'Figure 2'."""
    return f"Figure {_FIGURE_NO[name]}"


def figs(first: str, link: str, last: str) -> str:
    """Refer to several figures, 'Figures 1 to 3'."""
    return f"Figures {_FIGURE_NO[first]} {link} {_FIGURE_NO[last]}"


def at(scale: float) -> str:
    """Scale statement of a caption."""
    return f"scale 1:{scale:.0f} when printed on A4 at 100 %"


def drawing(out: Path, name: str, text: str) -> tuple[Path, str]:
    """File and caption of one drawing in ``out``."""
    return out / f"{name}.png", f"{fig(name)}. {text} All lengths in mm."
