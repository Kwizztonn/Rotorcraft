"""Calculate Design B completely: everything that exists for the main design Rev4.0 (ADR 0036).

Run: ``python scripts/design_b.py`` (about 30 min on four cores). It writes the full results to
``output/design_b/*.json`` (not versioned) and the condensed ones to ``assets/design_b.json``.
``--part`` repeats one part only: ``review``, ``audit``, ``stabiliser`` or ``rotors``.

Design B is the ``matched`` case of ``scripts/engine_alternative.py``: two RTM322-01/9A with the
C3098 ratings and the rotor matched to them. That script leaves out the studies that surround
the main design; this one repeats them around Design B. Every job runs in its own process, which
changes the constants before the first import of ``rotorcraft.core``; the package is not touched.
"""

import argparse
import json
import logging
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from multiprocessing import get_context
from types import ModuleType
from typing import TYPE_CHECKING, Any

from engine_alternative import (
    _GRID,
    AIRFRAME,
    CASES,
    ROOT,
    ROTOR,
    ROTORS,
    RTM322,
    apply,
    compact,
    rotor_result,
)

import rotorcraft.common.constants as const

if TYPE_CHECKING:
    from rotorcraft.core.sizing import Design

ASSET = ROOT / "assets" / "design_b.json"
FULL = ROOT / "output" / "design_b"
PARTS = ("review", "audit", "stabiliser", "rotors")
_STORED = ("input_audit", "review", "rotors", "stabiliser_full", "stabiliser_study")
_WORKERS = 4
# The fuel law of the CT7 family with the continuous power of the RTM322 (same consumption)
_FUEL = {
    "FUEL_FLOW_INTERCEPT_KG_H": const.FUEL_FLOW_INTERCEPT_KG_H
    * RTM322.mcp_kw
    / const.CT7_8A6_MCP_KW
}
# Stabiliser of 4.0 m^2 as on the main design, on the tail that sits 0.37 m further aft; its mass
# moves the fuselage group from 6.975 m. Its spar frame is that of the main design, moved aft too.
_STABILISER = {
    "HORIZONTAL_TAIL_LE_X_M": 14.636,
    "STRUCTURE_FRAMES_M": AIRFRAME["STRUCTURE_FRAMES_M"],
}
_GROUP_X_M = {0: 7.055}
# Studies around the design point, moved to the rotor of Design B
_TRADES: dict[str, dict[str, Any]] = {
    "review": {
        "_TRADE_RADII_M": (8.0, 8.2, 8.4, 8.58, 8.8),
        "_TRADE_BLADES": ((4, 0.43), (5, 0.43), (6, 0.43), (7, 0.43), (5, 0.516), (4, 0.645)),
        "_TRADE_TWISTS_DEG": (0.0, -8.0, -14.0, -18.0, -20.0, -22.0),
        "_TRADE_RPMS": (216.0, 224.0, 232.0, 240.0, 248.0),
    },
    "rotor_sweep": {
        "_RADII_M": (8.38, 8.48, 8.58),
        "_RPMS": (222.0, 228.0, 232.0, 238.0),
        "_TWISTS_DEG": (-12.0, -16.0, -20.0),
        "_LONG_RADII_M": (8.68, 8.78),
    },
    "advance_ratio": {"_RPM_SWEEP": (224.0, 232.0, 240.0, 248.0, 256.0)},
    # no rotor trim at 12,000 kg and 135 kt: the smaller blade area stalls
    "fuel_audit": {"_CHECK_MASSES_KG": (10300.0, 11000.0)},
}


def set_constants() -> None:
    """Turn the constants of this process into those of Design B."""
    case = CASES["matched"]
    apply(case.constants | _STABILISER | _GRID | _FUEL, case.group_x_m | _GROUP_X_M)


def make_design() -> "Design":
    """Design B; call it after ``set_constants``."""
    from rotorcraft.core.engine import EngineSpec, Powerplant  # noqa: PLC0415
    from rotorcraft.core.sizing import Design  # noqa: PLC0415

    engine = EngineSpec(RTM322.name, RTM322.dry_mass_kg, RTM322.mcp_kw, RTM322.output_rpm)
    return Design(powerplant=Powerplant(engine, RTM322.count))


def _move_studies() -> ModuleType:
    """Centre the study grids on Design B and return the review module."""
    from importlib import import_module  # noqa: PLC0415

    for module, values in _TRADES.items():
        target = import_module(f"rotorcraft.core.{module}")
        for name, value in values.items():
            if not hasattr(target, name):
                raise AttributeError(name)
            setattr(target, name, value)
    from rotorcraft.core import point_performance as point  # noqa: PLC0415
    from rotorcraft.core import review, trade_studies  # noqa: PLC0415
    from rotorcraft.core.engine_options import (  # noqa: PLC0415
        OPTIONS,
        EngineOption,
        engine_options_review,
    )

    # 210 kt is beyond the trim limit of this rotor at 1,830 m
    point._CURVE_KT = point._CURVE_KT[:-1]
    trade_studies._waterfall = lambda _: []  # history of the main design
    options = (EngineOption(**asdict(RTM322)), *OPTIONS)
    review.engine_options_review = lambda design: engine_options_review(design, options)
    return review


def run_review_b() -> dict[str, Any]:
    """Complete review with every study around the design point."""
    set_constants()
    result: dict[str, Any] = _move_studies().run_review(make_design())
    return result


def run_audit(name: str) -> dict[str, Any]:
    """One adverse input of ``scripts/input_audit.py`` on Design B."""
    set_constants()
    import input_audit  # noqa: PLC0415  # its factors multiply the constants set above

    return input_audit.run_case(name, make_design)


def run_stabiliser(area_m2: float, aspect: float, review: dict[str, Any]) -> dict[str, Any]:
    """One horizontal stabiliser of ``scripts/stabiliser_study.py`` on Design B."""
    set_constants()
    import stabiliser_study  # noqa: PLC0415

    return stabiliser_study.study_case(area_m2, aspect, review, make_design)


def run_stabiliser_full(review: dict[str, Any]) -> list[dict[str, Any]]:
    """Complete review of Design B with the stabiliser of 5.0 m^2."""
    set_constants()
    import stabiliser_study  # noqa: PLC0415

    def prepared_design() -> "Design":
        # after the change of the area: the core copies the constants when it is imported
        module = _move_studies()
        for study in ("fuel_audit", "blade_study", "trade_studies", "engine_options_review"):
            setattr(module, study, lambda *_: None)  # not part of the comparison
        from rotorcraft.core import point_performance as point  # noqa: PLC0415

        point._CURVE_KT = point._CURVE_KT[:-1]  # no trim at 205 kt with the added drag
        return make_design()

    return stabiliser_study.full_case(*stabiliser_study.FULL_CASE, review, prepared_design)


def run_rotor_b(rotor: dict[str, Any]) -> dict[str, Any]:
    """One rotor around the chosen one, on the airframe of Design B."""
    case = CASES["matched"]
    arm = {"TAIL_ARM_M": rotor["MR_RADIUS_M"] + AIRFRAME["TAIL_ARM_M"] - ROTOR["MR_RADIUS_M"]}
    apply(case.constants | _STABILISER | rotor | arm | _FUEL, case.group_x_m | _GROUP_X_M)
    return rotor_result(rotor)


def run_engine_only() -> dict[str, Any]:
    """Size the main design with the RTM322 only: what is missing without the new rotor."""
    from rotorcraft.core.engine_options import EngineOption, engine_options_review  # noqa: PLC0415
    from rotorcraft.core.sizing import Design  # noqa: PLC0415

    return engine_options_review(Design(), [EngineOption(**asdict(RTM322))])[0]


def _write(data: object, name: str) -> None:
    from rotorcraft.io.results import write_json  # noqa: PLC0415

    write_json({"data": data}, FULL / f"{name}.json")


def main() -> None:
    """Run the parts and write the condensed data."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=PARTS, action="append")
    parser.add_argument("--workers", type=int, default=_WORKERS)
    args = parser.parse_args()
    parts = args.part or PARTS
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    from input_audit import CASES as INPUTS  # noqa: PLC0415
    from stabiliser_study import CASES as TAILS  # noqa: PLC0415

    with ProcessPoolExecutor(args.workers, get_context("spawn"), max_tasks_per_child=1) as pool:
        review = pool.submit(run_review_b) if "review" in parts else None
        audit = [pool.submit(run_audit, name) for name in INPUTS] if "audit" in parts else None
        if "rotors" in parts:
            rotors = [pool.submit(run_rotor_b, rotor) for rotor in ROTORS]
            only = pool.submit(run_engine_only)
            data = {"engine_only": only.result(), "rotors": [job.result() for job in rotors]}
            _write(data, "rotors")
            logging.info("rotors written")
        if review is not None:
            _write(review.result(), "review")
            logging.info("review written")
        if "stabiliser" in parts:
            data = json.loads((FULL / "review.json").read_text(encoding="utf-8"))["data"]
            tails = [pool.submit(run_stabiliser, *case, data) for case in TAILS]
            full = pool.submit(run_stabiliser_full, data)
            _write([job.result() for job in tails], "stabiliser_study")
            _write(full.result(), "stabiliser_full")
            logging.info("stabiliser written")
        if audit is not None:
            _write([job.result() for job in audit], "input_audit")
            logging.info("audit written")
    files = [file for name in _STORED if (file := FULL / f"{name}.json").exists()]
    merged = {f.stem: json.loads(f.read_text(encoding="utf-8"))["data"] for f in files}
    ASSET.write_text(json.dumps(compact(merged), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
