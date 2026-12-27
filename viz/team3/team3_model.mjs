// Team 3 offshore helicopter, built from output/team3_geometry.json (app/geometry_export.py).
//
// Coordinates follow the Python layout: x aft from the nose, y to starboard, z up from the
// ground line (m). Shapes reuse the Sunumatik kit helpers (superellipse loft, NACA loft).
// team3Kur(G, { kesit }) returns { grup, etiketler }: kesit = true removes the port half of the
// skin and colours the systems; palaKur(G) returns one main-rotor blade with its hub arm.
import * as THREE from 'three';
import {
  TAU, superElipsGovde, loftDelikli, yama, kanatLoft, nacaProfil, cubukYerlestir, heliMalzemeleri,
} from '../sunumatik/presets/rotorcraft_blocks/heli-geometri.mjs';

export const RENK = Object.freeze({
  yakit: 0xe07a1f, guc: 0x1f8a8a, aktarma: 0x23395b, inis: 0x5a6570, bagaj: 0xc9a27e, zemin: 0x8b939c, samandira: 0xe3c02c,
});

const malzeme = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.1, ...o });

function mesh(geo, mat, name) {
  const m = new THREE.Mesh(geo, mat);
  m.name = name; m.castShadow = true; m.receiveShadow = true;
  return m;
}

function kutu(x0, x1, y0, y1, z0, z1, mat, name) {
  const m = mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), mat, name);
  m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  return m;
}

function cubuk(a, b, r, mat, name, seg = 20) {
  return cubukYerlestir(mesh(new THREE.CylinderGeometry(r, r, 1, seg), mat, name), new THREE.Vector3(...a), new THREE.Vector3(...b));
}

/** theta on the starboard side where the skin reaches height z at station x (bisection). */
function tZ(Y, x, z) {
  let a = 0, b = Math.PI; const p = new THREE.Vector3();
  for (let i = 0; i < 40; i++) { const m = (a + b) / 2; Y.P(x, m, p); if (p.z > z) a = m; else b = m; }
  return (a + b) / 2;
}

function govde(G) {
  const n = G.section_exponent;
  return superElipsGovde(G.fuselage.map(s => ({ x: s.x, zt: s.zt, zb: s.zb, zc: (s.zt + s.zb) / 2, w: Math.max(s.hw, 0.03), nt: n, nb: n })));
}

/** Rounded box along x (sponson, cowling) as a superellipse loft with closed ends.
 *  burun, kuyruk: end tapers [length (m), width ratio, height ratio of the end face]. */
function yuvarlakKutu({ x0, x1, w, zb, zt, zc = (zb + zt) / 2, n, burun, kuyruk }) {
  const uc = (x, [, a, b]) => ({ x, w: a * w, zt: zc + b * (zt - zc), zb: zc - b * (zc - zb) });
  const ist = [uc(x0, burun), { x: x0 + burun[0], w, zt, zb }, { x: x1 - kuyruk[0], w, zt, zb }, uc(x1, kuyruk)];
  return superElipsGovde(ist.map(s => ({ ...s, zc, nt: n, nb: n })));
}

/** Fuel cell: follows the sponson nose taper, one wall gap inside it (core/packaging.py). */
function yakitHucresi(G) {
  const [sx0, , sy0, sy1, sz0, sz1] = G.sponson, [x0, x1, y0, y1, z0, z1] = G.fuel_tank, [L, a, b] = G.sponson_taper.nose;
  const zc = (z0 + z1) / 2, n = 8;
  const ist = [x0, sx0 + L, x1].map((x) => {
    const t = Math.min((x - sx0) / L, 1);
    const w = ((sy1 - sy0) * (a + (1 - a) * t) - (sy1 - sy0 - y1 + y0)) / 2, h = ((sz1 - sz0) * (b + (1 - b) * t) - (sz1 - sz0 - z1 + z0)) / 2;
    return { x, w, zt: zc + h, zb: zc - h, zc, nt: n, nb: n };
  });
  return superElipsGovde(ist);
}

function koltuk(x, y, zFloor, w, d, mat, name) {
  const g = new THREE.Group(); g.name = name;
  g.add(kutu(x - d / 2, x + d / 2, y - w / 2, y + w / 2, zFloor + 0.40, zFloor + 0.50, mat, 'oturak'));
  const sirt = kutu(-0.05, 0.05, -w / 2, w / 2, 0, 0.68, mat, 'sirt');
  sirt.position.set(x + d / 2 - 0.02, y, zFloor + 0.50 + 0.34); sirt.rotation.y = -0.18;
  g.add(sirt);
  g.add(kutu(x + d / 2 - 0.05, x + d / 2 + 0.07, y - 0.13, y + 0.13, zFloor + 1.10, zFloor + 1.34, mat, 'baslik'));
  for (const s of [-1, 1]) g.add(cubuk([x, y + s * (w / 2 - 0.04), zFloor], [x, y + s * (w / 2 - 0.04), zFloor + 0.40], 0.02, mat, 'ayak', 8));
  return g;
}

/** Main-rotor blade along +X from the hub centre: cuff to the swept, drooped tip. */
function anaPala(G, mat) {
  const R = G.main_rotor;
  const p0 = R.stations[0].pitch_deg * Math.PI / 180;
  const kok = [
    { r: R.hinge_offset, veter: 0.16, burulma: p0, profil: nacaProfil(0, 0.4, 0.9, 24) },
    { r: 0.9, veter: 0.24, burulma: p0, profil: nacaProfil(0, 0.4, 0.45, 24) },
    { r: 0.75 * R.stations[0].r, veter: 0.42, burulma: p0, profil: nacaProfil(0, 0.4, 0.2, 24) },
  ];
  const ist = R.stations.map(s => ({
    r: s.r, veter: s.chord, burulma: s.pitch_deg * Math.PI / 180, profil: R.sections[s.section],
    ileri: -s.sweep_m, yukari: -s.droop_m,
  }));
  return mesh(kanatLoft([...kok, ...ist]), mat, 'pala');
}

function anaRotor(G, M, { palasiz = false } = {}) {
  const R = G.main_rotor, g = new THREE.Group(); g.name = 'ana-rotor';
  g.position.set(R.hub[0], 0, R.hub[1]);
  g.rotation.y = -R.tilt_deg * Math.PI / 180;          // forward (-x) tilt of the rotor axis
  g.add(cubuk([0, 0, -0.16], [0, 0, 0.14], 0.42, M.dokum, 'gobek', 32));
  g.add(cubuk([0, 0, 0.14], [0, 0, 0.32], 0.16, M.metal, 'kapak', 24));
  const pala = anaPala(G, M.kompozit);
  for (let i = 0; i < (palasiz ? 0 : R.blades); i++) {
    const p = pala.clone(); p.rotation.z = (i + 0.5) * TAU / R.blades; g.add(p);   // CCW from above: LE leads
  }
  return g;
}

function kuyrukRotor(G, M) {
  const T = G.tail_rotor, g = new THREE.Group(); g.name = 'kuyruk-rotor';
  g.position.set(...T.hub); g.rotation.x = Math.PI / 2;  // local z (axis) -> -y: blade plane is x-z
  const prof = nacaProfil(0, 0.4, 0.12, 20), b = 8 * Math.PI / 180;
  const pala = mesh(kanatLoft([0.16, 0.35, T.radius].map(r => ({ r, veter: r < 0.2 ? 0.12 : T.chord, burulma: b, profil: prof }))), M.kompozit, 'kuyruk-pala');
  for (let i = 0; i < T.blades; i++) { const p = pala.clone(); p.rotation.z = i * TAU / T.blades + 0.4; g.add(p); }
  g.add(cubuk([0, 0, -0.12], [0, 0, 0.12], 0.13, M.dokum, 'kuyruk-gobek'));
  return g;
}

function dikey(outline, kalinlik, mat, name) {
  const sh = new THREE.Shape(outline.map(([x, z]) => new THREE.Vector2(x, z)));
  const geo = new THREE.ExtrudeGeometry(sh, { depth: kalinlik, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.03, bevelSegments: 3 });
  const m = mesh(geo, mat, name);
  m.rotation.x = Math.PI / 2; m.position.y = kalinlik / 2;  // shape y -> z, extrusion -> -y
  return m;
}

function stabilizer(G, mat) {
  const S = G.stabiliser, prof = nacaProfil(0, 0.4, 0.12, 20);
  const m = mesh(kanatLoft([-S.span / 2, 0, S.span / 2].map(r => ({ r, veter: S.chord, burulma: 0, profil: prof }))), mat, 'stabilizer');
  m.rotation.z = Math.PI / 2;                       // span -> y, leading edge -> -x
  m.position.set(S.x + 0.25 * S.chord, 0, S.z + 0.05);
  return m;
}

function inisTakimi(G, mat, lastik) {
  const T = G.gear, g = new THREE.Group(); g.name = 'inis-takimi';
  const teker = (x, y) => {
    const w = mesh(new THREE.CylinderGeometry(T.wheel_r, T.wheel_r, 0.2, 32), lastik, 'teker');
    w.position.set(x, y, T.wheel_r); return w;      // cylinder axis is y by default
  };
  g.add(teker(T.nose_x, 0), cubuk([T.nose_x, 0, T.wheel_r], [T.nose_x, 0, T.nose_trunnion_z], 0.05, mat, 'burun-dikme'));
  for (const s of [-1, 1]) {
    const y = s * T.track / 2;
    g.add(teker(T.main_x, y), cubuk([T.main_x, y, T.wheel_r], [T.main_x, y, T.main_trunnion_z], 0.06, mat, 'ana-dikme'));
  }
  g.add(kutu(G.bumper[0] - 0.18, G.bumper[0] + 0.08, -0.05, 0.05, G.bumper[1], G.bumper[1] + 0.06, mat, 'takoz'));
  return g;
}

/** Retracted wheel (see-through) at the centre of its stowed box [x0, x1, z0, z1]. */
function tekerYeri([x0, x1, z0, z1], y, mat) {
  const w = mesh(new THREE.CylinderGeometry((x1 - x0) / 2, (x1 - x0) / 2, 0.2, 32), mat, 'teker-yeri');
  w.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); return w;
}

function sistemler(G, M, kesit) {
  const g = new THREE.Group(); g.name = 'sistemler';
  const C = kesit ? {
    yakit: malzeme(RENK.yakit), guc: malzeme(RENK.guc, { metalness: 0.4 }), aktarma: malzeme(RENK.aktarma, { metalness: 0.4 }),
    bagaj: malzeme(RENK.bagaj), zemin: malzeme(RENK.zemin), koltuk: M.koltuk,
    samandira: malzeme(RENK.samandira), inis: malzeme(RENK.inis, { transparent: true, opacity: 0.45 }),
  } : { yakit: M.dokum, guc: M.metalKoyu, aktarma: M.dokum, bagaj: M.doseme, zemin: M.doseme, koltuk: M.koltuk, samandira: M.doseme };
  const [, , ty0, ty1, tz0, tz1] = G.fuel_tank, [fx0, fx1] = G.float_bay_x;
  const cell = yakitHucresi(G);
  for (const s of [-1, 1]) {
    const m = mesh(loftDelikli(cell, { dx: 0.08, kapak: { bas: true, son: true } }), C.yakit, 'yakit-tanki'); m.position.y = s * (ty0 + ty1) / 2; g.add(m);
    const a = s > 0 ? ty0 : -ty1, b = s > 0 ? ty1 : -ty0;
    g.add(kutu(fx0 + 0.02, fx1 - 0.02, a, b, tz0 + 0.02, tz1 - 0.02, C.samandira, 'samandira'));   // stowed float pack
    if (kesit) g.add(tekerYeri(G.gear.main_stowed_box, s * G.gear.track / 2, C.inis));
  }
  if (kesit) g.add(tekerYeri(G.gear.nose_stowed_box, 0, C.inis));
  const [bx0, bx1, bhw, bz0, bz1] = G.baggage;
  g.add(kutu(bx0, bx1, -bhw, bhw, bz0, bz1, C.bagaj, 'bagaj'));
  const K = G.cabin, f = K.floor_z;
  g.add(kutu(K.x[0], K.x[1], -K.width / 2, K.width / 2, f - 0.05, f, C.zemin, 'kabin-tabani'));
  g.add(kutu(G.panel_x + 0.2, K.x[0], -1.0, 1.0, f - 0.05, f, C.zemin, 'kokpit-tabani'));
  const S = G.seats;
  for (const x of S.rows) for (const y of S.columns) g.add(koltuk(x, y, f, S.width, S.depth, C.koltuk, 'yolcu-koltugu'));
  for (const s of [-1, 1]) g.add(koltuk(G.crew.x, s * G.crew.y, f, 0.5, 0.5, C.koltuk, 'pilot-koltugu'));
  const px = G.panel_x;
  g.add(kutu(px - 0.06, px + 0.06, -0.95, 0.95, f + 0.45, f + 0.82, M.panel, 'panel'));
  for (const [i, y] of [-0.7, -0.25, 0.25, 0.7].entries()) {
    const e = mesh(new THREE.PlaneGeometry(0.34, 0.27), i % 3 ? M.mfd : M.pfd, 'ekran');
    e.position.set(px + 0.065, y, f + 0.64); e.rotation.set(Math.PI / 2, Math.PI / 2, 0); g.add(e);
  }
  const E = G.engine;
  for (const s of [-1, 1]) {
    g.add(cubuk([E.x[0], s * E.y, E.z], [E.x[1], s * E.y, E.z], E.d / 2, C.guc, 'motor', 28));
    g.add(cubuk([E.x[1], s * E.y, E.z], [E.x[1] + 0.45, s * (E.y + 0.35), E.z + 0.12], 0.14, M.sicak, 'egzoz'));
  }
  const [mx0, mx1, mz0, mz1] = G.mgb;
  g.add(kutu(mx0, mx1, -0.45, 0.45, mz0, mz1, C.aktarma, 'mgb'));
  const R = G.main_rotor, tl = R.tilt_deg * Math.PI / 180;
  const hub = [R.hub[0], 0, R.hub[1]], ax = [-Math.sin(tl), 0, Math.cos(tl)];
  g.add(cubuk([hub[0] - 0.9 * ax[0], 0, hub[2] - 0.9 * ax[2]], hub, 0.12, M.metal, 'mil'));
  for (const s of [-1, 1]) g.add(cubuk([E.x[0], s * E.y, E.z], [mx1 - 0.2, s * 0.3, E.z], 0.06, C.aktarma, 'motor-mili'));
  const T = G.tail_rotor.hub;
  // tail shaft: constant depth under the boom top, then up the fin (core/packaging.py)
  const yol = G.tail_shaft.path;
  for (let i = 1; i < yol.length; i++) g.add(cubuk([yol[i - 1][0], 0, yol[i - 1][1]], [yol[i][0], 0, yol[i][1]], G.tail_shaft.radius, C.aktarma, 'kuyruk-mili'));
  g.add(kutu(T[0] - 0.2, T[0] + 0.12, T[1] + 0.1, 0.06, T[2] - 0.14, T[2] + 0.14, C.aktarma, 'kuyruk-sanzimani'));
  return g;
}

function cam(G, Y, M) {
  const g = new THREE.Group(); g.name = 'camlar';
  g.add(mesh(yama(Y, { x0: 0.42, x1: 1.62, t0: -1.25, t1: 1.25, kaydir: 0.006 }), M.cam, 'on-cam'));
  const yan = (x0, x1, z0, z1, ad) => {
    for (const s of [-1, 1]) {
      const xm = (x0 + x1) / 2, ta = tZ(Y, xm, z1), tb = tZ(Y, xm, z0);
      g.add(mesh(yama(Y, { x0, x1, t0: s > 0 ? ta : -tb, t1: s > 0 ? tb : -ta, kaydir: 0.006 }), M.cam, `${ad}-${s > 0 ? 'sancak' : 'iskele'}`));
    }
  };
  yan(1.05, 2.40, 2.05, 2.75, 'kokpit-camı');
  for (const x of G.seats.rows) yan(x - 0.27, x + 0.27, G.cabin.floor_z + 0.62, G.cabin.floor_z + 1.15, 'kabin-camı');
  return g;
}

export function team3Kur(G, { kesit = false } = {}) {
  const M = heliMalzemeleri();
  const boya = new THREE.MeshPhysicalMaterial({ color: 0xdfe3e8, roughness: 0.42, metalness: 0.08, clearcoat: 0.6, clearcoatRoughness: 0.2, side: kesit ? THREE.DoubleSide : THREE.FrontSide });
  const grup = new THREE.Group(); grup.name = 'team3';
  const Y = govde(G), yari = kesit ? [0, Math.PI] : null;   // theta in [0, pi] is the starboard half
  grup.add(mesh(loftDelikli(Y, { dx: 0.07, dt: TAU / 144, tAralik: yari, kapak: { bas: !kesit } }), boya, 'govde'));
  const [cx0, cx1, chw, cz0, cz1] = G.cowling;
  const kap = yuvarlakKutu({ x0: cx0, x1: cx1, w: chw, zb: cz0 - 0.25, zt: cz1, zc: cz0, n: 2.6, burun: [0.6, 0.45, 0.55], kuyruk: [0.5, 0.6, 0.7] });
  grup.add(mesh(loftDelikli(kap, { dx: 0.08, tAralik: yari, kapak: { bas: !kesit, son: !kesit } }), boya, 'kaporta'));
  const [sx0, sx1, yi, yo, sz0, sz1] = G.sponson;
  for (const s of kesit ? [1] : [-1, 1]) {
    const sp = mesh(loftDelikli(yuvarlakKutu({ x0: sx0, x1: sx1, w: (yo - yi) / 2 + 0.04, zb: sz0, zt: sz1, n: 8, burun: G.sponson_taper.nose, kuyruk: G.sponson_taper.tail }), { dx: 0.08, kapak: { bas: true, son: true } }), boya, 'sponson');
    sp.position.y = s * ((yi + yo) / 2 - 0.04); grup.add(sp);   // 4 cm into the skin, outer face on yo
  }
  grup.add(dikey(G.fin, 0.18, boya, 'dikey-kuyruk'), dikey(G.ventral_fin, 0.10, boya, 'ventral'));
  grup.add(stabilizer(G, boya), inisTakimi(G, M.metalKoyu, M.conta), anaRotor(G, M, { palasiz: kesit }), kuyrukRotor(G, M));  // cutaway: blades off
  grup.add(sistemler(G, M, kesit));
  if (!kesit) grup.add(cam(G, Y, M));
  const K = G.cabin, E = G.engine, T = G.tail_rotor.hub, [tx0, tx1, , ty1, tz0] = G.fuel_tank;
  const etiketler = kesit ? [
    { ad: 'Fuel cells, 2 × in the sponsons', p: [(tx0 + tx1) / 2, -ty1, tz0], d: [-190, 90] },
    { ad: '16 passenger seats', p: [K.x[0] + 0.5, -0.94, K.floor_z + 0.9], d: [-170, 40] },
    { ad: 'Cockpit, 2 crew', p: [G.crew.x, -G.crew.y, K.floor_z + 1.0], d: [-120, -70] },
    { ad: '2 × CT7-8A6 turboshaft', p: [(E.x[0] + E.x[1]) / 2, -E.y, E.z], d: [60, -120] },
    { ad: 'Main gearbox and mast', p: [G.mgb[0], 0, G.mgb[3]], d: [-120, -110] },
    { ad: 'Baggage bay 1.47 m³', p: [(G.baggage[0] + G.baggage[1]) / 2, -G.baggage[2], G.baggage[4]], d: [170, 60] },
    { ad: 'Tail drive shaft, inside the boom', p: [12.0, 0, 2.81], d: [0, -110] },
    { ad: 'Tail rotor, 4 blades', p: [T[0], T[1], T[2] + 1.2], d: [60, -60] },
    { ad: 'Tricycle gear, all legs retract aft', p: [G.gear.main_x, -G.gear.track / 2, G.gear.wheel_r], d: [140, 70] },
    { ad: 'Stowed float pack', p: [(G.float_bay_x[0] + G.float_bay_x[1]) / 2, -ty1, tz0 + 0.5], d: [-90, 190] },
  ] : [];
  return { grup, etiketler, M };
}

export function palaKur(G) {
  const M = heliMalzemeleri(), R = G.main_rotor, st = R.stations;
  const grup = new THREE.Group(); grup.name = 'pala';
  grup.add(anaPala(G, malzeme(0x6b7684, { roughness: 0.6 })));
  grup.add(cubuk([0, 0, -0.16], [0, 0, 0.14], 0.42, M.dokum, 'gobek', 32));
  const at = (x) => st.reduce((a, b) => (Math.abs(b.r - x * R.radius) < Math.abs(a.r - x * R.radius) ? b : a));
  const f2 = (v) => v.toFixed(2), r0 = st[0], t75 = at(0.75), tip = st[st.length - 1], ts = at(0.93);
  // stations where the section changes: end of one panel, start of the next (linear blend between)
  const kenar = st.flatMap((s, i) => (i && s.section !== st[i - 1].section ? [st[i - 1].r, s.r] : [])), xR = (r) => `${f2(r / R.radius)}R`;
  const etiketler = [
    { ad: `root cut-out ${f2(r0.r)} m (0.20R), chord ${f2(r0.chord)} m`, p: [r0.r, 0, 0], d: [0, -110] },
    { ad: `taper starts ${f2(t75.r)} m (0.75R)`, p: [t75.r, 0, 0], d: [-40, -110] },
    { ad: `SC1095 to ${xR(kenar[0])}, SC1094 R8 ${xR(kenar[1])}–${xR(kenar[2])}, SC1095 from ${xR(kenar[3])}`, p: [0.55 * R.radius, 0, 0], d: [-40, 110] },
    { ad: `twist ${(r0.pitch_deg - tip.pitch_deg).toFixed(1)}° washout`, p: [0.3 * R.radius, 0, 0], d: [-40, 70] },
    { ad: `tip ${f2(tip.chord)} m: 20° sweep, 20° anhedral from ${f2(ts.r)} m`, p: [tip.r - 0.1, -tip.sweep_m, -tip.droop_m], d: [-60, 110] },
  ];
  return { grup, etiketler, M };
}
