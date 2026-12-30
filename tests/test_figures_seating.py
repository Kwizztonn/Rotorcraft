"""Seat plan of Mission 2 (app/figures_seating.py)."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.colors import to_rgba
from matplotlib.patches import Rectangle

from rotorcraft.app import figures_seating
from rotorcraft.app.figures_seating import M2_SEATS, fig_seating_m2, seat_position_m
from rotorcraft.app.plotstyle import TEAL
from rotorcraft.common.constants import (
    CABIN_DOOR_M,
    CABIN_WIDTH_M,
    SEAT_COLUMN_Y_M,
    SEAT_DEPTH_M,
    SEAT_ROW_X_M,
    SEAT_WIDTH_M,
)

M2_PASSENGERS = 10  # Design Brief, Mission 2 of both designs


def test_ten_different_seats_keep_the_mean_station_of_the_full_cabin() -> None:
    assert len(set(M2_SEATS)) == len(M2_SEATS) == M2_PASSENGERS
    x, y = np.array([seat_position_m(seat) for seat in M2_SEATS]).T
    assert x.mean() == pytest.approx(np.mean(SEAT_ROW_X_M), abs=1e-9)  # floating-point sum
    assert x.mean() == pytest.approx(5.135, abs=5e-4)  # three decimals in the captions
    # one passenger more on one side at most: 0.063 m is the lateral offset the reports accept
    assert abs(y.mean()) < SEAT_WIDTH_M / 2


def test_seat_names_follow_rows_from_the_nose_and_columns_from_port() -> None:
    assert seat_position_m("1A") == (SEAT_ROW_X_M[0], SEAT_COLUMN_Y_M[0])
    assert seat_position_m("4D") == (SEAT_ROW_X_M[-1], SEAT_COLUMN_Y_M[-1])
    assert seat_position_m("1A")[1] < 0.0 < seat_position_m("1D")[1]  # y is to starboard
    assert seat_position_m("2B")[0] < seat_position_m("3B")[0]  # x is aft


@pytest.mark.parametrize("seat", ["", "A", "0A", "5A", "-1A", "1E", "1a", "11A", "A1"])
def test_unknown_seat_names_raise(seat: str) -> None:
    with pytest.raises(KeyError):
        seat_position_m(seat)


@pytest.fixture
def drawn(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Axes:
    figures: list[plt.Figure] = []
    monkeypatch.setattr(figures_seating, "save", lambda fig, path: figures.append(fig) or path)
    fig_seating_m2({}, tmp_path / "seating.png")
    [fig] = figures
    yield fig.axes[0]
    plt.close(fig)


def test_drawing_fills_exactly_the_occupied_seats(drawn: Axes) -> None:
    cushions = [
        p
        for p in drawn.patches
        if isinstance(p, Rectangle)
        and (p.get_width(), p.get_height()) == (SEAT_DEPTH_M, SEAT_WIDTH_M)
    ]
    assert len(cushions) == len(SEAT_ROW_X_M) * len(SEAT_COLUMN_Y_M)
    filled = {
        (round(p.get_x() + SEAT_DEPTH_M / 2, 6), round(p.get_y() + SEAT_WIDTH_M / 2, 6))
        for p in cushions
        if p.get_facecolor() == to_rgba(TEAL)
    }
    assert filled == {tuple(round(v, 6) for v in seat_position_m(seat)) for seat in M2_SEATS}


def test_drawing_prints_every_seat_name_and_the_mean_station(drawn: Axes) -> None:
    texts = [t.get_text() for t in drawn.texts]
    names = {f"{row}{letter}" for row in range(1, 5) for letter in "ABCD"}
    assert names <= set(texts)
    assert "mean seat station 5.135 m" in texts
    assert texts.count("door") == 2


def test_doors_are_drawn_on_both_cabin_walls_behind_the_last_row(drawn: Axes) -> None:
    doors = [line for line in drawn.lines if tuple(line.get_xdata()) == CABIN_DOOR_M[:2]]
    assert {float(line.get_ydata()[0]) for line in doors} == {-CABIN_WIDTH_M / 2, CABIN_WIDTH_M / 2}
    assert CABIN_DOOR_M[0] >= SEAT_ROW_X_M[-1]
