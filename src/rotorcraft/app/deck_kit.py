"""Slide frame and drawing helpers on the ITU course template.

Every content slide uses the template's banner layout (13.333 x 7.5 in, theme
font Calibri): section tab in white on the navy banner, an assertion headline,
the evidence (figure, table, equations), a grey source line and
``TEAM 3 | nn``. Builders give positions in inches and sizes in points.
"""

import re
from collections.abc import Sequence
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from rotorcraft.app.equations import EquationRenderer

__all__ = ["DeckKit"]

NAVY = RGBColor(0x07, 0x29, 0x4E)
GREY = RGBColor(0x52, 0x67, 0x7C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xD9, 0x82, 0x2B)
TEAL = RGBColor(0x1C, 0x7C, 0x8C)
RED = RGBColor(0xB0, 0x3A, 0x2E)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
TINT = RGBColor(0xE8, 0xEE, 0xF4)
HEADER = RGBColor(0x07, 0x29, 0x4E)
FONT = "Calibri"
_NUMERIC = re.compile(r"^[+\-−≈~]?\s?\d[\d,.]*\s?(%|°|kg|kW|m|kN|h)?$")
_CONTENT_LAYOUT, _TITLE_LAYOUT = 4, 0
_TITLE_ONE_LINE = 78  # characters that fit one line at 24 pt Calibri on 11.9 in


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
        """Title layout (ITU logo); the builder adds the cover content."""
        self.count += 1
        return self.prs.slides.add_slide(self.prs.slide_layouts[_TITLE_LAYOUT])

    def slide(self, section: str, title: str, source: str) -> object:
        """Content slide with section tab, headline, source line and page tag."""
        self.count += 1
        s = self.prs.slides.add_slide(self.prs.slide_layouts[_CONTENT_LAYOUT])
        self.text(s, 8.29, 0.57, 4.81, 0.37, [section], 17, WHITE, bold=False, align=PP_ALIGN.RIGHT)
        size = 24 if len(title) <= _TITLE_ONE_LINE else 20  # keep long assertions on one line
        self.text(s, 0.83, 1.18, 11.9, 0.62, [title], size=size)
        self.text(s, 0.83, 6.95, 10.0, 0.3, [source], size=9, color=GREY, bold=False)
        page = f"TEAM 3  |  {self.count:02d}"
        self.text(s, 10.81, 6.93, 1.72, 0.3, [page], size=10, align=PP_ALIGN.RIGHT)
        return s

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
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))  # type: ignore[attr-defined]
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, line in enumerate(lines):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            text, opts = (line, {}) if isinstance(line, str) else line
            para.alignment = align
            para.space_after = Pt(space_after)
            run = para.add_run()
            run.text = text
            f = run.font
            f.name, f.size = FONT, Pt(float(opts.get("size", size)))  # type: ignore[arg-type]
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
        """Insert a picture, aspect ratio kept; width and height together are a box to fit in."""
        pic = slide.shapes.add_picture(  # type: ignore[attr-defined]
            str(path), Inches(x), Inches(y), None if w is None else Inches(w), None
        )
        if h is not None and (w is None or pic.height > Inches(h)):
            pic.width, pic.height = round(pic.width * Inches(h) / pic.height), Inches(h)
        return pic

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
            y += self.eq.add(slide, self.registry[name], x, y, size) + gap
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
            Inches(x),
            Inches(y),
            Inches(sum(widths)),
            Inches(row_h * len(rows)),
        )
        tbl = shape.table
        for j, wd in enumerate(widths):
            tbl.columns[j].width = Inches(wd)
        for i, row in enumerate(rows):
            tbl.rows[i].height = Inches(row_h)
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
        cell.margin_left = cell.margin_right = Inches(0.06)  # type: ignore[attr-defined]
        cell.margin_top = cell.margin_bottom = Inches(0.02)  # type: ignore[attr-defined]
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE  # type: ignore[attr-defined]
        cell.fill.solid()  # type: ignore[attr-defined]
        cell.fill.fore_color.rgb = HEADER if i == 0 else (TINT if tint else WHITE)  # type: ignore[attr-defined]
        para = cell.text_frame.paragraphs[0]  # type: ignore[attr-defined]
        para.alignment = PP_ALIGN.RIGHT if right else PP_ALIGN.LEFT
        run = para.add_run()
        run.text = value
        run.font.name, run.font.size = FONT, Pt(size)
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
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
        )  # type: ignore[attr-defined]
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = NAVY
        shp.line.width = Pt(1)
        tf = shp.text_frame
        tf.margin_left = tf.margin_right = Inches(0.04)
        tf.word_wrap = True
        for k, part in enumerate(label.split("\n")):
            para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            para.alignment = PP_ALIGN.CENTER
            run = para.add_run()
            run.text = part
            run.font.name, run.font.size, run.font.bold = (
                FONT,
                Pt(size if k == 0 else size - 2),
                k == 0,
            )
            run.font.color.rgb = color
        return shp

    def backdrop(
        self, slide: object, x: float, y: float, w: float, h: float, fill: RGBColor = TINT
    ) -> object:
        """Flat panel behind the other shapes (Formulation panel, marker bars)."""
        shp = slide.shapes.add_shape(  # type: ignore[attr-defined]
            MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
        )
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
            MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
        )  # type: ignore[attr-defined]
        line.line.color.rgb = color
        line.line.width = Pt(1.5)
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
