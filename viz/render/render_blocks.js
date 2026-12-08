// Render the Sunumatik rotorcraft kit blocks used in the design-review deck.
//
// Usage (from the repository root, Playwright with Chromium installed):
//   node viz/render/render_blocks.js            -> writes assets/renders/kit_*.png
//   node viz/render/render_blocks.js kit_mgb    -> only the named renders
//
// Files are served to the page through page.route (no HTTP server). The kit is a
// light-twin class model (rotor 11.0 m, skids); the renders illustrate systems
// and are not Team 3 geometry (see viz/README.md).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const VIZ = path.resolve(__dirname, '..');
const OUT = path.resolve(VIZ, '..', 'assets', 'renders');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const JOBS = {
  kit_cockpit: 'blok=kokpit&gizle=koltuklar&hedef=2.45,0,1.25&yon=-1,0.18,0.45&mesafe=3.6&fov=38',
  kit_cabin: 'blok=kokpit&yon=-1,0.45,0.7',
  kit_engines: 'blok=kaporta-motor&acik=1&yon=0.8,-1,0.7',
  kit_mgb: 'blok=mgb&yon=0.9,-1,0.5',
  kit_rotor_head: 'blok=rotor-basligi&yon=1,-1.1,0.45&pay=0.75',
  kit_helicopter: 'blok=heli&yon=1,-1.25,0.4&pay=0.62',
};

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 1.3 });
  await page.route('http://kit.local/**', async (route) => {
    const file = path.join(VIZ, decodeURIComponent(new URL(route.request().url()).pathname));
    if (!file.startsWith(VIZ) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
    return route.fulfill({ status: 200, body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
  });
  page.on('pageerror', (e) => { throw e; });
  const only = process.argv.slice(2);
  for (const [name, query] of Object.entries(JOBS).filter(([n]) => !only.length || only.includes(n))) {
    await page.goto(`http://kit.local/render/render.html?${query}`);
    await page.waitForFunction(() => window.__ok, null, { timeout: 90000 });
    await page.waitForTimeout(500);
    const clip = await page.evaluate(() => window.__clip);
    await page.screenshot({ path: path.join(OUT, `${name}.png`), omitBackground: true, clip });
    console.log(name);
  }
  await browser.close();
})();
