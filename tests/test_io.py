"""JSON round trip of NumPy data and the tabulated airfoil sections."""

import numpy as np
import pytest
from numpy.testing import assert_allclose

from rotorcraft.common.exceptions import ModelInputError
from rotorcraft.io.airfoils import airfoil_loop, read_airfoil
from rotorcraft.io.results import read_json, write_json


def test_round_trip(tmp_path):
    data = {"a": np.float64(1.5), "b": np.arange(3.0), "c": {"d": [1, 2]}}
    path = tmp_path / "r.json"
    write_json(data, path)
    assert read_json(path) == {"a": 1.5, "b": [0.0, 1.0, 2.0], "c": {"d": [1, 2]}}


def test_airfoil_loops_reproduce_the_published_section_data() -> None:
    # geometry of the two UH-60A sections: t/c about 9.5 % (SC1095) and 9.4 % (SC1094 R8), camber
    # 0.8 % and 2.1 % of the tabulated points; abs 1e-3 covers the 200-point resampling
    for name, thickness, camber in (("SC1095", 0.0950, 0.0081), ("SC1094 R8", 0.0940, 0.0212)):
        loop = np.array(airfoil_loop(name, 200))
        assert len(loop) == 399
        upper, lower = loop[:200][::-1], loop[199:]
        assert_allclose(upper[:, 0], lower[:, 0], atol=1e-12)  # same cosine stations, round-off
        assert np.max(upper[:, 1] - lower[:, 1]) == pytest.approx(thickness, abs=1e-3)
        assert np.max(0.5 * (upper[:, 1] + lower[:, 1])) == pytest.approx(camber, abs=1e-3)
        assert loop[0, 1] > loop[-1, 1]  # thin blunt trailing edge, upper point first


def test_airfoil_table_first_rows_match_the_report() -> None:
    # [Bousman2003, Table 1], first rows of SC1095
    assert_allclose(read_airfoil("SC1095")[1], [0.0001, 0.00147, 0.0001, -0.00112], atol=0)


def test_airfoil_reader_rejects_bad_input() -> None:
    with pytest.raises(ModelInputError, match="NACA0012"):
        read_airfoil("NACA0012")
    with pytest.raises(ModelInputError, match="at least 2"):
        airfoil_loop("SC1095", 1)
