"""Typeset the group and the individual report with LaTeX.

The sources in ``docs/reports`` are copied to a build folder together with the bibliography and
the figures they name, so the same folder also works as an Overleaf project (written as a ZIP).
Needs ``latexmk`` and ``biber`` (TeX Live) on the path.
"""

import re
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

__all__ = ["build_reports", "figure_names"]


def figure_names(sources: Sequence[Path]) -> set[str]:
    r"""Names used in ``\fig``, ``\sheet`` and ``\includegraphics`` (without a file suffix)."""
    text = "\n".join(re.sub(r"(?<!\\)%.*", "", p.read_text(encoding="utf-8")) for p in sources)
    return set(re.findall(r"\\(?:fig|sheet|includegraphics)\s*(?:\[[^\]]*\])?\{([\w-]+)\}", text))


def build_reports(source: Path, bibliography: Path, pictures: Sequence[Path], out: Path) -> Path:
    """Write the report PDFs and the LaTeX ZIP to ``out``.

    ``pictures`` are the folders searched for each figure, vector PDF first. Raises
    ``FileNotFoundError`` for a missing figure and ``RuntimeError`` for a reference or a
    citation that LaTeX could not resolve.
    """
    stage = out / "latex"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(source, stage)
    shutil.copy(bibliography, stage / "references.bib")
    (stage / "figures").mkdir()
    for name in sorted(figure_names(list(source.rglob("*.tex")))):
        found = [
            f / f"{name}{s}" for s in (".pdf", ".png", ".jpg") for f in pictures
            if (f / f"{name}{s}").exists()
        ]  # fmt: skip
        if not found:
            raise FileNotFoundError(f"report figure '{name}' is in none of the picture folders")
        shutil.copy(found[0], stage / "figures")
    shutil.make_archive(str(out / "Team3_Reports_LaTeX"), "zip", stage)
    for main in sorted(stage.glob("Team3_*.tex")):
        subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "-silent",
             f"-outdir={out.resolve()}", main.name],
            cwd=stage, check=True, stdout=subprocess.DEVNULL,
        )  # fmt: skip
        log = (out / f"{main.stem}.log").read_text(encoding="latin-1")
        missing = re.findall(r"(?:Reference|Citation) [`'][^']+' .{0,40}undefined", log)
        if missing:
            raise RuntimeError(f"{main.name}: {missing}")
    return out
