"""Stabiliser study script: CG correction by hand and the frozen design as the base case."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from rotorcraft.common.constants import HORIZONTAL_TAIL_AREA_M2, HORIZONTAL_TAIL_ASPECT


@pytest.fixture(scope="module")
def study() -> ModuleType:
    path = Path(__file__).parents[1] / "scripts" / "stabiliser_study.py"
    spec = importlib.util.spec_from_file_location("stabiliser_study", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cg_shift_by_moments(study: ModuleType) -> None:
    # 1000 kg with 50 kg booked at 7 m, truly at 15 m: +0.4 m; 20 kg of it was there before
    assert study.cg_shift_m(50.0, 15.0, 0.0, 15.0, 7.0, 1000.0) == pytest.approx(0.4)
    assert study.cg_shift_m(50.0, 15.0, 20.0, 15.0, 7.0, 1000.0) == pytest.approx(0.24)


def test_no_shift_for_the_same_tail(study: ModuleType) -> None:
    assert study.cg_shift_m(31.4, 14.8, 31.4, 14.8, 6.92, 9600.0) == 0.0


def test_first_case_is_the_frozen_design(study: ModuleType) -> None:
    # main() compares this case with review.json before it writes any result
    assert study.CASES[0] == (HORIZONTAL_TAIL_AREA_M2, HORIZONTAL_TAIL_ASPECT)


def test_committed_results_start_from_the_frozen_design() -> None:
    path = Path(__file__).parents[1] / "assets" / "stabiliser_study.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert [(r["area_m2"], r["aspect"]) for r in rows][:1] == [(3.0, 4.0)]
    # the frozen Rev3.9 mass of tests/test_sizing.py; the same solver gives it to 1e-3 kg
    assert rows[0]["mgw_kg"] == pytest.approx(9613.858150084714, abs=1e-3)


def test_committed_full_comparison_starts_from_the_frozen_design(study: ModuleType) -> None:
    path = Path(__file__).parents[1] / "assets" / "stabiliser_full.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert [r["item"] for r in rows] == [name for name, _ in study.COMPARED]
    # same frozen mass and tolerance as above
    assert rows[0]["design"] == pytest.approx(9613.858150084714, abs=1e-3)
    assert rows[0]["larger"] > rows[0]["design"]
