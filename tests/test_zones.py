"""Mass-by-zone picture: conservation of area, mass and moment; CAD document and deck build."""

from pathlib import Path

import numpy as np
import pytest
from docx import Document
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from rotorcraft.app.cad_deck import build_cad_deck
from rotorcraft.app.cad_doc import build_cad_doc
from rotorcraft.app.cad_mass import zone_masses
from rotorcraft.common.constants import FUSELAGE_STATIONS_M, MASS_ZONES_M
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.layout import body_wetted_area_m2
from rotorcraft.core.zones import lever_split, lumped_split, skin_area_by_zone
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "output" / "review.json"
EDGES = [z[1] for z in MASS_ZONES_M] + [MASS_ZONES_M[-1][2]]


def test_zone_areas_add_up_to_the_body_wetted_area() -> None:
    area, centre = skin_area_by_zone(EDGES)
    # 1e-3 relative (was 2e-4 before the round-18 fairing): the weight model integrates the
    # station perimeters, the zones rebuild the section at every sample; where min(a, b) swaps
    # inside a segment (8.70 -> 10.20 m) the perimeter has a kink and the two differ by 0.05 %
    np.testing.assert_allclose(area.sum(), body_wetted_area_m2(), rtol=1e-3)
    assert np.all((centre >= EDGES[:-1]) & (centre <= EDGES[1:]))


def test_skin_area_rejects_unsorted_edges() -> None:
    with pytest.raises(ModelInputError):
        skin_area_by_zone([0.0, 5.0, 3.0])


def test_lumped_split_keeps_mass_and_rejects_points_outside() -> None:
    out = lumped_split([(10.0, 1.0), (5.0, 3.30), (2.0, 18.0)], EDGES)
    assert out.sum() == pytest.approx(17.0, rel=1e-15)  # pure additions
    assert out[1] == pytest.approx(5.0, rel=1e-15)  # a point on an edge goes to the aft zone
    with pytest.raises(ModelInputError):
        lumped_split([(1.0, 25.0)], EDGES)


def test_lever_split_keeps_mass_and_moment() -> None:
    a, b = lever_split(300.0, 7.0, 1.95, 8.15)
    assert a + b == pytest.approx(300.0, rel=1e-12)  # round-off only
    assert a * 1.95 + b * 8.15 == pytest.approx(300.0 * 7.0, rel=1e-12)  # round-off only


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_zone_masses_sum_to_the_take_off_mass() -> None:
    data = read_json(REVIEW)
    zones, cg_zone, cg_model = zone_masses(data)
    total = sum(z.empty_kg + z.useful_kg for z in zones)
    assert total == pytest.approx(data["m1"]["takeoff_kg"], rel=1e-9)  # round-off only
    assert sum(z.empty_kg for z in zones) == pytest.approx(data["empty_kg"], rel=1e-9)
    # the skin-area spread moves the CG by centimetres, not decimetres (design check, not physics)
    assert abs(cg_zone - cg_model) < 0.10


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_cad_document_builds(tmp_path: Path) -> None:
    path = build_cad_doc(read_json(REVIEW), ROOT / "assets" / "renders", tmp_path)
    doc = Document(str(path))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "Datum, units and how to read the numbers" in text
    assert "Cabin interior" in text
    assert "Mass" not in text  # geometry only; the mass pages live in the deck
    assert "Landing gear, sponsons, fuel cells and floats" in text
    assert "Fit and clearance checks" in text
    assert len(doc.tables) == 11  # + tail shaft, sponson parts, floats, fit and clearance checks
    assert len(doc.inline_shapes) == 10  # seven drawings and three renders
    checks = doc.tables[-1]
    assert [r.cells[4].text for r in checks.rows[1:]] == ["yes"] * (len(checks.rows) - 1)
    cells = [c.text for t in doc.tables for row in t.rows for c in row.cells]
    assert not any("," in c and c.replace(",", "").isdigit() for c in cells)  # no 6,850 style
    assert (tmp_path / "fuselage_stations_mm.csv").read_text().count("\n") == len(
        FUSELAGE_STATIONS_M
    ) + 1  # header


@pytest.mark.skipif(not REVIEW.exists(), reason="run `python -m rotorcraft.app.cli review` first")
def test_cad_deck_matches_the_document(tmp_path: Path) -> None:
    data = read_json(REVIEW)
    build_cad_doc(data, ROOT / "assets" / "renders", tmp_path)
    path = build_cad_deck(
        data, tmp_path, ROOT / "templates" / "itu_template.pptx", tmp_path / "cad.pptx"
    )
    prs = Presentation(str(path))
    slides = list(prs.slides)
    assert len(slides) == 13  # title, reading, side, plan, stations, boxes, cabin x2, ...
    tables = [sh.table for s in slides for sh in s.shapes if sh.has_table]
    pictures = [sh for s in slides for sh in s.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
    assert len(tables) == 11  # reading, principal, stations, boxes, cabin, sponson, floats,
    # tail, tail shaft, blade, checks
    assert len(pictures) >= 8  # seven drawings, the side view again on the title
    stations = next(t for t in tables if t.cell(0, 0).text == "x")
    assert len(stations.rows) == len(FUSELAGE_STATIONS_M) + 1  # header
    checks = tables[-1]
    assert [checks.cell(r, 4).text for r in range(1, len(checks.rows))] == ["yes"] * (
        len(checks.rows) - 1
    )
    cells = [c.text for t in tables for row in t.rows for c in row.cells]
    assert not any("," in c and c.replace(",", "").isdigit() for c in cells)  # no 6,850 style
