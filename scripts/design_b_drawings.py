"""Figures, CAD tables and 3D views of Design B for its three reports (ADR 0036, ADR 0037).

Run after ``scripts/design_b.py``: ``python scripts/design_b_drawings.py`` (about three minutes;
needs Node with Playwright). It draws the pictures of the reports with the constants and the
results of Design B to ``output/design_b/{figures,cad,renders}``
(not versioned), checks the 3D model (``viz/team3/check_model.mjs``) and copies the pictures of the
reports to ``assets/design_b`` with the prefix ``b_``.
"""

import json
import logging
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from typing import Any

from design_b import FULL, ROOT, set_constants

PICTURES = ROOT / "assets" / "design_b"
RENDERS = (
    "team3_exterior",
    "team3_aft",
    "team3_top",
    "team3_cutaway",
    "team3_blade",
    "team3_fuel",
    "team3_hydraulic",
    "team3_controls",
    "team3_cockpit",
    "team3_gear_down",
    "team3_gear_up",
    "team3_ditching",
)
FIGURES_USED = (
    "body_flow",
    "break_even",
    "cabin_section",
    "cg",
    "clearance",
    "dimensions",
    "ditching",
    "door_surround",
    "engine_options",
    "hover",
    "hover_validation",
    "hydraulics",
    "landing",
    "layout",
    "mass_zones",
    "mission",
    "mu_sweep",
    "oei_static",
    "point",
    "power_curve",
    "power_speeds",
    "radius_payload",
    "seating_m2",
    "specific_range",
    "speed_altitude",
    "stall",
    "structure",
    "takeoff",
    "tip_speed_space",
    "wat",
)
SHEETS_USED = (
    "cad_blade",
    "cad_body_plan",
    "cad_cabin",
    "cad_plan",
    "cad_side",
    "cad_sponson",
    "cad_tail",
)
MODEL_REVIEW = FULL / "model_review.json"  # results without the wrapper of review.json
ENGINE_LABEL = "2 × RTM322-01/9A turboshaft"


def results() -> dict[str, Any]:
    """Results of Design B in the form that the figure and CAD builders read."""
    data: dict[str, Any] = json.loads((FULL / "review.json").read_text("utf-8"))["data"]
    for name in ("stabiliser_study", "input_audit"):
        data[name] = json.loads((FULL / f"{name}.json").read_text("utf-8"))["data"]
    return data


def geometry() -> None:
    """Geometry file for the 3D model; call it only in a fresh process."""
    set_constants()
    from rotorcraft.app.geometry_export import write_geometry  # noqa: PLC0415

    data, path = results(), FULL / "team3_geometry.json"
    write_geometry(data, path)
    MODEL_REVIEW.write_text(json.dumps(data), encoding="utf-8")
    label = {"engine_label": ENGINE_LABEL}
    path.write_text(json.dumps(json.loads(path.read_text("utf-8")) | label), encoding="utf-8")


def figures() -> None:
    """Figures of the report, for Design B; call it only in a fresh process."""
    set_constants()
    from rotorcraft.app.figures import FIGURES  # noqa: PLC0415
    from rotorcraft.app.plotstyle import setup  # noqa: PLC0415

    setup()
    data = results()
    for name in FIGURES_USED:
        FIGURES[name](data, FULL / "figures" / f"{name}.png")


def cad() -> None:
    """CAD package; needs the renders; call it only in a fresh process."""
    set_constants()
    from rotorcraft.app.cad_doc import build_cad_doc  # noqa: PLC0415

    build_cad_doc(results(), FULL / "renders", FULL / "cad", "Design B")


def model() -> None:
    """Check the 3D model of Design B and render its views."""
    env = os.environ | {
        "TEAM3_GEOMETRY": str(FULL / "team3_geometry.json"),
        "TEAM3_REVIEW": str(MODEL_REVIEW),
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
    """Draw Design B and copy the pictures of its report."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("choreographer").setLevel(logging.WARNING)
    PICTURES.mkdir(exist_ok=True)
    with ProcessPoolExecutor(2, get_context("spawn"), max_tasks_per_child=1) as pool:
        charts = pool.submit(figures)
        pool.submit(geometry).result()
        model()
        pool.submit(cad).result()
        charts.result()
    for folder, names, suffix in (
        ("figures", FIGURES_USED, "pdf"),
        ("cad", SHEETS_USED, "pdf"),
        ("renders", RENDERS, "png"),
    ):
        for name in names:
            shutil.copy(FULL / folder / f"{name}.{suffix}", PICTURES / f"b_{name}.{suffix}")
    logging.info("report pictures written to %s", PICTURES)


if __name__ == "__main__":
    main()
