"""Assemble the design-review deck from the results, figures and assets."""

import importlib
from pathlib import Path
from typing import Any

from rotorcraft.app.deck_content import equation_registry
from rotorcraft.app.deck_kit import DeckKit
from rotorcraft.app.equations import EquationRenderer

__all__ = ["build_deck"]

_SLIDE_MODULES = (
    "rotorcraft.app.deck_slides_a",
    "rotorcraft.app.deck_slides_b",
    "rotorcraft.app.deck_slides_c",
)


def build_deck(
    data: dict[str, Any], figures: dict[str, Path], assets: Path, template: Path, out: Path
) -> Path:
    """Write the review deck with native equations; return its path."""
    registry = equation_registry(data)
    renderer = EquationRenderer(list(registry.values()), out.parent / "equations")
    kit = DeckKit(template, renderer, registry)
    for name in _SLIDE_MODULES:
        module = importlib.import_module(name)
        for build in (
            module.SLIDES_A
            if name.endswith("_a")
            else module.SLIDES_B
            if name.endswith("_b")
            else module.SLIDES_C
        ):
            build(kit, data, figures, assets)
    return kit.save(out)
