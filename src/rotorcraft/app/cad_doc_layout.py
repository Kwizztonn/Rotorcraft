"""Word layout of the CAD hand-over document: A4 pages, tables, figures, captions and footer.

Drawings are placed at the size they were drawn (their PNG resolution), so the scale in a caption
is true on paper and the labels keep their point size.
"""

from collections.abc import Sequence
from pathlib import Path

from docx import Document
from docx.document import Document as DocumentType
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.xmlchemy import BaseOxmlElement
from docx.section import Section
from docx.shape import InlineShape
from docx.shared import Mm, Pt, RGBColor
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

__all__ = [
    "add_figure",
    "add_table",
    "bullets",
    "drawing_page",
    "lead",
    "new_document",
    "start_page",
]

Column = tuple[str, float, str]  # header, width in mm, "l" (text) or "r" (numbers)

_FONT = "Calibri"
_NAVY = RGBColor(0x07, 0x29, 0x4E)
_HEAD_FILL, _RULE = "E3E9EF", "B8C4D0"
_BODY_PT, _TABLE_PT, _CAPTION_PT, _FOOTER_PT = 11.0, 10.0, 10.0, 9.0
_A4_MM = (210.0, 297.0)
_PORTRAIT_MM = {"left": 20.0, "right": 20.0, "top": 20.0, "bottom": 18.0, "footer": 9.0}
# a landscape page is one drawing: narrow margins keep it at the scale of its caption
_LANDSCAPE_MM = {"left": 17.0, "right": 17.0, "top": 12.0, "bottom": 13.0, "footer": 6.0}
_CAPTION_LINE_MM = 9.0  # caption of one line with its spacing
_ALIGN = {"l": WD_ALIGN_PARAGRAPH.LEFT, "r": WD_ALIGN_PARAGRAPH.RIGHT}


def _element(tag: str, **attributes: str) -> BaseOxmlElement:
    """WordprocessingML element ``w:tag`` with ``w:`` attributes."""
    node = OxmlElement(f"w:{tag}")
    for key, value in attributes.items():
        node.set(qn(f"w:{key}"), value)
    return node


def _page_setup(section: Section, landscape: bool) -> None:
    short, long = _A4_MM
    section.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    section.page_width = Mm(long if landscape else short)
    section.page_height = Mm(short if landscape else long)
    margins = _LANDSCAPE_MM if landscape else _PORTRAIT_MM
    section.left_margin, section.right_margin = Mm(margins["left"]), Mm(margins["right"])
    section.top_margin, section.bottom_margin = Mm(margins["top"]), Mm(margins["bottom"])
    section.footer_distance = Mm(margins["footer"])


def _footer(section: Section, text: str) -> None:
    par = section.footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run(f"{text}  |  Page ")
    for field, after in (("PAGE", " of "), ("NUMPAGES", "")):
        node = _element("fldSimple", instr=field)
        run = _element("r")
        run.append(_element("t"))
        run[-1].text = "1"  # Word and LibreOffice replace it with the page number
        node.append(run)
        par._p.append(node)
        par.add_run(after)
    for run in par.runs:
        run.font.size = Pt(_FOOTER_PT)


def new_document(title: str, footer: str) -> DocumentType:
    """Empty A4 portrait document with the styles, the properties and the footer of the report."""
    doc = Document()
    for name, size in (("Normal", _BODY_PT), ("Title", 24.0), ("Heading 1", 16.0),
                       ("Heading 2", 13.0), ("Footer", _FOOTER_PT)):  # fmt: skip
        style = doc.styles[name]
        fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        fonts.attrib.clear()  # drop the theme fonts, which would win over the name
        style.font.name, style.font.size = _FONT, Pt(size)
        if name not in ("Normal", "Footer"):
            style.font.color.rgb = _NAVY
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)
    doc.core_properties.title, doc.core_properties.author = title, "Team 3"
    doc.core_properties.comments = ""
    # the python-docx template omits the zoom percentage that the OOXML schema requires
    doc.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")
    _page_setup(doc.sections[0], landscape=False)
    _footer(doc.sections[0], footer)
    return doc


def start_page(doc: DocumentType, landscape: bool) -> None:
    """Start a new A4 page; the footer carries over from the first section."""
    _page_setup(doc.add_section(WD_SECTION.NEW_PAGE), landscape)


def _caption(doc: DocumentType, text: str) -> Paragraph:
    """Caption line with its number ('Table 3.') in bold."""
    label, _, rest = text.partition(". ")
    par = doc.add_paragraph()
    par.add_run(f"{label}. ").bold = True
    par.add_run(rest)
    for run in par.runs:
        run.font.size, run.font.color.rgb = Pt(_CAPTION_PT), _NAVY
    return par


def _fill_cell(cell: _Cell, text: str, align: str, width_mm: float) -> Paragraph:
    cell.width = Mm(width_mm)
    par = cell.paragraphs[0]
    par.alignment = _ALIGN[align]
    par.paragraph_format.space_before = par.paragraph_format.space_after = Pt(1.5)
    par.add_run(text).font.size = Pt(_TABLE_PT)
    return par


def _borders(table: Table) -> None:
    """Horizontal rules only, navy at the top and bottom."""
    borders = _element("tblBorders")
    for side, size, color in (("top", "8", str(_NAVY)), ("bottom", "8", str(_NAVY)),
                              ("insideH", "4", _RULE)):  # fmt: skip
        borders.append(_element(side, val="single", sz=size, space="0", color=color))
    layout = table._tbl.tblPr.find(qn("w:tblLayout"))
    layout.addprevious(borders)  # the schema fixes the order of the table properties


def add_table(
    doc: DocumentType, caption: str, columns: Sequence[Column], rows: Sequence[Sequence[str]]
) -> Table:
    """Caption and table that stay on one page; the header repeats if a table is longer."""
    head = _caption(doc, caption)
    head.paragraph_format.space_before, head.paragraph_format.space_after = Pt(8), Pt(3)
    head.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1 + len(rows), cols=len(columns))
    table.autofit = False
    _borders(table)
    lines = [[name for name, _, _ in columns], *rows]
    for i, (row, texts) in enumerate(zip(table.rows, lines, strict=True)):
        row._tr.get_or_add_trPr().append(_element("cantSplit"))
        for cell, text, (_, width, align) in zip(row.cells, texts, columns, strict=True):
            par = _fill_cell(cell, text, align, width)
            par.paragraph_format.keep_with_next = i < len(rows)
            if i == 0:
                par.runs[0].bold, par.runs[0].font.color.rgb = True, _NAVY
                cell._tc.get_or_add_tcPr().append(
                    _element("shd", val="clear", color="auto", fill=_HEAD_FILL)
                )
    table.rows[0]._tr.get_or_add_trPr().append(_element("tblHeader"))
    for column, (_, width, _) in zip(table.columns, columns, strict=True):
        column.width = Mm(width)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(8)
    return table


def add_figure(
    doc: DocumentType, path: Path, caption: str, width_mm: float | None = None
) -> InlineShape:
    """Centred picture with its caption below; without ``width_mm`` it keeps its drawn size."""
    shape = doc.add_picture(str(path), width=None if width_mm is None else Mm(width_mm))
    shape._inline.docPr.set("descr", caption)  # alternative text
    picture = doc.paragraphs[-1]
    picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
    picture.paragraph_format.keep_with_next = True
    picture.paragraph_format.space_after = Pt(2)
    _caption(doc, caption).alignment = WD_ALIGN_PARAGRAPH.CENTER
    return shape


def drawing_page(doc: DocumentType, path: Path, caption: str) -> None:
    """Landscape page with one drawing, centred in height."""
    start_page(doc, landscape=True)
    height_mm = add_figure(doc, path, caption).height.mm + _CAPTION_LINE_MM
    free_mm = _A4_MM[0] - _LANDSCAPE_MM["top"] - _LANDSCAPE_MM["bottom"] - height_mm
    doc.paragraphs[-2].paragraph_format.space_before = Mm(max(0.0, 0.5 * free_mm))


def lead(doc: DocumentType, text: str) -> None:
    """Paragraph that stays on the page of the table or figure after it."""
    doc.add_paragraph(text).paragraph_format.keep_with_next = True


def bullets(doc: DocumentType, texts: Sequence[str]) -> None:
    """Bullet list."""
    for text in texts:
        doc.add_paragraph(text, style="List Bullet").paragraph_format.space_after = Pt(2)
