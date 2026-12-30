"""Input audit: every input of the core has a source or a verdict, and the sweep starts frozen."""

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

import rotorcraft.common.constants as const

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "src" / "rotorcraft" / "common" / "constants.py"
DOC = ROOT / "docs" / "input-audit.md"
NAME = re.compile(r"[A-Z][A-Z0-9_]{2,}")


def unsourced(text: str, keys: set[str]) -> set[str]:
    """Constants without a bibliography key in their comment block, lines or section header.

    shortcut: a key in a section header covers the whole section, tighten if a section mixes them.
    """
    found, lines, section, block = set(), text.splitlines(), "", ""
    for i, line in enumerate(lines):
        if line.startswith("# ---"):
            section, block = line, ""
        elif line.startswith("#"):
            block += line
        elif match := re.match(rf"({NAME.pattern}) = ", line):
            body = line
            for more in lines[i + 1 :]:
                if body.count("(") + body.count("{") <= body.count(")") + body.count("}"):
                    break
                body += more
            if not any(key in section + block + body for key in keys):
                found.add(match[1])
            block = ""
        elif not line:
            block = ""
    return found


def bib_keys() -> set[str]:
    return set(re.findall(r"@\w+\{([^,]+),", (ROOT / "docs" / "references.bib").read_text("utf-8")))


@pytest.fixture(scope="module")
def audit() -> ModuleType:
    spec = importlib.util.spec_from_file_location("input_audit", ROOT / "scripts/input_audit.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parser_finds_only_the_unsourced_constant() -> None:
    text = (
        "# --- A ---\n# from [Key1]\nAAA = 1.0\nBBB = 2.0\nCCC = (\n    3.0,  # [Key1]\n)\n"
        "# --- B [Key1] ---\nDDD = 4.0\n"
    )
    assert unsourced(text, {"Key1"}) == {"BBB"}


def test_every_unsourced_core_input_has_a_verdict() -> None:
    core = " ".join(p.read_text("utf-8") for p in (ROOT / "src/rotorcraft/core").glob("*.py"))
    used = set(NAME.findall(core))
    listed = set(re.findall(r"`([A-Z][A-Z0-9_]+)`", DOC.read_text("utf-8")))
    assert unsourced(SOURCE.read_text("utf-8"), bib_keys()) & used - listed == set()
    assert {name for name in listed if not hasattr(const, name)} == set()


def test_document_cites_only_known_sources() -> None:
    cited = set(re.findall(r"\b([A-Z][A-Za-z]+(?:19|20)\d{2})\b", DOC.read_text("utf-8")))
    assert cited - bib_keys() == set()


def test_cases_start_with_the_design_and_name_real_constants(audit: ModuleType) -> None:
    assert next(iter(audit.CASES.items())) == ("base", {})
    names = {name for case in audit.CASES.values() for name in case} - {"extra_empty_kg"}
    assert {name for name in names if not hasattr(const, name)} == set()


def test_committed_results_match_the_cases_and_the_frozen_design(audit: ModuleType) -> None:
    rows = json.loads((ROOT / "assets/input_audit.json").read_text("utf-8"))
    assert [r["case"] for r in rows] == list(audit.CASES)
    for row in rows:
        # the same arithmetic on another machine: round-off only
        assert row["constants"] == pytest.approx(audit.CASES[row["case"]], rel=1e-12)
    # the frozen Rev4.0 mass of tests/test_sizing.py; the same solver gives it to 1e-3 kg
    assert rows[0]["mgw_kg"] == pytest.approx(9669.541032587302, abs=1e-3)


def test_inputs_that_break_a_requirement_alone() -> None:
    # Rev4.0: 13.5 kW of OEI hover margin, so 9 cases fail (Rev3.9: 17 kW and 8 cases, ADR 0034);
    # the ninth is accessories 60 kW with -3.3 kW
    rows = json.loads((ROOT / "assets/input_audit.json").read_text("utf-8"))
    broken = {
        r["case"]
        for r in rows
        if r["m2_margin_kg"] < 0.0 or r["oei_hover_margin_kw"] < 0.0 or r["yaw_margin"] < 0.0
    }
    assert broken == {
        "kappa hover +5 %",
        "hover download 7 %",
        "driveline efficiency 0.95",
        "accessories 60 kW",
        "profile drag CD0 +10 %",
        "fuel flow x 1.112 (GE part power)",
        "empty mass +100 kg",
        "fixed systems at the top of the NDARC range",
        "tail-rotor FM 0.63",
    }
    assert [r["case"] for r in rows if r["m2_margin_kg"] < 0.0] == [
        "fuel flow x 1.112 (GE part power)"
    ]
