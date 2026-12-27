"""The text functions of the PDF-to-Markdown notebook (Marker itself is not needed)."""

import json
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).parents[1] / "deliverables" / "PDF_Markdown.ipynb"


@pytest.fixture(scope="module")
def cell() -> dict:
    """Return the names that the function cell of the notebook defines."""
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    names: dict = {}
    exec("".join(cells[3]["source"]), names)
    return names


@pytest.mark.parametrize(
    ("raw", "tidy"),
    [
        ("$ C _ { P _ 0 } $", "$C_{P_0}$"),
        ("$$ \\mu = 0 . 5 $$", "$$\\mu = 0.5$$"),
        (r"$V _ { \text { o u t } }$", r"$V_{\text{out}}$"),
        (r"$\text{two words}$", r"$\text{two words}$"),
        ("a _ b outside, $x _ i$ inside", "a _ b outside, $x_i$ inside"),
        ("costs \\$5 _ and no maths", "costs \\$5 _ and no maths"),
        ("", ""),
    ],
)
def test_tidy_math_changes_only_formulas(cell, raw, tidy):
    assert cell["tidy_math"](raw) == tidy
    assert cell["tidy_math"](tidy) == tidy


def test_split_pages_keeps_numbers_and_empty_pages(cell):
    rule = "-" * 48
    text = f"\n\n{{7}}{rule}\n\nseven\n\n{{8}}{rule}\n\n{{9}}{rule}\n\nnine"
    assert cell["split_pages"](text) == {7: "seven", 8: "", 9: "nine"}
    assert cell["split_pages"]("no marks") == {}


def test_page_heading_links_the_pdf_page_and_the_printed_page(cell):
    heading = cell["page_heading"]("Kitap 5.pdf", 9, 8, 218)
    assert "PDF s. 9 · Kitap s. 219" in heading
    assert "(Kitap%205.pdf#page=9)" in heading
    assert "Kitap s." not in cell["page_heading"]("a.pdf", 9, 8, 0)


def test_write_new_keeps_a_file_the_user_edited(cell, tmp_path):
    target = tmp_path / "book_s1-3.md"
    assert cell["write_new"](target, "first") == target
    assert cell["write_new"](target, "first") == target
    target.write_text("edited by hand", encoding="utf-8")
    assert cell["write_new"](target, "second").name == "book_s1-3.2.md"
    assert target.read_text(encoding="utf-8") == "edited by hand"
