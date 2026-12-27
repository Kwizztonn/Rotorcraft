// Team 3 page: exterior, labelled cutaway, exploded view and rotor flow of our helicopter.
//
// Geometry and numbers come from team3_data.json (app/page_data.py); stage, labels, flow
// particles, momentum-theory flow field and exploded view are the Sunumatik kit's own functions.
// World frame: x aft from the nose, y to starboard, z up (m). Rotor frame: origin at the hub, z along
// the mast; blade azimuth psi = atan2(y, x) is 0 aft and 90 deg on the advancing (starboard) side.
// URL: ?view=exterior|cutaway|exploded|flow  &kt=<airspeed, knots>
import * as THREE from 'three';
import { studyoKur, etiketKatmani, akisParcaciklari, izUret, hizDiski, dogrusalRenk, karis } from '../sunumatik/presets/rotorcraft_blocks/heli-studyo.mjs';
import { akisAlani, bagilHiz, tersAkis } from '../sunumatik/presets/rotorcraft_blocks/rotor-akis.mjs';
import { explodeObject } from '../sunumatik/presets/core/exploded-kit.mjs';
import { createAssembly } from '../sunumatik/presets/core/assembly.mjs';
import { team3Kur } from './team3_model.mjs';

const KNOT = 1852 / 3600;            // m/s
const SLOW = 1 / 8;                  // screen time over real time, rotor and air alike
const BODY_FLOW_FROM_KT = 60;        // below this the rotor wake washes the body
const NAVY = '#0a2a55', TEAL = '#1f8a8a', ORANGE = '#e07a1f', GREY = '#7f8d99', PALE = '#dbe7ec';

const $ = (s) => document.querySelector(s);
const stage = $('#stage');
function fail(e) {
  $('#status').hidden = false;
  $('#status').textContent = `The page stopped: ${e?.message || e}. It needs WebGL and the files under viz/.`;
}
addEventListener('error', (e) => fail(e.error || e.message));
addEventListener('unhandledrejection', (e) => fail(e.reason));

const reply = await fetch('./team3_data.json');
if (!reply.ok) throw new Error(`team3_data.json: HTTP ${reply.status}`);
const { geometry: G, flight, facts } = await reply.json();
const R = G.main_rotor.radius, OMEGA = G.main_rotor.rpm * Math.PI / 30, TIP = facts.tip_speed_m_s;
const V_MAX = flight.at(-1).speed_kt;

const query = new URLSearchParams(location.search);
const askedKt = query.has('kt') ? Number(query.get('kt')) : NaN;
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const state = {
  view: null, playing: !reduced, time: 0,
  kt: Number.isFinite(askedKt) ? Math.min(Math.max(askedKt, 0), V_MAX) : facts.v_lrc_kt,
};
const fmt = (v, digits = 0) => v.toLocaleString('en-GB', { minimumFractionDigits: digits, maximumFractionDigits: digits }).replace('-', '−');

/* -- stage ----------------------------------------------------------------- */
const wide = () => stage.clientWidth >= 760;
const gutter = () => (wide() ? { cutaway: 200, exploded: 200, flow: 110 }[state.view] : null) ?? 14;
const S = studyoKur(stage, { ust: () => 20, alt: () => 76, sol: gutter, sag: gutter });
S.zemin.material.color.set(0xc3ccd5);
const vec = (...p) => new THREE.Vector3(...p);

/** Thin round bars between point pairs: lines that keep their width on every screen. */
function bars(count) {
  const geo = new THREE.CylinderGeometry(1, 1, 1, 6, 1, true);
  const mesh = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ toneMapped: false }), count);
  mesh.frustumCulled = false;
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = vec(0, 1, 0), d = vec(), c = vec(), s = vec();
  return {
    mesh,
    set(i, a, b, radius) {
      d.subVectors(b, a); const L = d.length() || 1e-9;
      m.compose(c.addVectors(a, b).multiplyScalar(0.5), q.setFromUnitVectors(Y, d.divideScalar(L)), s.set(radius, L, radius));
      mesh.setMatrixAt(i, m); mesh.instanceMatrix.needsUpdate = true;
    },
  };
}

/* -- aircraft -------------------------------------------------------------- */
const outer = team3Kur(G).grup;
const mainRotor = outer.getObjectByName('ana-rotor'), tailRotor = outer.getObjectByName('kuyruk-rotor');
S.scene.add(outer);
function spin() {
  mainRotor.rotation.z = OMEGA * SLOW * state.time;                                   // anticlockwise from above
  tailRotor.rotation.z = -G.tail_rotor.rpm * Math.PI / 30 * SLOW * state.time;
}
/** Rotor frame to world: hub position and forward mast tilt, without the spin. */
function rotorToWorld() {
  const tilt = new THREE.Matrix4().makeRotationY(mainRotor.rotation.y);
  return tilt.setPosition(mainRotor.position);
}
// points the camera must keep in view
const rotorEdge = Array.from({ length: 24 }, (_, i) => vec(R * Math.cos(i * Math.PI / 12), R * Math.sin(i * Math.PI / 12), 0).applyMatrix4(rotorToWorld()));
const bodyEdge = [];
for (const x of [0, new THREE.Box3().setFromObject(outer).max.x]) for (const y of [-1.4, 1.4]) for (const z of [0, 3.8]) bodyEdge.push(vec(x, y, z));

/* -- views ----------------------------------------------------------------- */
const VIEWS = {
  exterior: {
    title: 'Exterior', object: outer, from: vec(-0.80, 0.95, 0.42), edge: () => [...rotorEdge, ...bodyEdge],
    text: `Outer skin, ${G.main_rotor.blades}-blade main rotor and ${G.tail_rotor.blades}-blade tail rotor, drawn from the design dimensions.`,
  },
  cutaway: {
    title: 'Cutaway', from: vec(-0.50, -1, 0.46), edge: () => bodyEdge.concat(vec(G.main_rotor.hub[0], 0, 4.7)),
    text: 'Port half of the skin and the main-rotor blades removed. Wheels are shown down and, see-through, in the retracted position.',
  },
  exploded: {
    title: 'Main blocks', from: vec(-0.72, -0.78, 0.40),
    text: 'The aircraft split into its main blocks. Move the slider to close and open them.',
  },
  flow: {
    title: 'Air through the rotor', object: outer, from: vec(-0.42, -0.95, 0.44),
    edge: () => [...rotorEdge, ...bodyEdge, vec(G.main_rotor.hub[0], 0, -3.2), vec(20.5, 0, 3)],
    text: `Hover and level flight at ${fmt(facts.altitude_m)} m, ISA\u00a0+\u00a015\u00a0°C, ${fmt(facts.takeoff_kg)}\u00a0kg.`,
  },
};

VIEWS.cutaway.build = (view) => {
  const { grup, etiketler } = team3Kur(G, { kesit: true });
  view.object = grup;
  const names = etiketler.map(({ ad, p }) => ({ ad, p: vec(...p), taraf: p[0] < G.main_rotor.hub[0] ? 'sol' : 'sag' }));
  view.labels = () => names;
};

/* Exploded view: [block, model parts, side (-1 port, 1 starboard, 0 both), parent block, direction, label point as
   fractions of the block's box]. */
const BLOCKS = [
  ['Fuselage', ['govde', 'camlar'], 0, null, [0, 0, 1], [0.15, 0.5, 0.6]],
  ['Engine and gearbox cowling', ['kaporta'], 0, 'Fuselage', [0, 0, 1]],
  ['Two CT7-8A6 engines with exhausts', ['motor', 'egzoz'], 0, 'Fuselage', [0, 0, 1]],
  ['Main gearbox, mast and engine shafts', ['mgb', 'mil', 'motor-mili'], 0, 'Fuselage', [0, 0, 1]],
  ['Main rotor', ['ana-rotor'], 0, 'Main gearbox, mast and engine shafts', [0, 0, 1]],
  ['Port sponson skin', ['sponson'], -1, 'Fuselage', [0, -1, 0]],
  ['Port fuel cell, float pack, nitrogen bottle', ['yakit-tanki', 'samandira', 'azot-tupu'], -1, 'Fuselage', [0, -1, 0]],
  ['Starboard sponson skin', ['sponson'], 1, 'Fuselage', [0, 1, 0]],
  ['Starboard fuel cell, float pack, nitrogen bottle', ['yakit-tanki', 'samandira', 'azot-tupu'], 1, 'Fuselage', [0, 1, 0]],
  [`Cabin floor, ${facts.passengers} seats and cockpit`, ['kabin-tabani', 'kokpit-tabani', 'yolcu-koltugu', 'pilot-koltugu', 'panel', 'ekran'], 0, 'Fuselage', [0, 0, -1]],
  ['Baggage bay', ['bagaj'], 0, 'Fuselage', [0, 0, -1]],
  ['Landing gear and tail bumper', ['inis-takimi'], 0, 'Fuselage', [0, 0, -1], [0.03, 0.5, 0.15]],
  ['Tail drive shaft and gearbox', ['kuyruk-mili', 'kuyruk-sanzimani'], 0, 'Fuselage', [0, 0, 1]],
  ['Fin, ventral fin and stabiliser', ['dikey-kuyruk', 'ventral', 'stabilizer'], 0, 'Fuselage', [1, 0, 0]],
  ['Tail rotor', ['kuyruk-rotor'], 0, 'Fin, ventral fin and stabiliser', [0, -1, 0]],
];
VIEWS.exploded.build = (view) => {
  const { grup } = team3Kur(G, { renkli: true });
  const systems = grup.getObjectByName('sistemler'), b = new THREE.Box3(), c = vec(), s = vec();
  grup.add(...systems.children); grup.remove(systems);
  grup.updateMatrixWorld(true);
  const free = [...grup.children], nodes = new Map();
  const parts = BLOCKS.map(([id, names, side, parent, dir]) => {
    const node = new THREE.Group();
    const own = free.filter((o) => names.includes(o.name) && (!side || Math.sign(b.setFromObject(o).getCenter(c).y) === side));
    if (!own.length) throw new Error(`no model part for the block "${id}"`);
    for (const o of own) free.splice(free.indexOf(o), 1);
    node.add(...own); grup.add(node); nodes.set(id, node);
    b.setFromObject(node);
    return { id, ad: id, parent, dir, step: 1, pos: b.getCenter(c).toArray(), size: b.getSize(s).toArray() };
  });
  if (free.length) throw new Error(`model parts without a block: ${free.map((o) => o.name)}`);
  S.scene.add(grup);
  view.object = grup;
  view.kit = explodeObject(THREE, grup, {
    camera: S.camera, controls: S.controls, renderer: S.renderer, assembly: createAssembly({ units: 'scene', axis: [0, 0, 1], parts }), nodes,
    insets: S.inset(), viewDirection: view.from.clone().normalize(), reducedMotion: reduced,
  });
  view.kit.jump(reduced ? 1 : 0);
  const at = BLOCKS.map(([id, , , , , f = [0.5, 0.5, 0.5]]) => ({ ad: id, p: vec(), node: nodes.get(id), f: vec(...f) }));
  view.labels = () => { for (const e of at) { b.setFromObject(e.node).getSize(e.p).multiply(e.f).add(b.min); } return at; };
};

/* -- rotor flow ------------------------------------------------------------- */
/** Row of the flight table at a speed, linear between two calculated speeds. */
function rowAt(kt) {
  const i = Math.max(1, flight.findIndex((r) => r.speed_kt >= kt)), a = flight[i - 1], b = flight[i];
  const t = (kt - a.speed_kt) / (b.speed_kt - a.speed_kt);
  return Object.fromEntries(Object.keys(a).map((k) => [k, a[k] + (b[k] - a[k]) * t]));
}
const AZIMUTHS = 72, AGES = 3 * AZIMUTHS;          // tip vortex: 5 deg steps, three revolutions
const flow = {};                                   // meshes and paths of the flow view
VIEWS.flow.build = (view) => {
  const rotor = new THREE.Group();                 // everything given in the rotor frame
  rotor.applyMatrix4(rotorToWorld());
  flow.air = akisParcaciklari({ sayi: 480, yaricap: 0.022, yavas: '#8fa9c0', hizli: NAVY, opaklik: 0.8 });
  flow.tips = bars(G.main_rotor.blades * AGES);
  flow.tips.mesh.material.color.set(TEAL);
  flow.disc = hizDiski(R, G.main_rotor.stations[0].r, { opaklik: 1, halka: 90 });   // 7 cm rings: the colour edge follows the reverse-flow circle
  flow.circle = new THREE.Mesh(new THREE.TorusGeometry(1, 0.012, 8, 96), new THREE.MeshBasicMaterial({ color: ORANGE, toneMapped: false }));
  const disc = new THREE.Group(); disc.add(flow.disc.mesh, flow.circle);
  rotor.add(flow.air.mesh, flow.tips.mesh, disc);
  view.extra = new THREE.Group(); view.extra.add(rotor);
  S.scene.add(view.extra);
  flow.layers = { air: flow.air.mesh, tips: flow.tips.mesh, disc };
  if (G.flow) view.extra.add(flow.layers.body = bodyLines(G.flow));
  view.labels = () => flow.labels.filter((e) => flow.layers[e.layer].visible);
  setSpeed();
};

const CP_RANGE = 0.5;                              // ends of the colour scale, as in the key
const LOW = dogrusalRenk(ORANGE), MID = dogrusalRenk(GREY), HIGH = dogrusalRenk(NAVY);
/** Body streamlines [[x, y, z, Cp], ...]: orange suction, grey free stream, navy stagnation. */
function bodyLines({ streamlines }) {
  const lines = bars(streamlines.reduce((n, l) => n + l.length - 1, 0)), a = vec(), b = vec(), color = new THREE.Color();
  let i = 0;
  for (const line of streamlines) for (let k = 1; k < line.length; k++, i++) {
    const c = Math.min(Math.max(line[k][3] / CP_RANGE, -1), 1);
    lines.set(i, a.fromArray(line[k - 1]), b.fromArray(line[k]), 0.03);
    lines.mesh.setColorAt(i, color.setRGB(...karis(MID, c < 0 ? LOW : HIGH, Math.abs(c))));
  }
  return lines.mesh;
}

/** Flow field, paths, disc colours, labels and read-out for state.kt. */
function setSpeed() {
  const row = rowAt(state.kt), V = row.speed_kt * KNOT, alpha = row.tilt_deg * Math.PI / 180;
  const wind = [V * Math.cos(alpha), 0, -V * Math.sin(alpha)];          // disc tilted forward: air enters from above
  const air = akisAlani({ vi: row.vi_m_s, R, U: wind }), top = Math.max(2 * row.vi_m_s, V), dt = 0.012 * R / top;
  // air paths through rings of points on the disc, followed upstream and downstream
  const rings = [[0.2, 5], [0.4, 9], [0.58, 12], [0.75, 15], [0.9, 18]];
  const seeds = rings.flatMap(([f, n], k) => Array.from({ length: n }, (_, i) => { const a = (i + 0.5 * k) * 2 * Math.PI / n; return [f * R * Math.cos(a), f * R * Math.sin(a), 0]; }));
  const o = { dt, adim: 700, cikis: (p) => Math.hypot(p[0], p[1]) > 1.9 * R || Math.abs(p[2]) > 0.95 * R };
  const before = izUret((p) => air(p).map((v) => -v), seeds, o), after = izUret(air, seeds, o);
  flow.air.izleriKur(after.map((d, i) => ({
    p: Float32Array.of(...Array.from({ length: before[i].hiz.length }, (_, k) => [...before[i].p.slice(3 * k, 3 * k + 3)]).reverse().flat(), ...d.p.slice(3)),
    hiz: Float32Array.of(...[...before[i].hiz].reverse(), ...d.hiz.slice(1)), dt,
  })), { hizRef: top, kuyrukS: 0.9 / top, izBasina: 12 });
  // A tip vortex lies on the edge of the wake tube, so it moves with the mean of the velocities on its two sides.
  const edge = (p) => air(p).map((v, k) => 0.5 * (v + wind[k]));
  flow.edge = izUret(edge, Array.from({ length: AZIMUTHS }, (_, j) => { const a = j * 2 * Math.PI / AZIMUTHS; return [R * Math.cos(a), R * Math.sin(a), 0]; }),
    { dt: 2 * Math.PI / AZIMUTHS / OMEGA, adim: AGES + 2 });
  const teal = dogrusalRenk(TEAL), pale = dogrusalRenk(PALE), orange = dogrusalRenk(ORANGE), navy = dogrusalRenk(NAVY);
  flow.disc.boya((r, psi) => {
    const u = bagilHiz(r, psi, OMEGA, V) / (TIP + V);
    if (u < 0) return [...orange, 0.75];
    return [...(u < 0.5 ? karis(pale, teal, 2 * u) : karis(teal, navy, 2 * u - 1)), 0.42];
  });
  const back = tersAkis(row.mu, R);                                     // circle of diameter mu R at psi = 270 deg
  flow.circle.visible = back.yaricap > 0;
  flow.circle.scale.setScalar(Math.max(back.yaricap, 1e-6)); flow.circle.position.set(0, -back.merkezR, 0);
  flow.bodyOn = Boolean(G.flow) && state.kt >= BODY_FLOW_FROM_KT;
  labelFlow(row, V, back); readout(row); showLayers();
}

function labelFlow(row, V, back) {
  const m = rotorToWorld(), at = (...p) => vec(...p).applyMatrix4(m);
  const [j, age] = V > 0 ? [9, 14] : [57, 90], old = flow.edge[j].p, k = 3 * age;     // a vortex point in clear view
  flow.labels = [
    ...(V > 0 ? [
      { ad: `Advancing tip ${fmt(TIP + V)} m/s`, layer: 'disc', p: at(0, 0.93 * R, 0) },
      { ad: `Retreating tip ${fmt(TIP - V)} m/s`, layer: 'disc', p: at(0, -0.93 * R, 0) },
      { ad: `Reverse flow, ${fmt(2 * back.yaricap, 2)} m circle`, layer: 'disc', p: at(0, -back.merkezR, 0) },
    ] : [{ ad: `Blade tip ${fmt(TIP)} m/s`, layer: 'disc', p: at(0, -0.93 * R, 0) }]),
    { ad: `Air drawn down ${fmt(row.vi_m_s, 1)} m/s`, layer: 'air', p: at(-0.55 * R, 0, 0) },
    { ad: 'Tip vortex', layer: 'tips', p: at(old[k], old[k + 1], old[k + 2]) },
  ];
}

const READOUT = [
  ['Advance ratio μ', (r) => fmt(r.mu, 3), 'mu'],
  ['Advancing-tip Mach number', (r) => fmt(r.tip_mach, 3), 'tip_mach'],
  ['Installed power', (r) => `${fmt(r.installed_kw)} kW`, 'installed_kw'],
  ['Induced velocity', (r) => `${fmt(r.vi_m_s, 2)} m/s`, 'vi_m_s'],
  ['Rotor thrust', (r) => `${fmt(r.thrust_n / 1000, 1)} kN`, 'thrust_n'],
  ['Forward tilt of the thrust', (r) => `${fmt(r.tilt_deg, 1)}°`, 'tilt_deg'],
  ['Reverse-flow diameter μR', (r) => `${fmt(r.mu * R, 2)} m`, 'reverse'],
  ['Blade loading over stall limit', (r) => `${fmt(r.stall_ratio, 2)}${r.stall_ratio > 1 ? ', stalled' : ''}`, 'stall_ratio'],
];
const list = (rows) => rows.flatMap(([name, value, id]) => {
  const dt = document.createElement('dt'), dd = document.createElement('dd');
  dt.textContent = name; dd.textContent = value; if (id) dd.dataset.key = id;
  return [dt, dd];
});
function readout(row) {
  const knots = `${fmt(row.speed_kt, 1)} kt`;
  $('#speed-out').textContent = `${knots} (${fmt(row.speed_kt * KNOT * 3.6)} km/h)`;
  $('#speed').setAttribute('aria-valuetext', knots);
  $('#speed-max').textContent = fmt(TIP + row.speed_kt * KNOT);
  $('#readout').replaceChildren(...list(READOUT.map(([name, value, id]) => [name, value(row), id])));
}
function showLayers() {
  for (const input of document.querySelectorAll('[data-layer]')) {
    const mesh = flow.layers[input.dataset.layer];
    if (mesh) mesh.visible = input.checked && (input.dataset.layer !== 'body' || flow.bodyOn);
  }
  $('#disc-key').hidden = !flow.layers.disc.visible;
  $('#body-layer').hidden = $('#body-note').hidden = !G.flow;
  $('#cp-key').hidden = !flow.layers.body?.visible;
  if (G.flow) $('#body-note').textContent = `Body streamlines: potential flow calculated at ${fmt(G.flow.speed_m_s / KNOT)} kt and ${fmt(G.flow.pitch_deg, 1)}° pitch, without the rotor wake; shown from ${BODY_FLOW_FROM_KT} kt.`;
}
/** Tip-vortex lines behind the blades at rotor azimuth psi (rad). */
function drawTips(psi) {
  const step = 2 * Math.PI / AZIMUTHS, N = G.main_rotor.blades, a = vec(), b = vec();
  const point = (j, k, f, out) => {                // age k + f steps, released at azimuth j - k
    const p = flow.edge[(((j - k) % AZIMUTHS) + AZIMUTHS) % AZIMUTHS].p, i = 3 * k;
    return out.set(...[0, 1, 2].map((c) => p[i + c] * (1 - f) + p[i + 3 + c] * f));
  };
  for (let n = 0; n < N; n++) {
    const turn = (psi + (n + 0.5) * 2 * Math.PI / N) / step, j = Math.floor(turn), f = turn - j;
    point(j, 0, f, a);
    for (let k = 1; k <= AGES; k++) {
      point(j, k, f, b);
      const fade = Math.min(1, (1 - k / AGES) * 3, Math.max(0, (2.0 * R - b.length()) / (0.6 * R)));
      flow.tips.set(n * AGES + k - 1, a, b, 0.03 * fade);
      a.copy(b);
    }
  }
}

/* -- labels: cards with leaders on a wide stage, numbers and the list on a narrow one -- */
const cards = etiketKatmani(stage), tags = [], w = vec();
function drawLabels() {
  const view = VIEWS[state.view], ready = view.labels && !(view.kit?.view.explodeK() < 0.6);
  const items = ready ? view.labels() : [];
  cards.gizle(!wide());
  if (wide()) cards.guncelle(S.camera, items.map((e, i) => ({ id: i, ad: e.ad, p: e.p, taraf: e.taraf })), { sol: 14, sag: stage.clientWidth - 14, ust: 30, alt: stage.clientHeight - 90, aralik: 48 });
  const dots = items.map((e) => { w.copy(e.p).project(S.camera); return [(w.x + 1) / 2 * stage.clientWidth, (1 - w.y) / 2 * stage.clientHeight]; });
  for (let pass = 0; pass < 8; pass++) for (let i = 1; i < dots.length; i++) for (let j = 0; j < i; j++) {      // push covered numbers apart
    const dx = dots[i][0] - dots[j][0], dy = dots[i][1] - dots[j][1] || 0.01, L = Math.hypot(dx, dy), k = (22 - L) / 2 / L;
    if (k > 0) { dots[i][0] += k * dx; dots[i][1] += k * dy; dots[j][0] -= k * dx; dots[j][1] -= k * dy; }
  }
  while (tags.length < items.length) { const t = document.createElement('span'); t.className = 'tag'; t.ariaHidden = 'true'; t.textContent = tags.length + 1; stage.append(t); tags.push(t); }
  tags.forEach((t, i) => {
    t.hidden = wide() || i >= items.length;
    if (!t.hidden) [t.style.left, t.style.top] = dots[i].map((v) => `${v}px`);
  });
}
function writeNames() {
  const items = VIEWS[state.view].labels?.() ?? [];
  $('#names').replaceChildren(...items.map((e) => Object.assign(document.createElement('li'), { textContent: e.ad })));
}

/* -- controls -------------------------------------------------------------- */
function remember() {
  const u = new URL(location.href);
  u.searchParams.set('view', state.view);
  if (state.view === 'flow') u.searchParams.set('kt', state.kt.toFixed(1)); else u.searchParams.delete('kt');
  history.replaceState(null, '', u);
}
function frame() {
  const view = VIEWS[state.view];
  S.boyutla();
  $('#names').classList.toggle('offscreen', wide());                    // the cards carry the names; screen readers keep the list
  if (view.kit) view.kit.resize(); else S.kadrajla(view.edge(), view.from);
}
function show(name) {
  state.view = name;
  const view = VIEWS[name];
  if (!view.object || (name === 'flow' && !view.extra)) view.build(view);
  if (!view.object.parent) S.scene.add(view.object);
  for (const other of Object.values(VIEWS)) { if (other.object) other.object.visible = other.object === view.object; if (other.extra) other.extra.visible = other === view; }
  S.isikYerlestir(new THREE.Box3(vec(0, -4, 0), vec(17, 4, 5)), name === 'exploded' ? -5 : 0);
  S.zemin.visible = name === 'exterior' || name === 'cutaway';
  for (const b of document.querySelectorAll('nav button')) b.setAttribute('aria-pressed', String(b.dataset.view === name));
  for (const s of document.querySelectorAll('[data-for]')) s.hidden = s.dataset.for !== name;
  $('#title').textContent = view.title; $('#text').textContent = view.text;
  $('#play').hidden = view.object !== outer;
  frame();
  view.kit?.frame({ immediate: true });
  view.kit?.setExplode($('#explode').value / 100);
  writeNames(); remember();
}
for (const b of document.querySelectorAll('nav button')) b.addEventListener('click', () => show(b.dataset.view));
function playText() { $('#play').textContent = state.playing ? 'Pause' : 'Turn the rotors'; }
$('#play').addEventListener('click', () => { state.playing = !state.playing; playText(); });
$('#explode').addEventListener('input', (e) => { VIEWS.exploded.kit.setExplode(e.target.value / 100); explodeText(); });
function explodeText() { $('#explode-out').textContent = `${$('#explode').value} %`; }
$('#speed').max = String(Math.ceil(V_MAX)); $('#speed').value = String(state.kt);
$('#speed').addEventListener('input', (e) => { state.kt = Math.min(Number(e.target.value), V_MAX); setSpeed(); writeNames(); remember(); });
for (const c of document.querySelectorAll('[data-layer]')) c.addEventListener('change', () => { showLayers(); writeNames(); });
/* Keyboard orbit: arrows turn by 5 deg about the target, + and - change the distance. */
stage.addEventListener('keydown', (e) => {
  const turn = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key], zoom = { '+': 0.9, '=': 0.9, '-': 1.1 }[e.key];
  if (e.target !== stage || !(turn || zoom)) return;
  e.preventDefault();
  const from = S.camera.position.sub(S.controls.target), polar = new THREE.Spherical().setFromVector3(from.applyAxisAngle(vec(1, 0, 0), -Math.PI / 2));
  polar.theta += (turn?.[0] ?? 0) * Math.PI / 36; polar.phi = Math.min(Math.max(polar.phi + (turn?.[1] ?? 0) * Math.PI / 36, 0.05), S.controls.maxPolarAngle); polar.radius *= zoom ?? 1;
  S.camera.position.setFromSpherical(polar).applyAxisAngle(vec(1, 0, 0), Math.PI / 2).add(S.controls.target);
});

/* -- start ----------------------------------------------------------------- */
$('#facts').replaceChildren(...list([
  ['Take-off mass', `${fmt(facts.takeoff_kg)} kg`], ['Empty mass', `${fmt(facts.empty_kg)} kg`], ['Fuel', `${fmt(facts.fuel_kg)} kg`],
  ['Passengers', fmt(facts.passengers)], ['Main rotor diameter', `${fmt(facts.main_rotor_diameter_m, 2)} m`],
  ['Tail rotor diameter', `${fmt(facts.tail_rotor_diameter_m, 2)} m`], ['Length, rotors turning (D-value)', `${fmt(facts.d_value_m, 2)} m`],
  ['Blade tip speed', `${fmt(facts.tip_speed_m_s)} m/s`], ['Long-range cruise speed', `${fmt(facts.v_lrc_kt)} kt`],
  [`Blade stall limit at ${fmt(facts.altitude_m)} m`, `${fmt(facts.v_stall_kt)} kt`],
  [`Maximum speed by power at ${fmt(facts.altitude_m)} m`, `${fmt(facts.v_max_kt)} kt`],
]));
playText(); explodeText();
show(VIEWS[query.get('view')] ? query.get('view') : 'exterior');
new ResizeObserver(frame).observe(stage);
$('#status').hidden = true;
let last = null;
function draw(now) {
  const dt = last === null ? 0 : Math.min(0.05, (now - last) / 1000); last = now;
  if (state.playing) state.time += dt;
  spin();
  if (state.view === 'flow') { flow.air.guncelle(state.time * SLOW); drawTips(OMEGA * SLOW * state.time); }
  if (state.view === 'exploded') VIEWS.exploded.kit.update(dt);
  S.ciz();
  drawLabels();
  document.documentElement.dataset.frames = String(Number(document.documentElement.dataset.frames ?? 0) + 1);
  requestAnimationFrame(draw);
}
requestAnimationFrame(draw);
