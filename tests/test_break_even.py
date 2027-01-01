"""Break-even of the manufacturer: hand calculations, limits and invalid input."""

import math
import re
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from rotorcraft.common.constants import (
    DEVELOPMENT_COST_RANGE_USD_2025,
    DEVELOPMENT_COST_USD_2025,
    PROFIT_MARKUPS,
)
from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.core.cost import break_even_aircraft, profit_per_aircraft_usd
from rotorcraft.io.results import read_json

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ("design_b/06-performance.tex", "design_b_performance/07-operations.tex")

PRICES = st.floats(1e5, 1e9)
MARKUPS = st.floats(0.01, 2.0)


def test_profit_by_hand() -> None:
    # price 33 = cost 30 + 10 % of it, so the profit is 3
    assert profit_per_aircraft_usd(33.0e6, 0.10) == pytest.approx(3.0e6, rel=1e-12)  # rounding
    # price 30 = cost 25 + 20 % of it
    assert profit_per_aircraft_usd(30.0e6, 0.20) == pytest.approx(5.0e6, rel=1e-12)  # rounding


def test_break_even_by_hand() -> None:
    # profit 3 million per sale: 900 million need 300 sales, one dollar more needs 301
    assert break_even_aircraft(900.0e6, 33.0e6, 0.10) in (300, 301)  # 33/1.1 is not exact
    assert break_even_aircraft(899.0e6, 33.0e6, 0.10) == 300
    assert break_even_aircraft(901.0e6, 33.0e6, 0.10) == 301
    assert break_even_aircraft(0.0, 33.0e6, 0.10) == 0
    assert break_even_aircraft(1.0, 33.0e6, 0.10) == 1


def test_assumptions_of_the_report() -> None:
    low, high = DEVELOPMENT_COST_RANGE_USD_2025
    assert 0.0 < low < DEVELOPMENT_COST_USD_2025 < high
    assert PROFIT_MARKUPS == (0.10, 0.20)  # the two values named in the design review


@pytest.mark.parametrize("price", [0.0, -1.0, math.nan, math.inf])
def test_profit_rejects_bad_price(price: float) -> None:
    with pytest.raises(ModelInputError, match="price"):
        profit_per_aircraft_usd(price, 0.10)


@pytest.mark.parametrize("markup", [0.0, -0.1, math.nan, math.inf])
def test_profit_rejects_bad_markup(markup: float) -> None:
    with pytest.raises(ModelInputError, match="markup"):
        profit_per_aircraft_usd(30.0e6, markup)


@pytest.mark.parametrize("development", [-1.0, math.nan, math.inf])
def test_break_even_rejects_bad_development_cost(development: float) -> None:
    with pytest.raises(ModelInputError, match="development"):
        break_even_aircraft(development, 30.0e6, 0.10)


@pytest.mark.parametrize("bad", [(0.0, 0.10), (30.0e6, 0.0)])
def test_break_even_rejects_bad_price_and_markup(bad: tuple[float, float]) -> None:
    with pytest.raises(ModelInputError):
        break_even_aircraft(1.0e9, *bad)


@given(PRICES, MARKUPS)
def test_profit_is_below_the_price_and_cost_plus_profit_is_the_price(p: float, m: float) -> None:
    profit = profit_per_aircraft_usd(p, m)
    assert 0.0 < profit < p
    assert (p - profit) * (1.0 + m) == pytest.approx(p, rel=1e-12)  # rounding only


@given(PRICES, st.floats(0.01, 1.0), st.floats(0.01, 1.0))
def test_larger_markup_gives_more_profit(p: float, a: float, b: float) -> None:
    low, high = sorted((a, b))
    assert profit_per_aircraft_usd(p, low) <= profit_per_aircraft_usd(p, high)


@given(st.floats(0.0, 1e11), PRICES, MARKUPS)
def test_break_even_number_pays_and_one_less_does_not(d: float, p: float, m: float) -> None:
    n, profit = break_even_aircraft(d, p, m), profit_per_aircraft_usd(p, m)
    slack = 1e-9 * max(d, profit)  # the quotient is rounded in its last digits
    assert n * profit >= d - slack
    assert n == 0 or (n - 1) * profit < d + slack


@given(st.floats(0.0, 1e11), st.floats(0.0, 1e11), PRICES, MARKUPS)
def test_more_development_never_needs_fewer_sales(a: float, b: float, p: float, m: float) -> None:
    low, high = sorted((a, b))
    assert break_even_aircraft(low, p, m) <= break_even_aircraft(high, p, m)


@pytest.mark.parametrize("name", REPORTS)
def test_design_b_reports_state_the_break_even_of_the_stored_price(name: str) -> None:
    review = read_json(ROOT / "assets" / "design_b.json")["review"]
    price, aircraft = review["cost"]["price_2025"], review["fleet"]["calm"]["aircraft"]
    text = (ROOT / "docs" / "reports" / name).read_text(encoding="utf-8")
    text = re.sub(r"\s+", " ", text.replace("~", " ").replace("\\%", "%"))
    fleets = []
    for markup in PROFIT_MARKUPS:
        profit = profit_per_aircraft_usd(price, markup) / 1e6
        sales = break_even_aircraft(DEVELOPMENT_COST_USD_2025, price, markup)
        assert (
            f"With {100 * markup:.0f} % profit" in text or f"with {100 * markup:.0f} % it" in text
        )
        assert f"brings {profit:.1f} million and {sales} sales" in text
        fleets.append(-(-sales // aircraft))  # whole fleets, rounded up
    assert f"this is {fleets[0]} or {fleets[1]} fleets of this size" in text
    low, high = (x / 1e9 for x in DEVELOPMENT_COST_RANGE_USD_2025)
    assert f"cost {DEVELOPMENT_COST_USD_2025 / 1e9:.1f} billion dollars" in text
    assert f"for {low:.1f} and {high:.1f} billion" in text
    day = review["cost"]["maintenance_2025_per_day"] + review["cost"]["fuel_2025_per_day"]
    assert f"{round(day, -3):,.0f}" in text and f"{day * 365 / 1e6:.0f} million per year" in text
