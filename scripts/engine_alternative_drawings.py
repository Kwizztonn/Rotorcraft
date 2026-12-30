"""Drawings, CAD tables and 3D views of the matched engine alternative (ADR 0036).

Run after ``scripts/engine_alternative.py``: ``python scripts/engine_alternative_drawings.py`` (two
minutes; needs Node with Playwright). It writes the CAD package to
``output/engine_alternative/cad``, checks the 3D model against the review of the case
(``viz/team3/check_model.mjs``) and copies the report figures to ``assets/engine_alternative``.

The matched case is drawn in its own process with its constants, by the same functions as Rev3.9.
"""

import json
import logging
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from typing import TYPE_CHECKING

from engine_alternative import ASSET, CASES, FULL, ROOT, apply

if TYPE_CHECKING:
    from rotorcraft.app.figures_alternative import Outline

CASE = "matched"
PICTURES = ROOT / "assets" / "engine_alternative"
CHARTS = (
    "dimensions",
    "power_curve",
    "cg",
    "radius_payload",
    "speed_altitude",
    "oei_static",
    "takeoff",
    "landing",
)
DRAWINGS = ("cad_side", "cad_plan", "cad_sponson", "cad_blade", "cad_tail")
RENDERS = ("team3_exterior", "team3_cutaway", "team3_blade", "team3_aft", "team3_top")
# width and height of the engine certificates, m: CT7-8A6 [EASA2023CT7], RTM322-01/9A [EASA2024E009]
ENVELOPES_M = ((0.660, 0.635), (0.689, 0.648))


def outline(name: str | None) -> "Outline":
    """Outline of one case, or of Rev3.9 for ``None``; call it only in a fresh process."""
    if name is not None:
        apply(CASES[name].constants, CASES[name].group_x_m)
    from rotorcraft.app.figures_alternative import design_outline  # noqa: PLC0415

    return design_outline()


def geometry(name: str) -> None:
    """Geometry file of one case for the 3D model; call it only in a fresh process."""
    apply(CASES[name].constants, CASES[name].group_x_m)
    from rotorcraft.app.geometry_export import write_geometry  # noqa: PLC0415
    from rotorcraft.io.results import read_json  # noqa: PLC0415

    path = FULL / "team3_geometry.json"
    write_geometry(read_json(FULL / f"{name}.json"), path)
    engine = CASES[name].engine
    label = {"engine_label": f"{engine.count} × {engine.name.split()[0]} turboshaft"}
    path.write_text(json.dumps(json.loads(path.read_text("utf-8")) | label), encoding="utf-8")


def drawings(name: str) -> None:
    """CAD package and charts of one case; call it only in a fresh process."""
    apply(CASES[name].constants, CASES[name].group_x_m)
    from rotorcraft.app.cad_doc import build_cad_doc  # noqa: PLC0415
    from rotorcraft.app.figures import FIGURES  # noqa: PLC0415
    from rotorcraft.io.results import read_json  # noqa: PLC0415

    data = read_json(FULL / f"{name}.json")
    build_cad_doc(data, FULL / "renders", FULL / "cad", "engine alternative B")
    for chart in CHARTS:
        FIGURES[chart](data, FULL / "figures" / f"{chart}.png")


def model() -> None:
    """Check the 3D model of the case and render its views."""
    env = os.environ | {
        "TEAM3_GEOMETRY": str(FULL / "team3_geometry.json"),
        "TEAM3_REVIEW": str(FULL / f"{CASE}.json"),
        "TEAM3_RENDERS": str(FULL / "renders"),
    }
    check = subprocess.run(
        ["node", "viz/team3/check_model.mjs"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    logging.info("3D model check, exit code %d\n%s%s", check.returncode, check.stdout, check.stderr)
    subprocess.run(["node", "viz/render/render_blocks.js", *RENDERS], cwd=ROOT, env=env, check=True)


def main() -> None:
    """Draw the matched case and the comparison figures."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("choreographer").setLevel(logging.WARNING)
    PICTURES.mkdir(exist_ok=True)
    with ProcessPoolExecutor(3, get_context("spawn"), max_tasks_per_child=1) as pool:
        old, new = pool.submit(outline, None), pool.submit(outline, CASE)
        pool.submit(geometry, CASE).result()
        model()
        pool.submit(drawings, CASE).result()
        outlines = old.result(), new.result()
    from rotorcraft.app import figures_alternative as fa  # noqa: PLC0415
    from rotorcraft.io.results import read_json  # noqa: PLC0415

    screen = json.loads(ASSET.read_text("utf-8"))["screen"]
    fa.fig_outline(*outlines, FULL / "figures" / "outline.png")
    fa.fig_engine_bay(*outlines, ENVELOPES_M, FULL / "figures" / "engine_bay.png")
    reference = read_json(ROOT / "output" / "review.json")["mgw_kg"]
    fa.fig_screen(screen, reference, FULL / "figures" / "screen.png")
    for name in ("outline", "engine_bay", "screen", *CHARTS):
        shutil.copy(FULL / "figures" / f"{name}.pdf", PICTURES / f"alt_{name}.pdf")
    for name in DRAWINGS:
        shutil.copy(FULL / "cad" / f"{name}.pdf", PICTURES / f"alt_{name}.pdf")
    for name in RENDERS:
        shutil.copy(FULL / "renders" / f"{name}.png", PICTURES / f"alt_{name}.png")
    logging.info("report figures written to %s", PICTURES)


if __name__ == "__main__":
    main()
