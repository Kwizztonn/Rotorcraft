"""Render the Team 3 aircraft from presets/team3_rotorcraft with headless Chrome (WebGL via SwiftShader).

    python -m http.server 8790 --bind 127.0.0.1      # repository root, separate terminal
    pip install playwright && python scripts/render_team3.py [--chrome /path/to/chrome]

Writes presets/team3_rotorcraft/renders/team3_<view>.png, cropped to the aircraft.
"""
import argparse, asyncio
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presets/team3_rotorcraft/renders"
VIEWS = ["iso", "side", "top", "front", "rear"]
BG = np.array([242, 244, 246])


def crop(path, margin=30, thr=18):
    im = Image.open(path).convert("RGB")
    mask = np.abs(np.asarray(im).astype(int) - BG).sum(2) > thr
    ys, xs = np.where(mask)
    im.crop((max(0, xs.min() - margin), max(0, ys.min() - margin),
             min(im.width, xs.max() + margin), min(im.height, ys.max() + margin))).save(path)


async def main(base, chrome):
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        kw = dict(headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        if chrome:
            kw["executable_path"] = chrome
        b = await p.chromium.launch(**kw)
        for v in VIEWS:
            pg = await b.new_page(viewport={"width": 1800, "height": 1100})
            await pg.goto(f"{base}/presets/team3_rotorcraft/index.html?view={v}&export=1", wait_until="load")
            await pg.wait_for_function("window.__T3 && window.__T3.ready", timeout=60000)
            await pg.wait_for_timeout(1500)
            out = OUT / f"team3_{v}.png"
            await pg.screenshot(path=str(out))
            crop(out)
            print("wrote", out)
            await pg.close()
        await b.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8790")
    ap.add_argument("--chrome", default=None)
    a = ap.parse_args()
    asyncio.run(main(a.base, a.chrome))
