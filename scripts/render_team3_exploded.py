"""Exploded Team 3 render + screen anchors (JSON) for labelling.

    python -m http.server 8790 --bind 127.0.0.1      # repository root
    python scripts/render_team3_exploded.py [--chrome /path/to/chrome]
"""
import argparse, asyncio, json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presets/team3_rotorcraft/renders"


async def main(base, chrome):
    async with async_playwright() as p:
        kw = dict(headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        if chrome:
            kw["executable_path"] = chrome
        b = await p.chromium.launch(**kw)
        pg = await b.new_page(viewport={"width": 1800, "height": 1250})
        await pg.goto(f"{base}/presets/team3_rotorcraft/index.html?view=iso&export=1&explode=1", wait_until="load")
        await pg.wait_for_function("window.__T3 && window.__T3.ready", timeout=90000)
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=str(OUT / "team3_exploded_raw.png"))
        anchors = await pg.evaluate("window.__T3.anchors")
        (OUT / "team3_exploded_anchors.json").write_text(json.dumps(anchors, indent=1))
        print(anchors)
        await b.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8790")
    ap.add_argument("--chrome", default=None)
    a = ap.parse_args()
    asyncio.run(main(a.base, a.chrome))
