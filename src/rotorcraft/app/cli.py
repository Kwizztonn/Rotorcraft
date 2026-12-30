"""Command-line entry: ``python -m rotorcraft.app.cli STEP`` (``--help`` lists the steps).

``review`` runs the calculations (about four minutes) and writes
``output/review.json``; ``figures`` and ``deck`` rebuild the PNG figures and
the PowerPoint deck from that file; ``team`` re-frames that deck on the team
template (``templates/team_base.pptx``); ``geometry`` writes
``output/team3_geometry.json`` for ``node viz/render/render_blocks.js`` and, from it,
``viz/team3/team3_data.json`` for the interactive page ``viz/team3/index.html``; ``cad`` writes the
CAD hand-over document, its figures and CSV tables to ``output/cad``; ``report`` typesets the
two course reports (``docs/reports``) with the figures of the earlier steps to ``output/reports``.
"""

import argparse
import logging
from pathlib import Path

from rotorcraft.app.cad_deck import build_cad_deck
from rotorcraft.app.cad_doc import build_cad_doc
from rotorcraft.app.deck import ORDER, build_deck
from rotorcraft.app.figures import build_figures
from rotorcraft.app.geometry_export import write_geometry
from rotorcraft.app.page_data import write_page_data
from rotorcraft.app.report import build_reports
from rotorcraft.app.team_deck import BaseGroup, build_team_deck
from rotorcraft.core.review import run_review
from rotorcraft.io.results import read_json, write_json

__all__ = ["main"]

_ROOT = Path(__file__).resolve().parents[3]
LOG = logging.getLogger("rotorcraft")
_CAD_DECK = "Team3_CAD_Dimensions_Rev4.0.pptx"


def main(argv: list[str] | None = None) -> None:
    """Parse arguments and run the requested steps."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "step", choices=("review", "figures", "geometry", "cad", "report", "deck", "team", "all")
    )
    parser.add_argument("--out", type=Path, default=_ROOT / "output", help="output folder")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("choreographer").setLevel(logging.WARNING)  # Kaleido browser chatter
    results = args.out / "review.json"
    if args.step in ("review", "all"):
        LOG.info("Running the review calculations (about four minutes)")
        write_json(run_review(), results)
    data = read_json(results)
    for name in ("stabiliser_study", "input_audit"):
        data[name] = read_json(_ROOT / "assets" / f"{name}.json")
    if args.step in ("geometry", "all"):
        geometry = write_geometry(data, args.out / "team3_geometry.json")
        LOG.info("Geometry written to %s", geometry)
        page = _ROOT / "viz" / "team3" / "team3_data.json"
        LOG.info("Page data written to %s", write_page_data(data, read_json(geometry), page))
    if args.step in ("cad", "all"):
        cad = args.out / "cad"
        LOG.info(
            "CAD document written to %s", build_cad_doc(data, _ROOT / "assets" / "renders", cad)
        )
        LOG.info(
            "CAD deck written to %s",
            build_cad_deck(data, cad, _ROOT / "templates" / "itu_template.pptx", cad / _CAD_DECK),
        )
    figures = (
        build_figures(data, args.out / "figures") if args.step in ("figures", "deck", "all") else {}
    )
    if args.step in ("report", "all"):
        assets = _ROOT / "assets"
        pictures = [
            args.out / "figures",
            args.out / "cad",
            assets / "renders",
            assets / "engine_alternative",
            assets / "design_b",
        ]
        docs = _ROOT / "docs"
        LOG.info(
            "Reports written to %s",
            build_reports(
                docs / "reports", docs / "references.bib", pictures, args.out / "reports"
            ),
        )
    if args.step in ("deck", "all"):
        deck = build_deck(
            data,
            figures,
            _ROOT / "assets",
            _ROOT / "templates" / "itu_template.pptx",
            args.out / "Team3_Design_Review_Rev3.pptx",
        )
        LOG.info("Deck written to %s", deck)
    if args.step in ("team", "all"):
        names = [f.__name__ for f in ORDER]
        team = build_team_deck(
            args.out / "Team3_Design_Review_Rev3.pptx",
            _ROOT / "templates" / "team_base.pptx",
            args.out / "Team3_Ara_Sunum_Rev3.9.pptx",
            groups=(
                BaseGroup(names.index("h02_ditching") + 1, (2, 3, 4, 5)),  # team systems slides
                BaseGroup(names.index("s31_summary") + 1, tuple(range(6, 20)), "08."),  # CAD
                BaseGroup(len(names) + 1, tuple(range(20, 28)), "B8."),  # structures backup
            ),
            data=read_json(args.out / "review.json"),
            cabin_figure=args.out / "figures" / "cabin_section.png",
            agenda=(
                "CAD model and integration",
                "How does the Creo CAD model show the Rev3.9 layout?",
            ),
        )
        LOG.info("Team deck written to %s", team)


if __name__ == "__main__":
    main()
