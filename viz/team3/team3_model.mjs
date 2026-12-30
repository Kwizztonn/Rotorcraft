// Team 3 offshore helicopter, built from output/team3_geometry.json (app/geometry_export.py).
//
// Coordinates follow the Python layout: x aft from the nose, y to starboard, z up from the
// ground line (m). The body, sponson and cowling skins are the point grids of core/skin.py; the
// rest reuses the Sunumatik kit helpers (superellipse loft, NACA loft).
// team3Kur(G, { kesit, renkli }) returns { grup, etiketler }: kesit = true removes the port half of
// the skin; renkli = true colours the systems (default in the cutaway); palaKur(G) returns one
// main-rotor blade with its hub arm.
import * as THREE from 'three';
import {
  TAU, superElipsGovde, loftDelikli, yama, kanatLoft, nacaProfil, cubukYerlestir, heliMalzemeleri,
  yuzeyCizgisi, dikdortgenYol,
} from '../sunumatik/presets/rotorcraft_blocks/heli-geometri.mjs';

export const RENK = Object.freeze({
  yakit: 0xe07a1f, guc: 0x1f8a8a, aktarma: 0x23395b, inis: 0x5a6570, tup: 0x7a4fa3, bagaj: 0xc9a27e, zemin: 0x8b939c, samandira: 0xe3c02c,
});

export const malzeme = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.1, ...o });

export function mesh(geo, mat, name) {
  const m = new THREE.Mesh(geo, mat);
  m.name = name; m.castShadow = true; m.receiveShadow = true;
  return m;
}

export function kutu(x0, x1, y0, y1, z0, z1, mat, name) {
  const m = mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), mat, name);
  m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  return m;
}

export function cubuk(a, b, r, mat, name, seg = 20) {
  return cubukYerlestir(mesh(new THREE.CylinderGeometry(r, r, 1, seg), mat, name), new THREE.Vector3(...a), new THREE.Vector3(...b));
}

/** theta on the starboard side where the skin reaches height z at station x (bisection). */
function tZ(Y, x, z) {
  let a = 0, b = Math.PI; const p = new THREE.Vector3();
  for (let i = 0; i < 40; i++) { const m = (a + b) / 2; Y.P(x, m, p); if (p.z > z) a = m; else b = m; }
  return (a + b) / 2;
}

/** Skin grid (station, point, xyz) as a kit surface { P(x, theta), N(x, theta), x0, x1 }.
 *  Points run from starboard over the top to port; theta = 0 is the top, +pi/2 starboard. */
export function izgaraYuzey(grid) {
  const nP = grid[0].length - 1, orta = grid[grid.length >> 1], a = orta[0], b = orta[nP];   // the end sections may shrink to a point
  const kapali = a.every((v, k) => v === b[k]), adim = nP / (kapali ? TAU : Math.PI);   // closed ring or half ellipse
  const u0 = kapali ? nP / 4 - 0.5 : nP / 2, xs = grid.map((s) => s[0][0]);
  const lerp = (p, q, t) => p + (q - p) * t;
  function P(x, th, hedef = new THREE.Vector3()) {
    let i = 0; while (i < xs.length - 2 && x > xs[i + 1]) i++;
    const t = Math.min(Math.max((x - xs[i]) / (xs[i + 1] - xs[i]), 0), 1);
    let u = u0 - th * adim;
    u = kapali ? ((u % nP) + nP) % nP : Math.min(Math.max(u, 0), nP);
    const j = Math.min(Math.floor(u), nP - 1), f = u - j;
    const [y, z] = [1, 2].map((k) => lerp(lerp(grid[i][j][k], grid[i][j + 1][k], f), lerp(grid[i + 1][j][k], grid[i + 1][j + 1][k], f), t));
    return hedef.set(x, y, z);
  }
  const d1 = new THREE.Vector3(), d2 = new THREE.Vector3(), p = new THREE.Vector3(), e = 1e-3;
  function N(x, th, hedef = new THREE.Vector3()) {
    const x1 = Math.min(x + e, xs[xs.length - 1]), x2 = Math.max(x - e, xs[0]);
    P(x1, th, d1).sub(P(x2, th, p));
    P(x, th - e, d2).sub(P(x, th + e, p));               // toward increasing point index
    return hedef.crossVectors(d2, d1).normalize();
  }
  return { P, N, xs, x0: xs[0], x1: xs[xs.length - 1] };
}

/** Mesh of a skin grid on its own stations. */
export const kabuk = (Y, mat, name, o = {}) => mesh(loftDelikli(Y, { dx: 99, dt: TAU / 144, ekX: Y.xs, ...o }), mat, name);

/** Stowed float pack: the full cell section over the float bay, 2 cm clear all round. */
export function samandiraPaketi(G) {
  const [, , y0, y1, z0, z1] = G.fuel_tank, zc = (z0 + z1) / 2, w = (y1 - y0) / 2 - 0.02, h = (z1 - z0) / 2 - 0.02;
  return superElipsGovde([0.02, 0.135, 0.25].map((d) => ({ x: G.float_bay_x[0] + d, w, zt: zc + h, zb: zc - h, zc, nt: 8, nb: 8 })));
}

/** Fuel cell with its front taper (core/packaging.py). */
export function yakitHucresi(G) {
  const [sx0, , sy0, sy1, sz0, sz1] = G.sponson, [x0, x1, y0, y1, z0, z1] = G.fuel_tank, [L, a, b] = G.fuel_cell_taper;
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

export function anaRotor(G, M, { palasiz = false } = {}) {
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

export function kuyrukRotor(G, M) {
  const T = G.tail_rotor, g = new THREE.Group(); g.name = 'kuyruk-rotor';
  g.position.set(...T.hub); g.rotation.x = Math.PI / 2;  // local z (axis) -> -y: blade plane is x-z
  const prof = nacaProfil(0, 0.4, 0.12, 20), b = 8 * Math.PI / 180;
  const pala = mesh(kanatLoft([0.16, 0.35, T.radius].map(r => ({ r, veter: r < 0.2 ? 0.12 : T.chord, burulma: b, profil: prof }))), M.kompozit, 'kuyruk-pala');
  for (let i = 0; i < T.blades; i++) { const p = pala.clone(); p.rotation.z = i * TAU / T.blades + 0.4; g.add(p); }
  g.add(cubuk([0, 0, -0.12], [0, 0, 0.12], 0.13, M.dokum, 'kuyruk-gobek'));
  return g;
}

/** Vertical surface as a NACA 00xx loft between two chords at the heights z0 < z1.
 *  hucum, firar: leading and trailing edge, each through two (x, z) points of the outline. */
export function dikey({ hucum, firar, z0, z1, t }, mat, name) {
  const at = ([[xa, za], [xb, zb]], z) => xa + (xb - xa) * (z - za) / (zb - za);
  const prof = nacaProfil(0, 0.4, t, 24);
  const m = mesh(kanatLoft([z0, (z0 + z1) / 2, z1].map((z) => {
    const xl = at(hucum, z), veter = at(firar, z) - xl;
    return { r: z, veter, burulma: 0, profil: prof, ileri: -(xl + 0.25 * veter) };
  })), mat, name);
  m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(   // span -> z, leading edge -> -x
    new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, -1, 0)));
  return m;
}

export function stabilizer(G, mat) {
  const S = G.stabiliser, prof = nacaProfil(0, 0.4, 0.12, 20);
  const m = mesh(kanatLoft([-S.span / 2, 0, S.span / 2].map(r => ({ r, veter: S.chord, burulma: 0, profil: prof }))), mat, 'stabilizer');
  m.rotation.z = Math.PI / 2;                       // span -> y, leading edge -> -x
  m.position.set(S.x + 0.25 * S.chord, 0, S.z + 0.05);
  return m;
}

export function inisTakimi(G, mat, lastik) {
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

function sistemler(G, M, kesit, renkli) {
  const g = new THREE.Group(); g.name = 'sistemler';
  const C = renkli ? {
    yakit: malzeme(RENK.yakit), guc: malzeme(RENK.guc, { metalness: 0.4 }), aktarma: malzeme(RENK.aktarma, { metalness: 0.4 }),
    bagaj: malzeme(RENK.bagaj), zemin: malzeme(RENK.zemin), koltuk: M.koltuk,
    samandira: malzeme(RENK.samandira), tup: malzeme(RENK.tup), inis: malzeme(RENK.inis, { transparent: true, opacity: 0.45 }),
  } : { yakit: M.dokum, guc: M.metalKoyu, aktarma: M.dokum, bagaj: M.doseme, zemin: M.doseme, koltuk: M.koltuk, samandira: M.doseme, tup: M.dokum };
  const [, , ty0, ty1, tz0, tz1] = G.fuel_tank, [fx0, fx1] = G.float_bay_x;
  const cell = yakitHucresi(G), pack = samandiraPaketi(G), [nx0, nx1, ny0, ny1, nz0, nz1] = G.float_bottle;
  for (const s of [-1, 1]) {
    const m = mesh(loftDelikli(cell, { dx: 0.08, kapak: { bas: true, son: true } }), C.yakit, 'yakit-tanki'); m.position.y = s * (ty0 + ty1) / 2; g.add(m);
    const paket = mesh(loftDelikli(pack, { kapak: { bas: true, son: true } }), C.samandira, 'samandira'); paket.position.y = m.position.y; g.add(paket);
    g.add(cubuk([(nx0 + nx1) / 2, s * ny0, (nz0 + nz1) / 2], [(nx0 + nx1) / 2, s * ny1, (nz0 + nz1) / 2], (nx1 - nx0) / 2, C.tup, 'azot-tupu', 28));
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

export function cam(G, Y, M) {
  const g = new THREE.Group(); g.name = 'camlar';
  g.add(mesh(yama(Y, { x0: 0.42, x1: 1.62, t0: -1.25, t1: 1.25, kaydir: 0.006 }), M.cam, 'on-cam'));
  const yan = (x0, x1, z0, z1, ad) => {
    for (const s of [-1, 1]) {
      const xm = (x0 + x1) / 2, ta = tZ(Y, xm, z1), tb = tZ(Y, xm, z0);
      g.add(mesh(yama(Y, { x0, x1, t0: s > 0 ? ta : -tb, t1: s > 0 ? tb : -ta, kaydir: 0.006 }), M.cam, `${ad}-${s > 0 ? 'sancak' : 'iskele'}`));
    }
  };
  yan(1.05, 2.40, 2.05, 2.75, 'kokpit-camı');
  const f = G.cabin.floor_z, [dx0, dx1, dh] = G.door, dm = (dx0 + dx1) / 2;
  for (const x of G.seats.rows) yan(x - 0.27, x + 0.27, f + 0.62, f + 1.15, 'kabin-camı');
  yan(dm - 0.2, dm + 0.2, f + 0.75, f + 1.25, 'kapi-camı');
  for (const s of [-1, 1]) {                                           // door outline on the skin
    const [ta, tb] = [f + dh, f].map((z) => s * tZ(Y, dm, z));
    g.add(mesh(yuzeyCizgisi(Y, dikdortgenYol(dx0, dx1, ta, tb), { r: 0.012, kapali: true }), M.conta, `kapi-${s > 0 ? 'sancak' : 'iskele'}`));
  }
  return g;
}

export function team3Kur(G, { kesit = false, renkli = kesit } = {}) {
  const M = heliMalzemeleri();
  const boya = new THREE.MeshPhysicalMaterial({ color: 0xdfe3e8, roughness: 0.42, metalness: 0.08, clearcoat: 0.6, clearcoatRoughness: 0.2, side: kesit ? THREE.DoubleSide : THREE.FrontSide });
  const grup = new THREE.Group(); grup.name = 'team3';
  const Y = izgaraYuzey(G.skins.body), yari = kesit ? [0, Math.PI] : null;   // theta in [0, pi]: starboard half
  grup.add(kabuk(Y, boya, 'govde', { tAralik: yari, kapak: { bas: !kesit } }));
  grup.add(kabuk(izgaraYuzey(G.skins.cowling), boya, 'kaporta', { tAralik: kesit ? [0, Math.PI / 2] : [-Math.PI / 2, Math.PI / 2] }));
  for (const s of kesit ? [1] : [-1, 1]) {
    const sp = kabuk(izgaraYuzey(G.skins.sponson), boya, 'sponson');
    sp.scale.y = s; grup.add(sp);   // port side mirrored
  }
  const [f0, f1, f2, f3] = G.fin, [v0, v1, v2, v3] = G.ventral_fin;    // outline corners, core constants
  grup.add(dikey({ hucum: [f0, f1], firar: [f3, f2], z0: f3[1], z1: f1[1], t: 0.15 }, boya, 'dikey-kuyruk'));
  grup.add(dikey({ hucum: [v3, v0], firar: [v2, v1], z0: v3[1], z1: v1[1], t: 0.12 }, boya, 'ventral'));
  grup.add(stabilizer(G, boya), inisTakimi(G, M.metalKoyu, M.conta), anaRotor(G, M, { palasiz: kesit }), kuyrukRotor(G, M));  // cutaway: blades off
  grup.add(sistemler(G, M, kesit, renkli));
  if (!kesit) grup.add(cam(G, Y, M));
  const K = G.cabin, E = G.engine, T = G.tail_rotor.hub, [tx0, tx1, , ty1, tz0] = G.fuel_tank;
  const etiketler = kesit ? [
    { ad: 'Fuel cells, 2 × in the sponsons', p: [(tx0 + tx1) / 2, -ty1, tz0], d: [-190, 90] },
    { ad: '16 passenger seats', p: [K.x[0] + 0.5, -0.94, K.floor_z + 0.9], d: [-170, 40] },
    { ad: 'Cockpit, 2 crew', p: [G.crew.x, -G.crew.y, K.floor_z + 1.0], d: [-120, -70] },
    { ad: G.engine_label ?? '2 × CT7-8A6 turboshaft', p: [(E.x[0] + E.x[1]) / 2, -E.y, E.z], d: [150, -120] },
    { ad: 'Main gearbox and mast', p: [G.mgb[0], 0, G.mgb[3]], d: [-120, -110] },
    { ad: `Baggage bay ${((G.baggage[1] - G.baggage[0]) * 2 * G.baggage[2] * (G.baggage[4] - G.baggage[3])).toFixed(2)} m³`, p: [(G.baggage[0] + G.baggage[1]) / 2, -G.baggage[2], G.baggage[4]], d: [170, 60] },
    { ad: 'Tail drive shaft, inside the boom', p: [12.0, 0, 2.81], d: [0, -110] },
    { ad: 'Tail rotor, 4 blades', p: T, d: [-60, -150] },
    { ad: 'Tricycle gear, all legs retract aft', p: [G.gear.main_x, -G.gear.track / 2, G.gear.wheel_r], d: [140, 70] },
    { ad: 'Stowed float pack', p: [(G.float_bay_x[0] + G.float_bay_x[1]) / 2, -ty1, tz0 + 0.5], d: [-90, 190] },
    { ad: 'N₂ bottle, one per sponson', p: [G.float_bottle[1], -G.float_bottle[3], (G.float_bottle[4] + G.float_bottle[5]) / 2], d: [250, 40] },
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
