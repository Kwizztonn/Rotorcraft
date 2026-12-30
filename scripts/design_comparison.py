"""Comparison figures of the main design and Design B for the Design B report (ADR 0036, 0037).

Run after ``rotorcraft.app.cli review`` and ``scripts/design_b.py``:
``python scripts/design_comparison.py`` (about ten seconds). It writes ``cmp_outline.pdf`` and
``cmp_results.pdf`` to ``assets/design_b``. Each outline is drawn in its own process, because the
constants of Design B replace those of the main design.
"""

import logging
import shutil
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from typing import TYPE_CHECKING

from design_b import FULL, ROOT, set_constants

if TYPE_CHECKING:
    from rotorcraft.app.figures_alternative import Outline

PICTURES = ROOT / "assets" / "design_b"


def outline(design_b: bool) -> "Outline":
    """Outline of Design B or of the main design; call it only in a fresh process."""
    if design_b:
        set_constants()
    from rotorcraft.app.figures_alternative import design_outline  # noqa: PLC0415

    return design_outline()


def main() -> None:
    """Draw both comparison figures."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("fontTools").setLevel(logging.WARNING)
    from rotorcraft.app.figures_alternative import fig_outline  # noqa: PLC0415
    from rotorcraft.app.figures_comparison import DESIGNS, fig_comparison  # noqa: PLC0415
    from rotorcraft.io.results import read_json  # noqa: PLC0415

    with ProcessPoolExecutor(2, get_context("spawn"), max_tasks_per_child=1) as pool:
        first, second = pool.map(outline, (False, True))
    names = DESIGNS[0][0], DESIGNS[1][0]
    folder = FULL / "figures"
    fig_outline(first, second, names, folder / "cmp_outline.png")
    design_b = read_json(FULL / "review.json")["data"]
    fig_comparison(read_json(ROOT / "output" / "review.json"), design_b, folder / "cmp_results.png")
    for name in ("cmp_outline", "cmp_results"):
        shutil.copy(folder / f"{name}.pdf", PICTURES / f"{name}.pdf")
    logging.info("comparison figures written to %s", PICTURES)


if __name__ == "__main__":
    main()
