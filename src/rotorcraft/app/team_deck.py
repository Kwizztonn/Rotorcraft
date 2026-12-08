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

from lxml import etree
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Emu, Inches, Pt

__all__ = ["build_team_deck"]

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


def _number(team: object, labels: Sequence[str]) -> None:
    for slide, label in zip(list(team.slides)[1:], labels, strict=True):  # type: ignore[attr-defined]
        _text(slide, 12.0, 7.13, 0.65, label, 9, "Times New Roman")


def build_team_deck(
    review: Path, base: Path, out: Path, team_after: int, team_slides: Sequence[int] = (2, 3, 4, 5)
) -> Path:
    """Write the team deck: base title, review slides 2..n, team slides after ``team_after``.

    ``team_after`` is the 1-based review slide after which the team-only slides
    ``team_slides`` (1-based in the base deck) are placed.
    """
    team, ours = Presentation(str(base)), Presentation(str(review))
    n_base = len(team.slides)
    converted = [_convert(team, s) for s in list(ours.slides)[1:]]
    ids = list(team.slides._sldIdLst)
    base_ids, new_ids = ids[:n_base], ids[n_base:]
    order = [base_ids[0], *new_ids[: team_after - 1]]
    order += [base_ids[i - 1] for i in team_slides]
    order += new_ids[team_after - 1 :]
    lst = team.slides._sldIdLst
    for sid in ids:
        lst.remove(sid)
    for sid in order:
        lst.append(sid)
    if len(converted) + n_base != len(order):
        raise ValueError("team deck order lost or duplicated a slide")
    # Review page numbers are kept so the agenda and "backup slide nn" references stay valid;
    # the team slides take the number of the review slide before them plus a letter.
    labels = [f"{i:02d}" for i in range(2, team_after + 1)]
    labels += [f"{team_after:02d}{chr(ord('a') + k)}" for k in range(len(team_slides))]
    labels += [f"{i:02d}" for i in range(team_after + 1, len(converted) + 2)]
    _number(team, labels)
    out.parent.mkdir(parents=True, exist_ok=True)
    team.save(str(out))
    return out
