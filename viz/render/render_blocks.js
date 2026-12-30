// Render the Sunumatik kit blocks and the Team 3 model used in the design-review deck.
//
// Usage (from the repository root, Playwright with Chromium installed):
//   python -m rotorcraft.app.cli geometry       -> output/team3_geometry.json (Team 3 renders)
//   node viz/render/render_blocks.js            -> writes assets/renders/{kit,team3}_*.png
//   node viz/render/render_blocks.js kit_mgb    -> only the named renders
// In a query, yazi is the label size in pixels; it must stay readable at the printed width.
// TEAM3_GEOMETRY and TEAM3_RENDERS replace the input file and the output folder (design studies).
//
// Files are served to the page through page.route (no HTTP server). kit_* renders are a
// light-twin class model (rotor 11.0 m, skids) that illustrates systems; team3_* renders are
// built from the Team 3 constants (see viz/README.md).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const VIZ = path.resolve(__dirname, '..');
const OUT = path.resolve(process.env.TEAM3_RENDERS || path.join(VIZ, '..', 'assets', 'renders'));
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const JOBS = {
  kit_cockpit: 'blok=kokpit&gizle=koltuklar&hedef=2.45,0,1.25&yon=-1,0.18,0.45&mesafe=3.6&fov=38',
  kit_cabin: 'blok=kokpit&yon=-1,0.45,0.7',
  kit_engines: 'blok=kaporta-motor&acik=1&yon=0.8,-1,0.7',
  kit_mgb: 'blok=mgb&yon=0.9,-1,0.5',
  kit_rotor_head: 'blok=rotor-basligi&yon=1,-1.1,0.45&pay=0.75',
  kit_helicopter: 'blok=heli&yon=1,-1.25,0.4&pay=0.62',
  team3_exterior: 'model=team3&blok=dis&yon=-0.9,-1,0.42&pay=0.78',
  team3_aft: 'model=team3&blok=dis&yon=0.9,1,0.5&pay=0.78',
  team3_top: 'model=team3&blok=dis&yon=0,-0.0001,1&pay=0.95&fov=6',
  team3_cutaway: 'model=team3&blok=kesit&yon=0.15,-1,0.55&pay=0.82&yazi=21',
  team3_blade: 'model=team3&blok=pala&yon=0,-0.25,1&pay=1.05&fov=20',
  team3_fuel: 'model=team3&sistem=yakit&yon=-0.75,-1,0.75&hedef=6.9,0,2.0&mesafe=11.5&yazi=26',
  team3_hydraulic: 'model=team3&sistem=hidrolik&yon=-0.55,-1,0.7&hedef=8.8,0,2.6&mesafe=22&yazi=26',
  team3_controls: 'model=team3&sistem=kumanda&yon=-0.55,-1,0.6&hedef=8.8,0,2.6&mesafe=22&yazi=26',
  team3_cockpit: 'model=team3&sistem=kokpit&yon=1,0.25,0.62&hedef=1.55,0,1.75&mesafe=3.4&fov=38&yazi=26',
  team3_gear_down: 'model=team3&sistem=inis-acik&yon=-0.12,-1,0.16&pay=0.85&yazi=34',
  team3_gear_up: 'model=team3&sistem=inis-kapali&yon=-0.12,-1,0.16&pay=0.85&yazi=34',
  team3_ditching: 'model=team3&sistem=deniz&yon=-0.85,-1,0.5&pay=0.62&yazi=24',
};
const GEO = path.resolve(process.env.TEAM3_GEOMETRY || path.join(VIZ, '..', 'output', 'team3_geometry.json'));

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
    if (name.startsWith('team3')) await page.addInitScript(`window.__geo = ${fs.readFileSync(GEO, 'utf8')};`);
    await page.goto(`http://kit.local/render/render.html?${query}`);
    await page.waitForFunction(() => window.__ok, null, { timeout: 90000 });
    await page.waitForTimeout(500);
    const { clip, problems } = await page.evaluate(() => ({ clip: window.__clip, problems: window.__sorun }));
    if (problems.length) { console.error(`${name}: ${problems.join('; ')}`); process.exitCode = 1; }
    await page.screenshot({ path: path.join(OUT, `${name}.png`), omitBackground: true, clip });
    console.log(name);
  }
  await browser.close();
})();
