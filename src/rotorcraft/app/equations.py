"""Native PowerPoint equations: LaTeX -> OMML (pandoc) with a PNG fallback.

PowerPoint stores an equation as an ``mc:AlternateContent`` text box whose
``a14:m`` child holds Office Math (OMML); viewers without math support use
the ``mc:Fallback`` picture. The OMML comes from pandoc's LaTeX reader
(texmath); runs get DrawingML properties (Cambria Math, size, colour) as
PowerPoint expects. The fallback picture is rendered with Matplotlib mathtext.
"""

import copy
import hashlib
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from lxml import etree

__all__ = ["EquationRenderer"]

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
A14_NS = "http://schemas.microsoft.com/office/drawing/2010/main"
_EMU_PER_IN = 914400
_DPI = 300


def _pandoc_omml(latex: list[str]) -> list[etree._Element]:
    """Convert display equations to OMML ``m:oMathPara`` elements, in order."""
    if shutil.which("pandoc") is None:
        raise RuntimeError("pandoc is required for native equations")
    with tempfile.TemporaryDirectory() as tmp:
        md, docx = Path(tmp) / "eq.md", Path(tmp) / "eq.docx"
        md.write_text("\n\n".join(f"$${tex}$$" for tex in latex), encoding="utf-8")
        subprocess.run(["pandoc", str(md), "-o", str(docx)], check=True)
        with zipfile.ZipFile(docx) as zf:
            root = etree.fromstring(zf.read("word/document.xml"))
    paras = root.findall(f".//{{{M_NS}}}oMathPara")
    if len(paras) != len(latex):
        raise RuntimeError(f"pandoc returned {len(paras)} equations for {len(latex)} inputs")
    return paras


def _style_runs(para: etree._Element, size_pt: float, color: str) -> etree._Element:
    """Left-justify the paragraph and give every run DrawingML properties."""
    out = copy.deepcopy(para)
    for jc in out.iter(f"{{{M_NS}}}jc"):
        jc.set(f"{{{M_NS}}}val", "left")
    for run in out.iter(f"{{{M_NS}}}r"):
        sty = run.find(f"{{{M_NS}}}rPr/{{{M_NS}}}sty")
        upright = sty is not None and sty.get(f"{{{M_NS}}}val") == "p"
        rpr = etree.Element(
            f"{{{A_NS}}}rPr", lang="en-US", sz=str(int(size_pt * 100)), i="0" if upright else "1"
        )
        fill = etree.SubElement(rpr, f"{{{A_NS}}}solidFill")
        etree.SubElement(fill, f"{{{A_NS}}}srgbClr", val=color)
        etree.SubElement(
            rpr,
            f"{{{A_NS}}}latin",
            typeface="Cambria Math",
            panose="02040503050406030204",
            pitchFamily="18",
            charset="0",
        )
        index = 1 if run.find(f"{{{M_NS}}}rPr") is not None else 0
        run.insert(index, rpr)
    return out


def _render_png(latex: str, path: Path, size_pt: float, color: str) -> tuple[float, float]:
    """Render the fallback picture; return its size in inches."""
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(
        0.0,
        0.0,
        f"${latex.replace(chr(92) + 'frac', chr(92) + 'dfrac')}$",
        fontsize=size_pt,
        color=f"#{color}",
    )
    fig.savefig(path, dpi=_DPI, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    with path.open("rb") as fh:
        fh.seek(16)
        w, h = int.from_bytes(fh.read(4), "big"), int.from_bytes(fh.read(4), "big")
    return w / _DPI, h / _DPI


class EquationRenderer:
    """Batch-convert the deck's equations and place them on slides."""

    def __init__(
        self, latex: list[str], work_dir: Path, size_pt: float = 16.0, color: str = "07294E"
    ) -> None:
        self.size_pt, self.color, self.work_dir = size_pt, color, work_dir
        work_dir.mkdir(parents=True, exist_ok=True)
        self._omml = dict(zip(latex, _pandoc_omml(latex), strict=True))

    def add(
        self, slide: object, latex: str, x_in: float, y_in: float, size_pt: float | None = None
    ) -> float:
        """Add one equation at (x, y) inches; return its height in inches."""
        size = size_pt or self.size_pt
        png = self.work_dir / f"eq_{hashlib.sha1(f'{latex}|{size}'.encode()).hexdigest()[:12]}.png"
        w_in, h_in = _render_png(latex, png, size, self.color)
        part = slide.part  # type: ignore[attr-defined]
        _, rid = part.get_or_add_image_part(str(png))
        shape_id = slide.shapes._next_shape_id  # type: ignore[attr-defined]
        para = _style_runs(self._omml[latex], size, self.color)
        xml = _alternate_content(shape_id, rid, x_in, y_in, w_in, h_in, size)
        node = etree.fromstring(xml)
        ap = node.find(f".//{{{A14_NS}}}m/..")
        ap.find(f"{{{A14_NS}}}m").append(para)
        slide.shapes._spTree.append(node)  # type: ignore[attr-defined]
        return h_in


def _alternate_content(
    shape_id: int, rid: str, x: float, y: float, w: float, h: float, size: float
) -> str:
    """XML of an equation text box with a picture fallback."""
    off = f'<a:off x="{int(x * _EMU_PER_IN)}" y="{int(y * _EMU_PER_IN)}"/>'
    ext = f'<a:ext cx="{int(w * _EMU_PER_IN)}" cy="{int(h * _EMU_PER_IN)}"/>'
    nv = (
        f'<p:nvSpPr><p:cNvPr id="{shape_id}" name="Equation {shape_id}"/>'
        '<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
    )
    geom = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    return (
        f'<mc:AlternateContent xmlns:mc="{MC_NS}" xmlns:p="{P_NS}" '
        f'xmlns:a="{A_NS}" xmlns:r="{R_NS}">'
        f'<mc:Choice xmlns:a14="{A14_NS}" Requires="a14"><p:sp>{nv}'
        f"<p:spPr><a:xfrm>{off}{ext}</a:xfrm>{geom}<a:noFill/></p:spPr>"
        '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" '
        'rtlCol="0" anchor="t">'
        "<a:spAutoFit/></a:bodyPr><a:lstStyle/>"
        f'<a:p><a14:m/><a:endParaRPr lang="en-US" sz="{int(size * 100)}" dirty="0"/></a:p>'
        "</p:txBody></p:sp>"
        f"</mc:Choice><mc:Fallback><p:sp>{nv}"
        f"<p:spPr><a:xfrm>{off}{ext}</a:xfrm>{geom}"
        f'<a:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch>'
        "</a:blipFill></p:spPr>"
        '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p>'
        "</p:txBody></p:sp>"
        "</mc:Fallback></mc:AlternateContent>"
    )
