// Check the Team 3 three.js model against the design values in output/review.json.
//
// Usage (from the repository root, after `python -m rotorcraft.app.cli review geometry`):
//   node viz/team3/check_model.mjs
// Builds the exterior model in Node (no browser), measures it from the mesh vertices and
// exits 1 when a measured value leaves its tolerance. Lengths in m. TEAM3_GEOMETRY and TEAM3_REVIEW
// replace the two input files (design studies).
import { register } from 'node:module';
import { pathToFileURL } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
const THREE_URL = pathToFileURL(path.join(ROOT, 'viz/sunumatik/presets/moon_advanced/vendor/three.module.min.js')).href;
// the browser resolves 'three' with an import map; Node needs a resolve hook for the same file
register(`data:text/javascript,${encodeURIComponent(
  `export async function resolve(s, c, n) { return s === 'three' ? { url: ${JSON.stringify(THREE_URL)}, shortCircuit: true } : n(s, c); }`)}`);
const THREE = await import('three');
const { team3Kur } = await import('./team3_model.mjs');

const G = JSON.parse(fs.readFileSync(process.env.TEAM3_GEOMETRY || path.join(ROOT, 'output/team3_geometry.json'), 'utf8'));
const R = JSON.parse(fs.readFileSync(process.env.TEAM3_REVIEW || path.join(ROOT, 'output/review.json'), 'utf8'));
const D = R.dimensions;
const { grup } = team3Kur(G, { kesit: false });
grup.updateMatrixWorld(true);

const byName = (n) => { const o = []; grup.traverse((c) => { if (c.name === n) o.push(c); }); return o; };
const box = (objs) => objs.reduce((b, o) => b.union(new THREE.Box3().setFromObject(o)), new THREE.Box3());
/** World-space vertices of every mesh under the objects. */
function verts(objs) {
  const out = [], v = new THREE.Vector3();
  for (const o of objs) o.traverse((m) => {
    if (!m.isMesh) return;
    const p = m.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) out.push(v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).clone());
  });
  return out;
}
/** Largest distance of the vertices from a rotor axis (hub point, unit axis). */
function tipRadius(objs, hub, axis) {
  return Math.max(...verts(objs).map((p) => { const d = p.clone().sub(hub); return d.sub(axis.clone().multiplyScalar(d.dot(axis))).length(); }));
}

const mr = byName('ana-rotor')[0], tr = byName('kuyruk-rotor')[0];
const mrHub = mr.getWorldPosition(new THREE.Vector3()), trHub = tr.getWorldPosition(new THREE.Vector3());
const mrAxis = new THREE.Vector3(0, 0, 1).applyQuaternion(mr.getWorldQuaternion(new THREE.Quaternion()));
const trAxis = new THREE.Vector3(0, 0, 1).applyQuaternion(tr.getWorldQuaternion(new THREE.Quaternion()));
const mrTip = tipRadius(byName('pala'), mrHub, mrAxis), trTip = tipRadius(byName('kuyruk-pala'), trHub, trAxis);
// rotors turning: the disc edges, not the blades frozen at one azimuth
const tilt = Math.acos(mrAxis.z);
const length = (trHub.x + trTip) - (mrHub.x - mrTip * Math.cos(tilt));
const dValue = mrTip + Math.hypot(trHub.x + trTip - mrHub.x, trHub.y);
const fus = box(byName('govde')), spon = box(byName('sponson'));
const wheels = byName('teker').map((w) => w.getWorldPosition(new THREE.Vector3()));
const nose = wheels.filter((w) => Math.abs(w.y) < 0.01), mains = wheels.filter((w) => Math.abs(w.y) >= 0.01);
// tail-rotor plane: inner blade face (port side) against the body skin and fin inside the disc circle
const trBand = box(byName('kuyruk-pala'));
const inDisc = (p) => Math.hypot(p.x - trHub.x, p.z - trHub.z) <= trTip;
const halfWidth = (objs) => Math.max(...verts(objs).filter(inDisc).map((p) => -p.y));
const boomGap = -trHub.y - halfWidth(byName('govde'));
const bladeGap = -trBand.max.y - halfWidth([...byName('govde'), ...byName('dikey-kuyruk')]);
// constant-chord, untwisted stabiliser: every loft station has the same (x, z) section
const stab = byName('stabilizer');
const stabGap = box(stab).min.y <= trHub.y
  ? Math.min(...verts(stab).map((p) => Math.hypot(p.x - trHub.x, p.z - trHub.z))) - trTip : Infinity;

// systems inside the closed skins: a +y ray from an inside point crosses a skin an odd number of times
// each skin in slices of 300 triangles: three skips a slice whose bounding sphere the ray misses
const skins = ['govde', 'kaporta', 'dikey-kuyruk', 'sponson'].flatMap(byName).map((m) => {
  const xyz = m.geometry.toNonIndexed().attributes.position.array, mat = m.material.clone(), parts = [];
  mat.side = THREE.DoubleSide;
  for (let i = 0; i < xyz.length; i += 2700) {
    const geo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(xyz.slice(i, i + 2700), 3));
    const part = new THREE.Mesh(geo, mat); part.matrixWorld.copy(m.matrixWorld); parts.push(part);
  }
  return { name: m.name, parts };
});
const ray = new THREE.Raycaster(), UP_Y = new THREE.Vector3(0, 1, 0);
// a ray through an edge hits both of its triangles: count distinct distances (0.1 mm), not triangles
// and 2 mm lower as well: the body roof and the cowling edge share one line, but not their facets
const LOW = new THREE.Vector3(0, 0, -0.002);
const inside = (q) => [q, q.clone().add(LOW)].some((p) => skins.some((s) => { ray.set(p, UP_Y); return new Set(ray.intersectObjects(s.parts, false).map((h) => h.distance.toFixed(4))).size % 2 === 1; }));
/** Vertices plus points along each cylinder axis (cylinders only have end rings). */
function samples(m) {
  const pts = verts([m]);
  if (m.geometry.type === 'CylinderGeometry') {
    for (let t = -0.5; t <= 0.5; t += 0.05) pts.push(new THREE.Vector3(0, t, 0).applyMatrix4(m.matrixWorld));
  }
  return [...new Map(pts.map((p) => [p.toArray().map((v) => v.toFixed(4)).join(), p])).values()];   // shared corners once
}
// exhaust stubs, mast and tail gearbox leave the skin by design
const housed = ['yakit-tanki', 'bagaj', 'kabin-tabani', 'kokpit-tabani', 'oturak', 'sirt', 'baslik', 'panel', 'motor', 'motor-mili', 'mgb', 'kuyruk-mili', 'samandira', 'azot-tupu'];
const outside = {}, where = {};
for (const n of housed) for (const m of byName(n)) {
  const out = samples(m).filter((p) => !inside(p));
  outside[n] = (outside[n] ?? 0) + out.length;
  if (out.length) where[n] = out[0].toArray().map((v) => v.toFixed(3)).join(', ');
}

// [quantity, model, design, tolerance, why the tolerance]
const rows = [
  ['fuselage length', fus.max.x - fus.min.x, D.fuselage_length_m, 1e-3, 'loft passes through the stations'],
  ['fuselage width', fus.max.y - fus.min.y, D.fuselage_width_m, 1e-3, 'loft passes through the stations'],
  ['sponson span', spon.max.y - spon.min.y, D.sponson_span_m, 1e-3, 'outer face placed on the constant'],
  ['main-rotor tip radius', mrTip, D.main_rotor_diameter_m / 2, 0.03, 'tip chord corner: hypot(R, x/c) > R'],
  ['hub height', mrHub.z, D.hub_height_m, 1e-6, 'group placed on the constant'],
  ['tail-rotor tip radius', trTip, D.tail_rotor_diameter_m / 2, 0.015, 'tip chord corner: hypot(R, x/c) > R'],
  ['tail-rotor top', trHub.z + trTip, D.tail_rotor_top_m, 0.015, 'follows the radius'],
  ['length, rotors turning', length, D.length_rotors_turning_m, 0.05, 'chord corners and 4.5° shaft tilt'],
  ['D-value', dValue, R.turning_d_value_m, 0.05, 'design uses nominal radii, model the chord corners'],
  ['wheelbase', mains[0].x - nose[0].x, D.wheelbase_m, 1e-6, 'wheels placed on the constants'],
  ['track', Math.abs(mains[0].y - mains[1].y), D.track_m, 1e-6, 'wheels placed on the constants'],
  ['ground line (lowest point)', box([grup]).min.z, 0, 1e-6, 'wheels touch z = 0'],
  ['boom gap (TR plane)', boomGap, R.tail_geometry.boom_m, 0.01, 'loft facets between 7 cm stations'],
  ['stabiliser gap to TR disc', stabGap, R.tail_geometry.stabiliser_m, 0.03, 'TR chord corner + stabiliser drawn 5 cm up on the boom'],
];
let bad = 0;
console.log('quantity'.padEnd(28), 'model'.padStart(9), 'design'.padStart(9), 'diff'.padStart(8), ' tol   ');
for (const [q, m, d, tol, why] of rows) {
  const ok = Math.abs(m - d) <= tol; bad += !ok;
  console.log(q.padEnd(28), m.toFixed(3).padStart(9), d.toFixed(3).padStart(9), (m - d).toFixed(3).padStart(8), ` ${String(tol).padEnd(5)} ${ok ? 'OK  ' : 'FAIL'} ${why}`);
}
for (const [n, k] of Object.entries(outside)) if (k) { console.log(`${n}: ${k} points outside the skin, e.g. (${where[n]})`); bad += 1; }
console.log(`systems inside the skin: ${housed.length - Object.values(outside).filter(Boolean).length}/${housed.length}`);
console.log(`TR blade face to boom/fin skin: ${bladeGap.toFixed(3)} m (hub and blade thickness included)`);
// tail shaft: rays across the shaft axis (y-z plane) to the body skin, from the cowling end to the fin
const boom = skins.find((s) => s.name === 'govde').parts, dir = new THREE.Vector3();
let shaftGap = Infinity;
for (const m of byName('kuyruk-mili').slice(1, -1)) for (let t = -0.5; t <= 0.5; t += 0.05) for (let a = 0; a < 24; a++) {
  ray.set(new THREE.Vector3(0, t, 0).applyMatrix4(m.matrixWorld), dir.set(0, Math.cos(a * Math.PI / 12), Math.sin(a * Math.PI / 12)));
  const hit = ray.intersectObjects(boom, false)[0];
  shaftGap = Math.min(shaftGap, hit ? hit.distance - G.tail_shaft.radius : 0);
}
console.log(`tail shaft to boom skin: ${shaftGap.toFixed(3)} m`);
if (shaftGap < 0.05) { console.log('tail shaft too close to the skin'); bad += 1; }
if (bladeGap <= 0 || stabGap <= 0) { console.log('tail-rotor disc clashes with the airframe'); bad += 1; }
process.exit(bad ? 1 : 0);
