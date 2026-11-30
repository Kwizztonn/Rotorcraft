"""JSON round trip of NumPy data."""

import numpy as np

from rotorcraft.io.results import read_json, write_json


def test_round_trip(tmp_path):
    data = {"a": np.float64(1.5), "b": np.arange(3.0), "c": {"d": [1, 2]}}
    path = tmp_path / "r.json"
    write_json(data, path)
    assert read_json(path) == {"a": 1.5, "b": [0.0, 1.0, 2.0], "c": {"d": [1, 2]}}
