// Check the interactive Team 3 page in Chromium against team3_data.json.
//
// Usage (from the repository root, Playwright with Chromium installed):
//   node viz/team3/check_page.js
// Opens every view through page.route (no HTTP server) and exits 1 on a page error, console error,
// missing file, request to another host, empty canvas, page wider than the screen, a flow read-out
// that differs from the flight table, or a wrong speed or side on the blade tip labels.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const VIZ = path.resolve(__dirname, '..');
const HOST = 'http://kit.local';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const SCREENS = [{ width: 1280, height: 800 }, { width: 390, height: 844 }];
const { geometry, flight, facts } = JSON.parse(fs.readFileSync(path.join(__dirname, 'team3_data.json'), 'utf8'));
const CRUISE = flight.find((r) => Math.abs(r.speed_kt - 165.4) < 0.05);      // long-range cruise row

let failed = 0;
function check(what, ok, detail = '') {
  if (!ok) failed++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}${ok ? '' : `: ${detail}`}`);
}

/** Open the page in a new tab and wait until it has drawn; problems collects what went wrong. */
async function open(browser, query, options) {
  const page = await browser.newPage(options), problems = [];
  page.on('pageerror', (e) => problems.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') problems.push(m.text()); });
  await page.route('**/*', (route) => {
    const url = new URL(route.request().url()), rel = decodeURIComponent(url.pathname).replace(/\/$/, '/index.html');
    const file = path.join(VIZ, rel);
    if (url.protocol === 'data:') return route.continue();
    if (url.origin !== HOST || !file.startsWith(VIZ) || !fs.existsSync(file)) {
      problems.push(`missing ${url.href}`);
      return route.fulfill({ status: 404, body: '' });
    }
    return route.fulfill({ status: 200, body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
  });
  await page.goto(`${HOST}/team3/?${query}`);
  await page.waitForFunction(() => Number(document.documentElement.dataset.frames) > 2, null, { timeout: 30000 })
    .catch(() => problems.push('nothing drawn in 30 s'));
  return { page, problems };
}

/** Share of canvas pixels the model covers and the number of colours in it. */
const canvasContent = (page) => page.evaluate(() => {
  const gl = document.querySelector('#stage canvas'), c = Object.assign(document.createElement('canvas'), { width: 240, height: 200 });
  const g = c.getContext('2d'); g.drawImage(gl, 0, 0, c.width, c.height);
  const px = new Uint32Array(g.getImageData(0, 0, c.width, c.height).data.buffer);
  return { covered: px.filter((p) => p >>> 24 > 127).length / px.length, colours: new Set(px).size };
});

/** Read-out rows against a row of the flight table, to half of the last digit shown. */
async function checkReadout(page, row) {
  const expected = { ...row, thrust_n: row.thrust_n / 1000, reverse: row.mu * geometry.main_rotor.radius };
  const shown = await page.$$eval('#readout dd', (all) => all.map((e) => [e.dataset.key, e.textContent]));
  check(`read-out rows at ${row.speed_kt} kt`, shown.length === 8, `${shown.length} rows`);
  for (const [key, text] of shown) {
    const [number] = text.replace(/,/g, '').match(/-?[\d.]+/), half = 0.5 * 10 ** -(number.split('.')[1]?.length ?? 0);
    check(`${key} at ${row.speed_kt} kt: ${text}`, Math.abs(Number(number) - expected[key]) <= half + 1e-9, `table ${expected[key]}`);
  }
}

/** Tip labels: tip speed plus and minus the flight speed, the faster tip on the starboard side. */
async function checkTips(page, row) {
  const labels = await page.$$eval('.hs-etiket', (all) => all.map((e) => [e.textContent, parseFloat(e.style.top)]));
  const speed = row.speed_kt * 1852 / 3600, tops = [];
  for (const [name, expected] of [['Advancing', facts.tip_speed_m_s + speed], ['Retreating', facts.tip_speed_m_s - speed]]) {
    const [text, top] = labels.find(([t]) => t.startsWith(name)) ?? ['no label', NaN];
    check(`${name.toLowerCase()} tip label`, text === `${name} tip ${expected.toFixed(0)} m/s`, `${text}, expected ${expected}`);
    tops.push(top);
  }
  check('advancing tip on the starboard side', tops[0] < tops[1], tops.join(' and ')); // seen from port: farther is higher
}

(async () => {
  const browser = await chromium.launch();
  for (const viewport of SCREENS) for (const view of ['exterior', 'cutaway', 'exploded', 'flow']) {
    const { page, problems } = await open(browser, `view=${view}`, { viewport });
    const name = `${view} ${viewport.width}x${viewport.height}`;
    const { covered, colours } = await canvasContent(page);
    check(`${name}: canvas shows the model`, covered > 0.02 && colours > 100, `${(100 * covered).toFixed(1)} % covered, ${colours} colours`);
    check(`${name}: button pressed`, await page.getAttribute(`[data-view=${view}]`, 'aria-pressed') === 'true', 'other view');
    check(`${name}: fits the screen width`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'scrolls sideways');
    check(`${name}: no error`, !problems.length, problems.join(' | '));
    await page.close();
  }
  for (const row of [flight[0], CRUISE]) {
    const { page, problems } = await open(browser, `view=flow&kt=${row.speed_kt}`, { viewport: SCREENS[0] });
    await checkReadout(page, row);
    if (row === CRUISE) await checkTips(page, row);
    check(`no error at ${row.speed_kt} kt`, !problems.length, problems.join(' | '));
    await page.close();
  }
  // one tab through the controls: slider, layers, view buttons, keyboard, reduced motion
  const { page, problems } = await open(browser, 'view=flow', { viewport: SCREENS[0], reducedMotion: 'reduce' });
  check('reduced motion starts paused', await page.textContent('#play') === 'Turn the rotors');
  check('body streamlines offered only with data', await page.isVisible('#body-layer') === Boolean(geometry.flow));
  await page.focus('#speed'); await page.keyboard.press('Home');
  check('slider reaches hover', (await page.textContent('#speed-out')).startsWith('0.0 kt'), await page.textContent('#speed-out'));
  await page.keyboard.press('End');
  check('slider ends at the maximum speed', (await page.textContent('#speed-out')).startsWith(`${flight.at(-1).speed_kt.toFixed(1)} kt`), await page.textContent('#speed-out'));
  check('body streamlines drawn at speed only with data', await page.isVisible('#cp-key') === Boolean(geometry.flow));
  for (const view of ['exploded', 'cutaway', 'exterior']) await page.click(`[data-view=${view}]`);
  check('view kept in the address', page.url().includes('view=exterior'), page.url());
  const picture = () => page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => done(document.querySelector('#stage canvas').toDataURL())))));
  const before = await picture();
  await page.focus('#stage'); await page.keyboard.press('ArrowLeft');
  check('arrow keys turn the model', before !== await picture());
  check('no error while using the controls', !problems.length, problems.join(' | '));
  await browser.close();
  if (failed) { console.error(`${failed} check(s) failed`); process.exit(1); }
})();
