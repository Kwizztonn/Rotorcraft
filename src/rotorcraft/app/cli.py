"""Command-line entry: ``python -m rotorcraft.app.cli {review,figures,deck,all}``.

``review`` runs the calculations (about four minutes) and writes
``output/review.json``; ``figures`` and ``deck`` rebuild the PNG figures and
the PowerPoint deck from that file.
"""

import argparse
import logging
from pathlib import Path

from rotorcraft.app.deck import build_deck
from rotorcraft.app.figures import build_figures
from rotorcraft.core.review import run_review
from rotorcraft.io.results import read_json, write_json

__all__ = ["main"]

_ROOT = Path(__file__).resolve().parents[3]
LOG = logging.getLogger("rotorcraft")


def main(argv: list[str] | None = None) -> None:
    """Parse arguments and run the requested steps."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("review", "figures", "deck", "all"))
    parser.add_argument("--out", type=Path, default=_ROOT / "output", help="output folder")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("choreographer").setLevel(logging.WARNING)  # Kaleido browser chatter
    results = args.out / "review.json"
    if args.step in ("review", "all"):
        LOG.info("Running the review calculations (about four minutes)")
        write_json(run_review(), results)
    data = read_json(results)
    figures = (
        build_figures(data, args.out / "figures") if args.step in ("figures", "deck", "all") else {}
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


if __name__ == "__main__":
    main()
