"""Team deck re-framing: frame swap, content offset, picture re-link, page labels."""

from pathlib import Path

from pptx import Presentation
from pptx.util import Emu, Inches

from rotorcraft.app.team_deck import build_team_deck

ROOT = Path(__file__).resolve().parents[1]


def _box(slide, x: float, y: float, text: str) -> None:
    slide.shapes.add_textbox(Inches(x), Inches(y), Inches(3), Inches(0.3)).text_frame.text = text


def _review(path: Path, picture: Path, n: int) -> None:
    prs = Presentation(str(ROOT / "templates" / "itu_template.pptx"))
    prs.slides.add_slide(prs.slide_layouts[0])  # title, skipped by the team deck
    for i in range(2, n + 1):
        s = prs.slides.add_slide(prs.slide_layouts[4])
        _box(s, 8.29, 0.57, f"Section {i}")
        _box(s, 0.83, 1.18, f"Headline {i}")
        _box(s, 0.83, 6.95, f"Source {i}")
        _box(s, 10.81, 6.93, f"TEAM 3 | {i:02d}")
        _box(s, 2.0, 3.0, f"Content {i}")
        s.shapes.add_picture(str(picture), Inches(5.0), Inches(3.0), Inches(1.0))
    prs.save(str(path))


def _cg(x0: float, x1: float, y: float) -> dict:
    return {"phase": "FPSO landing", "x_min_m": x0, "x_max_m": x1, "y_max_m": y}


DATA = {
    "m1": {"fuel_kg": 1282.92, "deck_kg": 9198.6, "margin_kg": 0.0},
    "m2": {"fuel_kg": 1976.52, "deck_kg": 8849.3, "margin_kg": 26.13},
    "cg": {"m1": [_cg(6.5406, 6.5406, 0.0555)], "m2": [_cg(6.5577, 6.7013, 0.1060)]},
    "tank_kg": 1976.52,
    "tank_l": 2425.7,
}


def test_team_deck_reframes_review_slides(tmp_path: Path) -> None:
    picture = next((ROOT / "assets").rglob("*.png"))
    review, out = tmp_path / "review.pptx", tmp_path / "team.pptx"
    _review(review, picture, 4)
    build_team_deck(
        review,
        ROOT / "templates" / "team_base.pptx",
        out,
        team_after=3,
        data=DATA,
        cabin_figure=picture,
    )
    deck = Presentation(str(out))
    assert len(deck.slides) == 1 + 3 + 4  # base title, three review slides, four team slides
    first = deck.slides[1]
    texts = [sh.text_frame.text for sh in first.shapes if sh.has_text_frame]
    assert "Section 2" in texts and "•  Headline 2" in texts
    assert not any(t.startswith("TEAM 3 |") or t == "Headline 2" for t in texts)
    content = next(
        sh for sh in first.shapes if sh.has_text_frame and sh.text_frame.text == "Content 2"
    )
    # Offset (-0.30, -0.40) in; 1e-4 in: EMU rounding of Inches().
    assert (
        abs(Emu(content.left).inches - 1.70) < 1e-4 and abs(Emu(content.top).inches - 2.60) < 1e-4
    )
    assert sum(sh.shape_type == 13 for sh in first.shapes) == 1  # picture re-linked (13 = PICTURE)
    labels = [
        sh.text_frame.text
        for s in list(deck.slides)[1:]
        for sh in s.shapes
        if sh.has_text_frame and abs(Emu(sh.left).inches - 12.0) < 1e-3
    ]
    assert labels == ["02", "03", "03a", "03b", "03c", "03d", "04"]
    fuel = deck.slides[5]  # base slide 4 sits third among the team slides
    table = next(sh.table for sh in fuel.shapes if sh.has_table)
    rows = {r.cells[0].text: (r.cells[1].text, r.cells[2].text) for r in table.rows}
    assert rows["Usable fuel loaded"] == ("1,282.9 kg", "1,976.5 kg")
    assert rows["x CG at FPSO contact"] == ("6.541 m", "6.558–6.701 m")
    assert rows["Max. lateral CG at FPSO contact"] == ("56 mm", "106 mm")
    texts = [sh.text_frame.text for sh in fuel.shapes if sh.has_text_frame]
    assert "Two sponson fuel cells provide 1,976.5 kg of usable capacity" in texts
    assert (
        "2 × 1,213 L at 0.81482 kg/L. Cell centre x = 6.65 m from the nose datum, "
        "±1.775 m off the centreline." in texts
    )
    pics = [sh for sh in fuel.shapes if sh.shape_type == 13]
    assert len(pics) == 1 and pics[0].image.blob == picture.read_bytes()  # cabin figure swapped
