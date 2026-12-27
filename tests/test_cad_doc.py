"""CAD hand-over document: paper size, numbering, wording, and every number against its source."""

import math
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from docx import Document
from docx.document import Document as DocumentType
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from PIL import Image

import rotorcraft.common.constants as con
from rotorcraft.app import cad_doc_layout, cad_doc_refs
from rotorcraft.app.cad_doc import build_cad_doc
from rotorcraft.app.geometry_export import geometry_dict
from rotorcraft.core.packaging import tail_shaft_path_m
from rotorcraft.core.skin import body_lines, cowling_lines
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "output" / "review.json"
CSV_FILES = {
    "fuselage_stations_mm.csv",
    "cowling_sections_mm.csv",
    "sponson_sections_mm.csv",
    "blade_stations_mm.csv",
    "tail_outlines_mm.csv",
    "equipment_boxes_mm.csv",
    "tail_shaft_mm.csv",
    "SC1095.csv",
    "SC1094_R8.csv",
}
# names that hold digits but no dimension
NAMES = re.compile(r"SC109[45]|NASA/TP-2003-212265|7050-T7451")
# first header cell of each table, in the order of the numbers in cad_doc_refs
HEADERS = {
    "reading": "Written",
    "steps": "Step",
    "principal": "Dimension",
    "stations": "x (mm)",
    "boxes": "Part",
    "cowling": "x (mm)",
    "frames": "Frame",
    "cabin": "Item",
    "door": "Member",
    "gear": "Part",
    "sponson_skin": "x (mm)",
    "sponson": "Part",
    "floats": "Float",
    "mast": "Item",
    "blade": "r/R (-)",
    "tail": "Item",
    "outline": "Surface",
    "shaft": "Point",
    "checks": "Check",
    "missing": "Item",
}

pytestmark = pytest.mark.skipif(
    not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first"
)


@pytest.fixture(scope="module")
def data() -> dict[str, Any]:
    return read_json(REVIEW)


@pytest.fixture(scope="module")
def folder(data: dict[str, Any], tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("cad")
    build_cad_doc(data, ROOT / "assets" / "renders", out)
    return out


@pytest.fixture(scope="module")
def doc(folder: Path) -> DocumentType:
    return Document(str(folder / "Team3_CAD_Dimensions.docx"))


@pytest.fixture(scope="module")
def tables(doc: DocumentType) -> dict[str, Table]:
    return dict(zip(HEADERS, doc.tables, strict=True))


def _texts(doc: DocumentType) -> list[str]:
    """Every paragraph and every table row as one string."""
    rows = [" ; ".join(c.text for c in row.cells) for t in doc.tables for row in t.rows]
    return [p.text for p in doc.paragraphs] + rows


def _numbers(value: object) -> Iterator[float]:
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, (list, tuple)):
        for item in value:
            yield from _numbers(item)
    elif isinstance(value, (int, float)):
        yield float(value)


# ---------------------------------------------------------------- pages and numbering


def test_every_page_is_a4_and_landscape_pages_hold_one_drawing(doc: DocumentType) -> None:
    sizes = [(round(s.page_width.mm), round(s.page_height.mm)) for s in doc.sections]
    assert set(sizes) == {(210, 297), (297, 210)}
    pictures = [
        sum(
            p._p.xpath(".//pic:pic") != []
            for p in s.iter_inner_content()
            if isinstance(p, Paragraph)
        )
        for s in doc.sections
    ]
    for (width, height), section, count in zip(sizes, doc.sections, pictures, strict=True):
        assert (section.orientation == WD_ORIENT.LANDSCAPE) == (width > height)
        if width > height:
            assert count == 1
            assert not any(isinstance(b, Table) for b in section.iter_inner_content())
    assert sum(w > h for w, h in sizes) == 4  # side view, plan, cabin and sponson


def test_drawings_fit_the_page_at_their_drawn_size(doc: DocumentType, folder: Path) -> None:
    shown = 0
    for section in doc.sections:
        room_w = section.page_width - section.left_margin - section.right_margin
        room_h = section.page_height - section.top_margin - section.bottom_margin
        for par in section.iter_inner_content():
            if not isinstance(par, Paragraph):
                continue
            for extent in par._p.xpath(".//wp:inline/wp:extent"):
                assert int(extent.get("cx")) <= room_w
                assert int(extent.get("cy")) <= room_h
                shown += 1
    assert shown == len(doc.inline_shapes) == 11  # eight drawings and three renders
    for name, shape in zip(cad_doc_refs.DRAWINGS, doc.inline_shapes, strict=False):
        with Image.open(folder / f"{name}.png") as im:
            assert im.info["dpi"][0] == pytest.approx(300.0, abs=0.1)  # PNG stores dots per metre
            drawn_mm = im.width / 300.0 * 25.4
        assert shape.width.mm == pytest.approx(drawn_mm, abs=0.2)  # so the caption scale is true
        assert (folder / f"{name}.pdf").read_bytes().startswith(b"%PDF")


def test_landscape_drawings_fill_the_page_width(doc: DocumentType) -> None:
    wide = [
        s.width.mm
        for s in list(doc.inline_shapes)[: len(cad_doc_refs.DRAWINGS)]
        if s.width.mm > 175
    ]
    assert len(wide) == 4
    # 297 mm less two margins of 17 mm; the width follows from the round drawing scale
    assert min(wide) >= 0.90 * (297.0 - 2 * 17.0)


def test_captions_are_numbered_in_order(doc: DocumentType) -> None:
    for word, count in (("Table", 20), ("Figure", 11)):
        found = [
            int(m.group(1))
            for p in doc.paragraphs
            if (m := re.match(rf"{word} (\d+)\. ", p.text)) and p.runs[0].bold
        ]
        assert found == list(range(1, count + 1))


def test_headings_are_numbered_in_order(doc: DocumentType) -> None:
    heads = [p.text for p in doc.paragraphs if p.style.name == "Heading 1"]
    assert [int(h.split()[0]) for h in heads] == list(range(1, 11))
    assert heads[3] == "4  Cabin interior"


def test_table_names_point_to_the_right_table(tables: dict[str, Table]) -> None:
    for number, (name, header) in enumerate(HEADERS.items(), 1):
        assert tables[name].cell(0, 0).text == header
        assert cad_doc_refs.tab(name) == f"Table {number}"


def test_text_refers_only_to_tables_and_figures_that_exist(doc: DocumentType) -> None:
    text = NAMES.sub("", "\n".join(_texts(doc))).replace(", Tables 1 and 2", "")  # NASA tables
    for word, last in (("Table", 20), ("Figure", 11)):
        found = re.findall(rf"{word}s? (\d+)(?: (?:to|and) (\d+))?", text)
        used = {int(n) for pair in found for n in pair if n}
        assert used <= set(range(1, last + 1))


def test_the_heading_of_a_table_never_splits_from_it(doc: DocumentType) -> None:
    for table in doc.tables:
        caption = Paragraph(table._tbl.getprevious(), doc)
        assert re.match(r"Table \d+\. ", caption.text)
        assert caption.paragraph_format.keep_with_next
        *body, last = [row.cells[0].paragraphs[0].paragraph_format for row in table.rows]
        assert all(f.keep_with_next for f in body)
        assert not last.keep_with_next


def test_pictures_have_an_alternative_text(doc: DocumentType) -> None:
    for i, shape in enumerate(doc.inline_shapes, 1):
        assert shape._inline.docPr.get("descr").startswith(f"Figure {i}. ")


# ---------------------------------------------------------------- wording and format


def test_only_drawing_content_and_no_internal_names(doc: DocumentType) -> None:
    text = "\n".join(_texts(doc))
    assert text.count("Rev. 3.8") == 1
    for word in (
        r"Rev\d",
        r"\bADR\b",
        r"\bround \d",
        "[Ss]liding",
        r"\.py\b",
        r"\bMass",
        "kg",
        "UNVERIFIED",
    ):
        assert not re.search(word, text), word
    assert "Ten main frames and the door edge frame F4A" in text
    assert "legs turn 90° aft" in text


def test_no_thousands_separator_and_no_hyphen_minus(doc: DocumentType) -> None:
    for text in _texts(doc):
        assert not re.search(r"\d,\d{3}\b", text), text
        assert not re.search(r"(?<![\w.])-\d", text), text  # a negative number has the real minus


def test_csv_files_are_in_the_folder_and_named_in_the_text(doc: DocumentType, folder: Path) -> None:
    assert {p.name for p in folder.glob("*.csv")} == CSV_FILES
    text = "\n".join(_texts(doc))
    assert all(name in text for name in CSV_FILES)
    stations = (folder / "fuselage_stations_mm.csv").read_text().splitlines()
    assert stations[0] == "x_mm,W_mm,z_b_mm,z_t_mm,corner_r_mm"


@pytest.mark.parametrize(
    ("name", "file"),
    [
        ("stations", "fuselage_stations_mm.csv"),
        ("cowling", "cowling_sections_mm.csv"),
        ("sponson_skin", "sponson_sections_mm.csv"),
        ("shaft", "tail_shaft_mm.csv"),
        ("outline", "tail_outlines_mm.csv"),
    ],
)
def test_csv_holds_the_numbers_of_the_table(
    tables: dict[str, Table], folder: Path, name: str, file: str
) -> None:
    lines = (folder / file).read_text().splitlines()[1:]
    rows = [[c.text for c in row.cells] for row in tables[name].rows[1:]]
    assert [line.split(",") for line in lines] == rows


def test_all_checks_fit(tables: dict[str, Table]) -> None:
    rows = tables["checks"].rows[1:]
    assert len(rows) == 18
    assert {row.cells[4].text for row in rows} == {"yes"}


# ---------------------------------------------------------------- numbers against their sources


def _shaft_mm() -> dict[str, float]:
    """Tail drive shaft against the smooth body: axis depth and openings in the roof (mm)."""
    x = np.linspace(con.TAIL_SHAFT_START_M[0], con.MR_HUB_STATION_M + con.TAIL_ARM_M, 20001)
    path = np.array(tail_shaft_path_m())
    x = x[x <= path[-1, 0]]
    depth = body_lines(x)[2] - np.interp(x, path[:, 0], path[:, 1])
    boom = depth[(x >= con.COWLING_BOX_M[1]) & (x <= con.FIN_OUTLINE_M[0][0])]
    cut = 1000.0 * x[np.abs(depth) <= con.TAIL_SHAFT_RADIUS_M]
    middle = 1000.0 * con.COWLING_BOX_M[1]  # one opening ahead of the boom, one behind it
    front, aft = cut[cut < middle], cut[cut > middle]
    out = {"axis depth, least": 1000.0 * boom.min(), "axis depth, most": 1000.0 * boom.max()}
    for name, part in (("cowling", front), ("fin root", aft)):  # rounded outwards to 10 mm
        out[f"{name} opening, from"] = 10.0 * math.floor(part.min() / 10.0)
        out[f"{name} opening, to"] = 10.0 * math.ceil(part.max() / 10.0)
    return out


def _derived_mm(data: dict[str, Any]) -> dict[str, float]:
    """Lengths that the text derives from constants, calculated here on their own (mm)."""
    floor, ceiling = con.CABIN_FLOOR_Z_M, con.CABIN_FLOOR_Z_M + con.CABIN_HEIGHT_M
    x, y, z = con.MAIN_GEAR_X_M, 0.5 * con.MAIN_GEAR_TRACK_M, con.MAIN_GEAR_TRUNNION_Z_M
    leg = z - con.WHEEL_RADIUS_M
    drop = con.MR_HUB_HEIGHT_M - con.MGB_BOX_M[3]
    tilt = math.radians(con.MR_MAST_TILT_DEG)
    design = data["clearance"]["design"]
    metres = {
        "cabin half width": 0.5 * con.CABIN_WIDTH_M,
        "ceiling": ceiling,
        "underside of the floor beams": floor - con.CABIN_FLOOR_DEPTH_M,
        "door top": floor + con.CABIN_DOOR_M[2],
        "header underside": floor + con.CABIN_DOOR_M[2] + con.DOOR_HEAD_GAP_M,
        "engine bottom": con.ENGINE_Z_M - 0.5 * con.ENGINE_DIAMETER_M,
        "engine top": con.ENGINE_Z_M + 0.5 * con.ENGINE_DIAMETER_M,
        "seat pitch": con.SEAT_ROW_X_M[1] - con.SEAT_ROW_X_M[0],
        "cushion top": floor + con.SEAT_CUSHION_HEIGHT_M,
        "headrest top": floor + con.SEAT_BACK_HEIGHT_M,
        "wheel y": y,
        "main wheel stowed x": x + leg,
        "bottle diameter": con.FLOAT_BOTTLE_X_M[1] - con.FLOAT_BOTTLE_X_M[0],
        "nose float diameter": data["ditching"]["nose_diameter_m"],
        "sponson float diameter": data["ditching"]["sponson_diameter_m"],
        "shaft foot x": con.MR_HUB_STATION_M + drop * math.tan(tilt),
        "mast length": drop / math.cos(tilt),
        "sponson top over the sill": con.SPONSON_BOX_M[5] - floor,
        "gap, no flapping": design["gap0_m"],
        "gap, trim flapping": design["gap_demand_m"],
        "gap, flap stop": design["gap_stop_m"],
        "tip gap": data["tip_gap_m"],
        "lowest cowling base": cowling_lines([con.COWLING_SKIN_X_M[3]])[1].item(),
        "constant body section, from": 2.60 + 0.40,  # bend at x 2.60 m, rounded over 0.40 m
        "constant body section, to": 7.70 - 0.40,
        "middle of the sponson height": 0.5 * (con.SPONSON_BOX_M[4] + con.SPONSON_BOX_M[5]),
        # full section x (end face + the rest over the part of the taper) - wall gaps of 30 mm
        "cell front width": 0.75 * (0.70 + 0.30 * 0.05 / 0.20) - 2 * 0.03,
        "cell front height": 0.90 * (0.75 + 0.25 * 0.05 / 0.20) - 2 * 0.03,
    }
    out = {name: 1000.0 * value for name, value in metres.items()}
    out |= {
        f"{row['item']} {key}": row[key] * (1000.0 if row["unit"] == "m" else 1.0)
        for row in data["packaging"]["rows"]
        for key in ("need", "have")
    }
    out["usable litres of one cell"] = 0.5 * data["packaging"]["fuel_cell_usable_l"]
    out["6850 mm in cm"] = 685.0
    out |= _shaft_mm()
    return out


@pytest.fixture(scope="module")
def known_mm(data: dict[str, Any]) -> list[float]:
    """Every length that a number may stand for: constants, geometry and derived lengths, mm."""
    constants = [getattr(con, name) for name in dir(con) if name.endswith("_M")]
    geo = geometry_dict(data)
    geo["stabiliser half span"] = 0.5 * geo["stabiliser"]["span"]
    del geo["skins"]  # thousands of grid points; the skin tables have their own tests
    metres = _numbers([constants, geo, data["dimensions"]])
    return [abs(1000.0 * v) for v in metres] + [
        *_numbers(con.DOOR_MEMBERS_MM),
        *_derived_mm(data).values(),
    ]


def test_every_number_has_a_source(
    doc: DocumentType, tables: dict[str, Table], known_mm: list[float]
) -> None:
    """Numbers of three digits and more; test_cad_tables.py checks the tables skipped here."""
    checked = 0
    skipped = {
        " ; ".join(c.text for c in row.cells)
        for name in ("stations", "cowling", "sponson_skin", "missing")
        for row in tables[name].rows
    }
    for text in _texts(doc):
        if text in skipped:
            continue
        for match in re.finditer(r"(?<![\d.])\d{3,5}(?!\.?\d)", NAMES.sub("", text)):
            # 1 mm: the document prints whole millimetres
            assert any(abs(int(match.group()) - v) <= 1.0 for v in known_mm), (match.group(), text)
            checked += 1
    assert checked > 200  # the search really reads the tables


def test_table_numbers_would_fail_with_a_wrong_dimension(known_mm: list[float]) -> None:
    """The pool is not so dense that any number passes: most random numbers have no source."""
    misses = sum(all(abs(n - v) > 1.0 for v in known_mm) for n in range(100, 20000, 7))
    assert misses > 0.85 * len(range(100, 20000, 7))


def test_principal_table_matches_the_review(tables: dict[str, Table], data: dict[str, Any]) -> None:
    shown = {row.cells[0].text: row.cells[1].text for row in tables["principal"].rows[1:]}
    assert shown["Main rotor diameter"] == f"{2000 * con.MR_RADIUS_M:.0f}"
    assert shown["Fuselage length"] == f"{1000 * con.FUSELAGE_STATIONS_M[-1][0]:.0f}"
    assert int(shown["Height to tail rotor tip"]) == pytest.approx(
        1000 * (con.TAIL_HUB_HEIGHT_M + 0.5 * con.TAIL_DIAMETER_M), abs=1.0
    )  # whole millimetres
    assert len(shown) == 11
    assert int(shown["Wheelbase"]) == round(1000 * data["dimensions"]["wheelbase_m"])


def test_cabin_corner_lies_outside_the_roof(doc: DocumentType) -> None:
    """The text asks for a lining that follows the skin: it must really be needed."""
    half_width, bottom, top = (float(v[0]) for v in body_lines(con.CABIN_X_M[0]))
    radius = con.SECTION_CORNER_RATIO * min(half_width, 0.5 * (top - bottom))
    dy = 0.5 * con.CABIN_WIDTH_M - (half_width - radius)
    dz = con.CABIN_FLOOR_Z_M + con.CABIN_HEIGHT_M - (top - radius)
    assert math.hypot(dy, dz) > radius
    assert "Let the lining follow the skin" in "\n".join(p.text for p in doc.paragraphs)


# ---------------------------------------------------------------- layout helpers


def test_lengths_and_references_in_the_text() -> None:
    assert cad_doc_refs.u(1.52) == "1520 mm"
    assert cad_doc_refs.at(100) == "scale 1:100 when printed on A4 at 100 %"
    assert cad_doc_refs.fig("cad_body_plan") == "Figure 1"
    assert cad_doc_refs.figs("cad_body_plan", "to", "cad_plan") == "Figures 1 to 3"
    assert cad_doc_refs.tabs("gear", "to", "floats") == "Tables 10 to 13"
    path, caption = cad_doc_refs.drawing(Path("x"), "cad_tail", "Tail.")
    assert path == Path("x/cad_tail.png")
    assert caption == "Figure 8. Tail. All lengths in mm."
    with pytest.raises(KeyError):
        cad_doc_refs.tab("engine")


def test_add_table_formats_header_widths_and_alignment() -> None:
    doc = cad_doc_layout.new_document("T", "Footer")
    table = cad_doc_layout.add_table(
        doc,
        "Table 1. Two rows",
        (("Part", 40.0, "l"), ("x (mm)", 20.0, "r")),
        [["a", "1"], ["b", "2"]],
    )
    head = table.rows[0]
    assert head._tr.trPr.find(qn("w:tblHeader")) is not None  # repeats on the next page
    assert all(row._tr.trPr.find(qn("w:cantSplit")) is not None for row in table.rows)
    assert [round(c.width.mm) for c in head.cells] == [40, 20]
    assert head.cells[0].paragraphs[0].runs[0].bold
    assert table.cell(1, 1).paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.RIGHT
    assert table.cell(1, 0).paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.LEFT


def test_add_table_rejects_a_row_with_a_missing_cell() -> None:
    doc = cad_doc_layout.new_document("T", "Footer")
    with pytest.raises(ValueError, match="zip"):
        cad_doc_layout.add_table(
            doc, "Table 1. X", (("a", 9.0, "l"), ("b", 9.0, "l")), [["only one"]]
        )


def test_document_properties_footer_and_zoom() -> None:
    doc = cad_doc_layout.new_document("A title", "Lengths in mm")
    assert (doc.core_properties.title, doc.core_properties.author) == ("A title", "Team 3")
    xml = doc.sections[0].footer._element.xml
    assert "Lengths in mm" in xml
    assert 'w:instr="PAGE"' in xml
    assert 'w:instr="NUMPAGES"' in xml
    assert doc.settings.element.find(qn("w:zoom")).get(qn("w:percent")) == "100"
    cad_doc_layout.start_page(doc, landscape=True)
    assert doc.sections[1].footer.is_linked_to_previous
