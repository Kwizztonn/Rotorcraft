"""Slide frame and drawing helpers in the Team 3 progress-deck style.

The template is the team's latest deck (Last.pptx, 10 x 5.625 in, Calibri):
assertion title in navy, a slate subtitle line, the evidence, a grey source
line and the page number. Slide builders keep their coordinates on a
13.333 x 7.5 in design grid; the kit scales positions and font sizes by 0.75
(the ratio between the two canvases, which is also the ratio of the two
decks' type sizes) and lifts the content by 0.3 in of the design grid.
"""

import re
from collections.abc import Sequence
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from rotorcraft.app.equations import EquationRenderer

__all__ = ["DeckKit"]

NAVY = RGBColor(0x10, 0x2B, 0x3D)
SLATE = RGBColor(0x4A, 0x5E, 0x70)
GREY = RGBColor(0x66, 0x7D, 0x8F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xB5, 0x52, 0x3B)
TEAL = RGBColor(0x00, 0x76, 0x6E)
RED = RGBColor(0xB0, 0x3A, 0x2E)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
TINT = RGBColor(0xEE, 0xF3, 0xF6)
HEADER = RGBColor(0x10, 0x2B, 0x3D)
COVER = RGBColor(0x0F, 0x22, 0x33)
TEAL_LIGHT = RGBColor(0x4C, 0xD0, 0xC1)
MIST = RGBColor(0xC5, 0xD5, 0xDF)
FONT = "Calibri"
SCALE = 0.75  # design grid (13.333 in) -> Last.pptx canvas (10 in)
_LIFT = 0.3  # design-grid inches the content moves up under the new title block
_NUMERIC = re.compile(r"^[+\-−≈~]?\s?\d[\d,.]*\s?(%|°|kg|kW|m|kN|h)?$")
_BLANK_LAYOUT = 10
_TITLE_ONE_LINE = 72  # characters that fit one line at 20.25 pt on 9.1 in


def _len(v: float) -> Emu:
    return Inches(v * SCALE)


def _ypos(v: float) -> Emu:
    return Inches((v - _LIFT) * SCALE)


def _pt(v: float) -> Pt:
    return Pt(v * SCALE)


class DeckKit:
    """Thin wrapper around python-pptx for the review deck."""

    def __init__(
        self, template: Path, equations: EquationRenderer, registry: dict[str, str]
    ) -> None:
        self.prs = Presentation(str(template))
        self.eq = equations
        self.registry = registry
        self.count = 0

    # ----- frames -------------------------------------------------------
    def title_slide(self) -> object:
        """Blank slide on the cover colour (the builder adds the cover content)."""
        self.count += 1
        s = self.prs.slides.add_slide(self.prs.slide_masters[0].slide_layouts[_BLANK_LAYOUT])
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = COVER
        return s

    def slide(self, section: str, title: str, source: str) -> object:
        """Content slide: assertion title, section line, source line and page number."""
        self.count += 1
        s = self.prs.slides.add_slide(self.prs.slide_masters[0].slide_layouts[_BLANK_LAYOUT])
        size = 20.25 if len(title) <= _TITLE_ONE_LINE else 17.0  # keep long assertions on one line
        self._frame_text(s, 0.45, 0.20, 9.10, 0.52, title, size, NAVY, bold=True)
        self._frame_text(s, 0.45, 0.72, 9.10, 0.26, section, 11.25, SLATE)
        self._frame_text(s, 0.45, 5.31, 8.25, 0.19, source, 6.75, GREY)
        self._frame_text(s, 9.17, 5.31, 0.38, 0.19, str(self.count), 7.5, GREY, PP_ALIGN.RIGHT)
        return s

    @staticmethod
    def _frame_text(
        slide: object,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        size: float,
        color: RGBColor,
        align: PP_ALIGN = PP_ALIGN.LEFT,
        bold: bool = False,
    ) -> None:
        """Frame text in canvas inches and points (not scaled)."""
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))  # type: ignore[attr-defined]
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        para = tf.paragraphs[0]
        para.alignment = align
        run = para.add_run()
        run.text = text
        run.font.name, run.font.size, run.font.bold = FONT, Pt(size), bold
        run.font.color.rgb = color

    # ----- content ------------------------------------------------------
    def text(
        self,
        slide: object,
        x: float,
        y: float,
        w: float,
        h: float,
        lines: Sequence[str | tuple[str, dict[str, object]]],
        size: float = 15,
        color: RGBColor = NAVY,
        bold: bool = True,
        align: PP_ALIGN = PP_ALIGN.LEFT,
        space_after: float = 5,
    ) -> object:
        """Text box with one paragraph per line; a tuple line carries run overrides."""
        box = slide.shapes.add_textbox(_len(x), _ypos(y), _len(w), _len(h))  # type: ignore[attr-defined]
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, line in enumerate(lines):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            text, opts = (line, {}) if isinstance(line, str) else line
            para.alignment = align
            para.space_after = _pt(space_after)
            run = para.add_run()
            run.text = text
            f = run.font
            f.name, f.size = FONT, _pt(float(opts.get("size", size)))  # type: ignore[arg-type]
            f.bold = bool(opts.get("bold", bold))
            f.italic = bool(opts.get("italic", False))
            f.color.rgb = opts.get("color", color)  # type: ignore[assignment]
        return box

    def bullets(
        self,
        slide: object,
        x: float,
        y: float,
        w: float,
        h: float,
        items: Sequence[str],
        size: float = 14,
    ) -> object:
        """Plain list with an en-dash marker (left aligned, regular weight)."""
        return self.text(
            slide, x, y, w, h, [f"–  {t}" for t in items], size=size, bold=False, space_after=6
        )

    def picture(
        self,
        slide: object,
        path: Path,
        x: float,
        y: float,
        w: float | None = None,
        h: float | None = None,
    ) -> object:
        """Insert a picture; give width or height to keep the aspect ratio."""
        return slide.shapes.add_picture(  # type: ignore[attr-defined]
            str(path),
            _len(x),
            _ypos(y),
            None if w is None else _len(w),
            None if h is None else _len(h),
        )

    def equations(
        self,
        slide: object,
        x: float,
        y: float,
        items: Sequence[str],
        gap: float = 0.14,
        size: float = 16,
    ) -> float:
        """Stack native equations (registry names) from (x, y); return the y below the last one."""
        for name in items:
            h = self.eq.add(
                slide, self.registry[name], x * SCALE, (y - _LIFT) * SCALE, size * SCALE
            )
            y += h / SCALE + gap
        return y

    def table(
        self,
        slide: object,
        x: float,
        y: float,
        widths: Sequence[float],
        rows: Sequence[Sequence[str]],
        size: float = 11,
        row_h: float = 0.3,
        bold_rows: Sequence[int] = (),
        tint_rows: Sequence[int] = (),
        right_cols: Sequence[int] | None = None,
    ) -> object:
        """Table with a navy header row; numbers (or ``right_cols``) right-aligned."""
        shape = slide.shapes.add_table(  # type: ignore[attr-defined]
            len(rows),
            len(widths),
            _len(x),
            _ypos(y),
            _len(sum(widths)),
            _len(row_h * len(rows)),
        )
        tbl = shape.table
        for j, wd in enumerate(widths):
            tbl.columns[j].width = _len(wd)
        for i, row in enumerate(rows):
            tbl.rows[i].height = _len(row_h)
            for j, value in enumerate(row):
                right = (
                    (j in right_cols)
                    if right_cols is not None
                    else (i > 0 and j > 0 and _NUMERIC.match(value) is not None)
                )
                self._cell(tbl.cell(i, j), value, i, right, size, i in bold_rows, i in tint_rows)
        return shape

    def _cell(
        self, cell: object, value: str, i: int, right: bool, size: float, bold: bool, tint: bool
    ) -> None:
        cell.margin_left = cell.margin_right = _len(0.06)  # type: ignore[attr-defined]
        cell.margin_top = cell.margin_bottom = _len(0.02)  # type: ignore[attr-defined]
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE  # type: ignore[attr-defined]
        cell.fill.solid()  # type: ignore[attr-defined]
        cell.fill.fore_color.rgb = HEADER if i == 0 else (TINT if tint else WHITE)  # type: ignore[attr-defined]
        para = cell.text_frame.paragraphs[0]  # type: ignore[attr-defined]
        para.alignment = PP_ALIGN.RIGHT if right else PP_ALIGN.LEFT
        run = para.add_run()
        run.text = value
        run.font.name, run.font.size = FONT, _pt(size)
        run.font.bold = i == 0 or bold
        run.font.color.rgb = WHITE if i == 0 else NAVY

    def box(
        self,
        slide: object,
        x: float,
        y: float,
        w: float,
        h: float,
        label: str,
        fill: RGBColor = TINT,
        color: RGBColor = NAVY,
        size: float = 12,
    ) -> object:
        """Draw a rounded box with a centred label (diagram element)."""
        shp = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, _len(x), _ypos(y), _len(w), _len(h)
        )  # type: ignore[attr-defined]
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = NAVY
        shp.line.width = Pt(0.75)
        tf = shp.text_frame
        tf.margin_left = tf.margin_right = _len(0.04)
        tf.word_wrap = True
        for k, part in enumerate(label.split("\n")):
            para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            para.alignment = PP_ALIGN.CENTER
            run = para.add_run()
            run.text = part
            run.font.name, run.font.size, run.font.bold = (
                FONT,
                _pt(size if k == 0 else size - 2),
                k == 0,
            )
            run.font.color.rgb = color
        return shp

    def backdrop(
        self, slide: object, x: float, y: float, w: float, h: float, fill: RGBColor = TINT
    ) -> object:
        """Flat panel behind the other shapes (Formulation panel, marker bars)."""
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, _len(x), _ypos(y), _len(w), _len(h))  # type: ignore[attr-defined]
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.fill.background()
        tree = slide.shapes._spTree  # type: ignore[attr-defined]
        tree.remove(shp._element)
        tree.insert(2, shp._element)
        return shp

    def arrow(
        self, slide: object, x1: float, y1: float, x2: float, y2: float, color: RGBColor = GREY
    ) -> object:
        """Straight connector with an arrow head."""
        line = slide.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT, _len(x1), _ypos(y1), _len(x2), _ypos(y2)
        )  # type: ignore[attr-defined]
        line.line.color.rgb = color
        line.line.width = Pt(1.1)
        tail = line.line._get_or_add_ln()
        tail.append(
            tail.makeelement(
                "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd",
                {"type": "triangle"},
            )
        )
        return line

    def stat(
        self, slide: object, x: float, y: float, value: str, label: str, color: RGBColor = NAVY
    ) -> None:
        """Large number with a small label below (stat callout)."""
        self.text(slide, x, y, 2.9, 0.55, [value], size=26, color=color)
        self.text(slide, x, y + 0.55, 2.9, 0.5, [label], size=12, color=GREY, bold=False)

    @staticmethod
    def notes(slide: object, text: str) -> None:
        """Speaker notes (EN + TR)."""
        slide.notes_slide.notes_text_frame.text = text  # type: ignore[attr-defined]

    def save(self, path: Path) -> Path:
        """Write the deck."""
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(path))
        return path
