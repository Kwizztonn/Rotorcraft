"""Team deck in the review format: our slides re-framed on the team's template (ADR 0015).

The team presentation keeps its own frame (serif section header, bullet subtitle, page
number bottom right) and its team-only slides from ``templates/team_base.pptx``. Every
other slide is copied from the review deck: the review frame (section tab, headline,
page tag) is replaced by the team header, the content shapes move by a fixed offset into
the team content area, and pictures are re-linked into the new slide part. Units: inches.
"""

import copy
from collections.abc import Sequence
from io import BytesIO
from pathlib import Path
from typing import Any, NamedTuple

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Emu, Inches, Pt

from rotorcraft.app.team_edits import PLACEHOLDER_PREFIXES, base_edits, base_notes
from rotorcraft.common.constants import FUEL_DENSITY_KG_L, FUEL_LATERAL_ARM_M, FUEL_X_M

__all__ = ["BaseGroup", "build_team_deck"]

_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_LAYOUT = "İki İçerik"  # team content layout
_DX, _DY = -0.30, -0.40  # review content area (0.83, 1.9) to team area (0.53, 1.5)
# Review frame text boxes, (x, y) in inches: section tab, headline, source line, page tag.
_SECTION, _HEADLINE, _SOURCE, _PAGE = (8.29, 0.57), (0.83, 1.18), (0.83, 6.95), (10.81, 6.93)
_FRAME_XY = (_SECTION, _HEADLINE, _PAGE)
_SHAPE_TAGS = ("}sp", "}pic", "}graphicFrame", "}grpSp", "}cxnSp", "}AlternateContent")


def _at(shape: object, xy: tuple[float, float]) -> bool:
    left, top = shape.left, shape.top  # type: ignore[attr-defined]
    return (
        left is not None
        and abs(Emu(left).inches - xy[0]) < 0.01
        and abs(Emu(top).inches - xy[1]) < 0.01
    )


def _text(slide: object, x: float, y: float, w: float, text: str, size: float, font: str) -> None:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.3))  # type: ignore[attr-defined]
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    run = tf.paragraphs[0].add_run()
    run.text = text
    run.font.size, run.font.bold, run.font.name = Pt(size), True, font


def _shift(el: etree._Element) -> None:
    """Move one top-level shape (or both branches of an AlternateContent) by (_DX, _DY)."""
    if el.tag.endswith("AlternateContent"):
        for branch in el:
            for shape in branch:
                _shift(shape)
        return
    for path in (
        f"{_P}spPr/{_A}xfrm/{_A}off",
        f"{_P}xfrm/{_A}off",
        f"{_P}grpSpPr/{_A}xfrm/{_A}off",
    ):
        off = el.find(path)
        if off is not None:
            off.set("x", str(int(off.get("x")) + Inches(_DX)))
            off.set("y", str(int(off.get("y")) + Inches(_DY)))
            return


def _relink(el: etree._Element, src: object, dst: object) -> None:
    """Point every picture reference in ``el`` at an image part of the destination slide."""
    for node in el.iter():
        for attr, rid in list(node.attrib.items()):
            if not attr.startswith(_R):
                continue
            rel = src.part.rels[rid]  # type: ignore[attr-defined]
            if rel.reltype != RT.IMAGE:
                raise ValueError(f"unsupported relationship {rel.reltype} in a copied shape")
            _, new = dst.part.get_or_add_image_part(BytesIO(rel.target_part.blob))  # type: ignore[attr-defined]
            node.set(attr, new)


def _renumber(slide: object) -> None:
    for i, c_nv in enumerate(slide.shapes._spTree.iter(f"{_P}cNvPr"), start=2):  # type: ignore[attr-defined]
        c_nv.set("id", str(i))


def _convert(team: object, src: object) -> object:
    """Add one review slide to the team deck in the team frame; return the new slide."""
    layout = next(lay for lay in team.slide_layouts if lay.name == _LAYOUT)  # type: ignore[attr-defined]
    dst = team.slides.add_slide(layout)  # type: ignore[attr-defined]
    for ph in list(dst.placeholders):
        ph._element.getparent().remove(ph._element)
    shapes = list(src.shapes)  # type: ignore[attr-defined]
    section = next(sh for sh in shapes if _at(sh, _SECTION)).text_frame.text
    headline = next(sh for sh in shapes if _at(sh, _HEADLINE)).text_frame.text
    _text(dst, 0.53, 0.23, 9.8, section, 26, "Times New Roman")
    _text(dst, 0.53, 0.89, 10.2, f"•  {headline}", 15, "Calibri")
    frame = {sh._element for sh in shapes if any(_at(sh, xy) for xy in _FRAME_XY)}
    source = next(sh._element for sh in shapes if _at(sh, _SOURCE))
    tree = dst.shapes._spTree
    # spTree children, not src.shapes: python-pptx skips mc:AlternateContent (OMML equations).
    for child in src.shapes._spTree.iterchildren():  # type: ignore[attr-defined]
        if child in frame or not child.tag.endswith(_SHAPE_TAGS):
            continue
        el = copy.deepcopy(child)
        _relink(el, src, dst)
        if child is source:
            el.find(f"{_P}spPr/{_A}xfrm/{_A}off").set("y", str(Inches(6.86)))
            el.find(f"{_P}spPr/{_A}xfrm/{_A}off").set("x", str(Inches(0.53)))
        else:
            _shift(el)
        tree.append(el)
    _renumber(dst)
    dst.notes_slide.notes_text_frame.text = src.notes_slide.notes_text_frame.text  # type: ignore[attr-defined]
    return dst


def _set(frame: object, text: str) -> None:
    """Replace the text of a one-run text frame, keeping the run format."""
    frame.paragraphs[0].runs[0].text = text  # type: ignore[attr-defined]


def _fpso(data: dict[str, Any], mission: str) -> dict[str, Any]:
    return next(p for p in data["cg"][mission] if p["phase"] == "FPSO landing")


def _pair(data: dict[str, Any], key: str, fmt: str) -> tuple[str, str]:
    return f"{data['m1'][key]:{fmt}} kg", f"{data['m2'][key]:{fmt}} kg"


def _replace_picture(slide: object, picture: Path) -> None:
    """Swap the slide's only picture for ``picture`` in the same box."""
    pics = [sh for sh in slide.shapes if sh.shape_type == 13]  # type: ignore[attr-defined]
    if len(pics) != 1:
        raise ValueError(f"team fuel slide: expected one picture, found {len(pics)}")
    old = pics[0]
    box = old.left, old.top, old.width, old.height
    old._element.getparent().remove(old._element)
    slide.shapes.add_picture(str(picture), *box)  # type: ignore[attr-defined]


def _refresh_fuel(slide: object, data: dict[str, Any]) -> None:
    """Fill the team fuel-and-CG slide from ``review.json`` so it never lags the baseline."""
    m1, m2 = _fpso(data, "m1"), _fpso(data, "m2")
    cells = {
        "Usable fuel loaded": (
            f"{data['m1']['fuel_kg']:,.1f} kg",
            f"{data['m2']['fuel_kg']:,.1f} kg",
        ),
        "FPSO contact mass": (
            f"{data['m1']['deck_kg']:,.0f} kg",
            f"{data['m2']['deck_kg']:,.0f} kg",
        ),
        "x CG at FPSO contact": (
            f"{m1['x_min_m']:.3f} m",
            f"{m2['x_min_m']:.3f}–{m2['x_max_m']:.3f} m",
        ),
        "Max. lateral CG at FPSO contact": (
            f"{1e3 * m1['y_max_m']:.0f} mm",
            f"{1e3 * m2['y_max_m']:.0f} mm",
        ),
        "Spare fuel after reserves": _pair(data, "margin_kg", ".1f"),
    }
    shapes = list(slide.shapes)  # type: ignore[attr-defined]
    table = next(sh.table for sh in shapes if sh.has_table)
    filled = 0
    for row in table.rows:
        values = cells.get(row.cells[0].text)
        if values is not None:
            _set(row.cells[1].text_frame, values[0])
            _set(row.cells[2].text_frame, values[1])
            filled += 1
    if filled != len(cells):
        raise ValueError(f"team fuel slide: filled {filled} of {len(cells)} rows")
    for sh in shapes:
        text = sh.text_frame.text if sh.has_text_frame else ""
        if text.startswith("Two underfloor tanks provide"):
            usable = f"{data['tank_kg']:,.1f} kg"
            _set(sh.text_frame, f"Two sponson fuel cells provide {usable} of usable capacity")
        elif text.startswith("2 × "):
            _set(
                sh.text_frame,
                f"2 × {data['tank_l'] / 2:,.0f} L at {FUEL_DENSITY_KG_L} kg/L. Cell centre "
                f"x = {FUEL_X_M:.2f} m from the nose datum, ±{FUEL_LATERAL_ARM_M:.3f} m off the "
                "centreline.",
            )


class BaseGroup(NamedTuple):
    """Base slides placed after review slide ``after`` (1-based; past the end appends).

    Labels: ``prefix`` + 1, 2, ... or, without a prefix, the previous review number
    plus a letter (a, b, ...).
    """

    after: int
    slides: tuple[int, ...]
    prefix: str | None = None


def _paragraphs(slide: object) -> list[object]:
    """Every paragraph on the slide: text frames, table cells and the speaker notes."""
    frames = []
    for sh in slide.shapes:  # type: ignore[attr-defined]
        if sh.has_text_frame:
            frames.append(sh.text_frame)
        elif getattr(sh, "has_table", False) and sh.has_table:
            frames += [cell.text_frame for row in sh.table.rows for cell in row.cells]
    if slide.has_notes_slide:  # type: ignore[attr-defined]
        frames.append(slide.notes_slide.notes_text_frame)  # type: ignore[attr-defined]
    return [p for f in frames for p in f.paragraphs]


def _edit(slide: object, pairs: Sequence[tuple[str, str]], where: int) -> None:
    """Substitute ``old`` by ``new`` inside paragraphs; every pair must match at least once."""
    paragraphs = _paragraphs(slide)
    for old, new in pairs:
        hits = 0
        for par in paragraphs:
            runs = par.runs  # type: ignore[attr-defined]
            text = "".join(r.text for r in runs)
            if old in text:
                runs[0].text = text.replace(old, new)
                for r in runs[1:]:
                    r.text = ""
                hits += 1
        if not hits:
            raise ValueError(f"team base slide {where}: {old[:60]!r} not found")


def _clean(slide: object) -> None:
    """Drop placeholder banners and the old page number from a base slide."""
    for sh in list(slide.shapes):  # type: ignore[attr-defined]
        text = sh.text_frame.text if sh.has_text_frame else ""
        stale_number = (
            sh.top is not None
            and abs(Emu(sh.top).inches - 7.13) < 0.02
            and Emu(sh.left).inches > 11.9
        )
        if text.startswith(PLACEHOLDER_PREFIXES) or stale_number:
            sh._element.getparent().remove(sh._element)
    _fit_pictures(slide)


def _fit_pictures(slide: object) -> None:
    """Shrink pictures that run under the text cards on the right half (aspect kept)."""
    shapes = list(slide.shapes)  # type: ignore[attr-defined]
    cards = [
        sh.left
        for sh in shapes
        if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE
        and sh.left > Inches(6)
        and sh.width > Inches(2)
    ]
    if not cards:
        return
    edge = min(cards) - Inches(0.1)
    for pic in (sh for sh in shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE):
        if pic.left < edge < pic.left + pic.width:
            scale = (edge - pic.left) / pic.width
            pic.top += int(pic.height * (1 - scale) / 2)
            pic.width, pic.height = edge - pic.left, int(pic.height * scale)


def _agenda_row(slide: object, number: str, title: str, question: str, span: str) -> None:
    """Copy the last numbered agenda row below itself as a new row; move the B row down."""
    step = Inches(0.58)
    shapes = list(slide.shapes)  # type: ignore[attr-defined]
    last = max(
        (sh for sh in shapes if sh.has_text_frame and sh.text_frame.text.isdigit()),
        key=lambda sh: sh.top,
    )
    backup = next(sh for sh in shapes if sh.has_text_frame and sh.text_frame.text == "B")
    row = [sh for sh in shapes if abs(sh.top - last.top) < Inches(0.1)]
    for sh in [s for s in shapes if abs(s.top - backup.top) < Inches(0.1)]:
        sh.top += step
    for sh, text in zip(
        sorted(row, key=lambda sh: sh.left), (number, title, question, span), strict=True
    ):
        el = copy.deepcopy(sh._element)
        slide.shapes._spTree.append(el)  # type: ignore[attr-defined]
        new = slide.shapes[-1]  # type: ignore[attr-defined]
        new.top = sh.top + step
        _set(new.text_frame, text)
    _renumber(slide)


def _number(team: object, labels: Sequence[str]) -> None:
    for slide, label in zip(list(team.slides)[1:], labels, strict=True):  # type: ignore[attr-defined]
        _text(slide, 12.0, 7.13, 0.65, label, 9, "Times New Roman")


def build_team_deck(
    review: Path,
    base: Path,
    out: Path,
    groups: Sequence[BaseGroup],
    data: dict[str, Any],
    cabin_figure: Path,
    agenda: tuple[str, str] | None = None,
    fuel_slide: int = 4,
) -> Path:
    """Write the team deck: base title, review slides 2..n, base slide ``groups`` in between.

    Base slides get the Rev3.8 text edits (``team_edits``); the base slide ``fuel_slide``
    is refilled from ``data`` and its cabin picture replaced by ``cabin_figure``.
    ``agenda`` = (title, question) adds a numbered agenda row for the first prefixed group.
    """
    team, ours = Presentation(str(base)), Presentation(str(review))
    n_base = len(team.slides)
    edits, notes = base_edits(data), base_notes(data)
    for k, slide in enumerate(team.slides, start=1):
        _clean(slide)
        _edit(slide, edits.get(k, []), k)
        if k in notes:
            slide.notes_slide.notes_text_frame.text = notes[k]
    _refresh_fuel(team.slides[fuel_slide - 1], data)
    _replace_picture(team.slides[fuel_slide - 1], cabin_figure)
    converted = [_convert(team, s) for s in list(ours.slides)[1:]]
    ids = list(team.slides._sldIdLst)
    base_ids, new_ids = ids[:n_base], ids[n_base:]
    placed = sorted(groups, key=lambda g: g.after)
    order, labels = _order(base_ids, new_ids, placed)
    if len(converted) + 1 + sum(len(g.slides) for g in groups) != len(order):
        raise ValueError("team deck order lost or duplicated a slide")
    lst = team.slides._sldIdLst
    for sid in ids:
        lst.remove(sid)
    for sid in order:
        lst.append(sid)
    for sid in set(base_ids[1:]) - set(order):
        team.part.drop_rel(sid.rId)
    if agenda is not None:
        g = next(g for g in placed if g.prefix)
        span = f"{g.prefix}1–{g.prefix}{len(g.slides)}"
        slide = team.slides[1]
        _agenda_row(slide, g.prefix.rstrip("."), agenda[0], agenda[1], span)
        _edit(slide, [("Seven questions", "Eight questions")], 2)
    _number(team, labels)
    out.parent.mkdir(parents=True, exist_ok=True)
    team.save(str(out))
    return out


def _order(
    base_ids: list[Any], new_ids: list[Any], placed: Sequence[BaseGroup]
) -> tuple[list[Any], list[str]]:
    """Slide id order (title first) and page labels of every slide after the title."""
    order, labels = [base_ids[0]], []
    for i, sid in enumerate(new_ids, start=2):
        order.append(sid)
        labels.append(f"{i:02d}")
        for g in (g for g in placed if g.after == i):
            order += [base_ids[n - 1] for n in g.slides]
            labels += _group_labels(g)
    for g in (g for g in placed if g.after > len(new_ids) + 1):
        order += [base_ids[n - 1] for n in g.slides]
        labels += _group_labels(g)
    return order, labels


def _group_labels(group: BaseGroup) -> list[str]:
    if group.prefix:
        return [f"{group.prefix}{k}" for k in range(1, len(group.slides) + 1)]
    return [f"{group.after:02d}{chr(ord('a') + k)}" for k in range(len(group.slides))]
