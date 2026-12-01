"""Labelled exploded view: the team render with its mass labels redrawn from the AFDD groups.

The nine white label boxes of ``assets/render_exploded.png`` are blanked and
refilled with the current group masses, so the picture follows the design.
"""

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from rotorcraft.app.plotstyle import NAVY
from rotorcraft.common.constants import MR_RADIUS_M, TAIL_DIAMETER_M

__all__ = ["fig_exploded"]

_ASSETS = Path(__file__).resolve().parents[3] / "assets"


def _fit_font(draw: ImageDraw.ImageDraw, lines: list[str], width: int) -> ImageFont.FreeTypeFont:
    for size in range(30, 14, -1):
        font = ImageFont.truetype(_FONT, size)
        if all(draw.textlength(line, font=font) <= width for line in lines):
            return font
    return ImageFont.truetype(_FONT, 14)


_FONT = "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf"
# Interior of the nine label boxes of the team render (x, y, w, h in pixels), top to bottom
_BOXES = (
    (1160, 21, 394, 75),
    (48, 139, 234, 76),
    (1081, 238, 350, 76),
    (521, 263, 349, 75),
    (1081, 327, 402, 75),
    (40, 371, 242, 76),
    (362, 460, 187, 76),
    (1140, 460, 392, 76),
    (1278, 712, 246, 76),
)


def fig_exploded(data: dict[str, Any], path: Path) -> Path:
    """Team exploded render with its mass labels redrawn from the current AFDD groups."""
    g = {row["name"].split(",")[0].split(" ")[0]: row["mass_kg"] for row in data["mass"]["groups"]}
    rotor_d, tail = 2.0 * MR_RADIUS_M, TAIL_DIAMETER_M
    texts = (
        [
            f"Main rotor: 6 blades, Ø{rotor_d:.2f} m",
            f"blades + hub + tip masses: {g['Main']:,.0f} kg",
        ],
        ["Fin and horizontal", "stabiliser (fuselage group)"],
        ["Rotor head and swashplate", "(in the rotor group)"],
        ["2 x CT7-8A6, installation", f"and cowling: {g['Two']:,.0f} kg"],
        ["MGB, mast, tail gearboxes,", f"shafts, brake: {g['MGB']:,.0f} kg"],
        [f"Tail rotor Ø{tail:.2f} m,", f"4 blades: {g['Tail']:,.0f} kg"],
        ["Tail boom and", "tail drive shaft"],
        ["Fuselage, cabin, sponsons,", f"tail and fin: {g['Fuselage']:,.0f} kg"],
        ["Retractable", f"wheeled gear: {g['Wheeled']:,.0f} kg"],
    )
    im = Image.open(_ASSETS / "render_exploded.png").convert("RGB")
    draw = ImageDraw.Draw(im)
    for (x, y, w, h), lines in zip(_BOXES, texts, strict=True):
        draw.rectangle((x, y, x + w - 1, y + h - 1), fill="white")
        font = _fit_font(draw, lines, w - 16)
        for k, line in enumerate(lines):
            draw.text((x + 8, y + 6 + k * (h - 12) / 2), line, fill=NAVY, font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path
