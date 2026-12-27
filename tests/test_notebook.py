"""The PDF-to-Markdown notebook: text functions, page pictures and the run cell (without Marker)."""

import json
import sys
from pathlib import Path
from types import ModuleType

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.backends.backend_pdf import PdfPages

NOTEBOOK = Path(__file__).parents[1] / "deliverables" / "PDF_Markdown.ipynb"


def _source(index: int) -> str:
    return "".join(json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"][index]["source"])


@pytest.fixture
def cell() -> dict:
    """Return the names that the function cell of the notebook defines."""
    names: dict = {}
    exec(_source(3), names)
    return names


@pytest.mark.parametrize(
    ("raw", "tidy"),
    [
        ("$ C _ { P _ 0 } $", "$C_{P_0}$"),
        ("$$ \\mu = 0 . 5 $$", "$$\\mu = 0.5$$"),
        (r"$V _ { \text { o u t } }$", r"$V_{\text{out}}$"),
        (r"$\text{two words}$", r"$\text{two words}$"),
        (r"$ y \text { if } x > 0 $", r"$y \text{ if } x > 0$"),
        (r"$\text{a b}$", r"$\text{a b}$"),
        (r"$\text{Table 3 . 1 a}$", r"$\text{Table 3 . 1 a}$"),
        (r"$\int _ 0 ^ 1 2 x$", r"$\int_0^1 2 x$"),
        ("$1 0 ^ 5 2$", "$10^5 2$"),
        ("$1 0 ^ { 1 2 } + 3 . 1 4$", "$10^{12}+ 3.14$"),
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


@pytest.mark.parametrize(
    "text",
    [
        *("Fig. 3.1 Power", "FIGURE 3.1", "see figs. 2 and 3", "TABLE 1", "eq. (7)", "Equation 7"),
        *("Şekil 3.2 Güç", "ŞEKİL 4", "Tablo 2", "Çizelge 2", "ÇİZELGE 5", "Denklem (4)"),
        *("mass $m$", "a\n| x | y |"),
    ],
)
def test_captions_in_both_languages_ask_for_a_picture(cell, text):
    assert cell["NEEDS_PICTURE"].search(text)


@pytest.mark.parametrize("text", ["", "The equipment is equal.", "A comfortable cabin.", "a | b"])
def test_plain_text_needs_no_picture(cell, text):
    assert not cell["NEEDS_PICTURE"].search(text)


def _book(path: Path) -> Path:
    """Write four pages with the same plain text: text only, a photo, a curve, a block diagram."""
    pytest.importorskip("pypdfium2")
    with PdfPages(path) as pdf:
        for kind in ("text", "photo", "curve", "blocks"):
            fig = plt.figure(figsize=(3, 4))
            fig.text(0.1, 0.9, "Power falls with speed at first.")
            if kind == "photo":
                fig.figimage(np.eye(40), 50, 50)
            if kind == "curve":
                fig.add_axes((0.2, 0.2, 0.6, 0.5)).plot(np.sin(np.linspace(0.0, 6.0)))
            if kind == "blocks":
                for i in range(40):
                    fig.add_artist(plt.Rectangle((0.1, 0.02 * i), 0.5, 0.01))
            pdf.savefig(fig)
            plt.close(fig)
    return path


def _fake_reader(calls: list) -> object:
    def read_pages(source: Path, pages: list[int], force_ocr: bool) -> dict[int, str]:
        calls.append(pages)
        return dict.fromkeys(pages, "Power falls with speed at first.")

    return read_pages


def test_pages_with_a_photo_a_curve_or_a_diagram_get_a_picture(cell, tmp_path):
    cell["read_pages"] = _fake_reader([])
    output = cell["convert"](_book(tmp_path / "kitap.pdf"))
    assert [p.name for p in sorted((tmp_path / "kitap_sayfalar").glob("*.png"))] == [
        "s0002.png",
        "s0003.png",
        "s0004.png",
    ]
    assert "![Sayfa 2](kitap_sayfalar/s0002.png)" in output.read_text(encoding="utf-8")
    assert cell["convert"](tmp_path / "kitap.pdf", pictures="yok").name == "kitap_s1-4.2.md"


def test_the_intro_names_the_files_that_the_code_writes(cell, tmp_path):
    cell["read_pages"] = _fake_reader([])
    source = _book(tmp_path / "kitap.pdf")
    assert cell["convert"](source, 2, 3).name == "kitap_s2-3.md"
    intro = _source(0)
    assert "`kitap_s1-350.md`" in intro
    assert "`kitap.md`" not in intro
    assert "PDF'yi de aynı klasöre koyun" in intro


def _run_last_cell(cell: dict, monkeypatch: pytest.MonkeyPatch, drive: str = "") -> int:
    """Run the last cell with a stand-in for google.colab; return the number of upload requests."""
    asked: list[str] = []

    def ask() -> dict[str, bytes]:
        asked.append("kitap.pdf")
        _book(Path("kitap.pdf"))
        return {"kitap.pdf": b""}

    colab = ModuleType("google.colab")
    colab.files = ModuleType("files")
    colab.files.upload, colab.files.download = ask, lambda name: None
    colab.drive = ModuleType("drive")
    colab.drive.mount = lambda place: None
    monkeypatch.setitem(sys.modules, "google", ModuleType("google"))
    monkeypatch.setitem(sys.modules, "google.colab", colab)
    exec(_source(1), cell)
    cell["drive_yolu"] = drive
    exec(_source(4), cell)
    return len(asked)


def test_a_second_run_reuses_the_uploaded_pdf_and_the_finished_pages(cell, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls: list = []
    cell["read_pages"] = _fake_reader(calls)
    assert _run_last_cell(cell, monkeypatch) == 1
    assert calls == [[0, 1, 2, 3]]
    (tmp_path / "kitap_sayfalar" / "s0003.metin.md").unlink()  # as if the run stopped at page 3
    assert _run_last_cell(cell, monkeypatch) == 0
    assert calls == [[0, 1, 2, 3], [2]]


def test_a_drive_link_gives_a_message_that_says_what_to_write(cell, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    link = "https://drive.google.com/file/d/abc/view"
    with pytest.raises(ValueError, match="Yolu kopyala"):
        _run_last_cell(cell, monkeypatch, drive=link)
