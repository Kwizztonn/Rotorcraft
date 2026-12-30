// System pictures of the Team 3 aircraft, built from the same geometry file as team3_model.mjs.
//
// sistemKur(G, ad) returns { grup, etiketler } for ad = yakit (fuel), hidrolik (hydraulics),
// kumanda (flight controls), kokpit (cockpit), inis-acik / inis-kapali (main gear down / up) and
// deniz (ditching). Tanks, engines, gearbox, gear, floats, displays and skins have their design
// positions and sizes. Lines, valves, pumps, servos, rods, sticks and the rafts show the working
// principle; they are not sized.
import * as THREE from 'three';
import { TAU, loftDelikli, heliMalzemeleri } from '../sunumatik/presets/rotorcraft_blocks/heli-geometri.mjs';
import {
  RENK, malzeme, mesh, kutu, cubuk, izgaraYuzey, kabuk, samandiraPaketi, yakitHucresi, anaRotor,
  kuyrukRotor, dikey, stabilizer, inisTakimi, cam,
} from './team3_model.mjs';

const SISTEM = Object.freeze({ bir: 0x1f8a8a, iki: 0xe07a1f, motor: 0x8b939c, cubuk: 0x2458a6, sal: 0xd1495b, deniz: 0x4d93a8 });

/** Pipe or rod through the points, with a ball at each bend. */
function hat(noktalar, r, mat, ad) {
  const g = new THREE.Group(); g.name = ad;
  for (let i = 1; i < noktalar.length; i++) {
    g.add(cubuk(noktalar[i - 1], noktalar[i], r, mat, ad, 14));
    if (i < noktalar.length - 1) { const k = mesh(new THREE.SphereGeometry(r, 14, 10), mat, ad); k.position.set(...noktalar[i]); g.add(k); }
  }
  return g;
}

/** Half width of the skin at station x and height z (m); 0 where the skin does not reach z. */
function yariEn(grid, x, z) {
  const s = grid.reduce((a, b) => (Math.abs(b[0][0] - x) < Math.abs(a[0][0] - x) ? b : a));
  let en = 0;
  for (let i = 1; i < s.length; i++) {
    const [, ya, za] = s[i - 1], [, yb, zb] = s[i];
    if ((za - z) * (zb - z) <= 0 && za !== zb) en = Math.max(en, ya + (yb - ya) * (z - za) / (zb - za));
  }
  return en;
}

/** See-through skins; the names in "gizle" are left out. */
function camKabuk(G, opaklik = 0.16) {
  const mat = new THREE.MeshStandardMaterial({ color: 0x8fa3b8, roughness: 0.6, transparent: true, opacity: opaklik, depthWrite: false, side: THREE.DoubleSide });
  const g = new THREE.Group(); g.name = 'saydam';
  g.add(kabuk(izgaraYuzey(G.skins.body), mat, 'govde', { kapak: { bas: true } }));
  g.add(kabuk(izgaraYuzey(G.skins.cowling), mat, 'kaporta', { tAralik: [-Math.PI / 2, Math.PI / 2] }));
  for (const s of [-1, 1]) { const sp = kabuk(izgaraYuzey(G.skins.sponson), mat, 'sponson'); sp.scale.y = s; g.add(sp); }
  g.traverse((o) => { o.castShadow = false; o.receiveShadow = false; });
  return g;
}

function kuyruk(G, mat) {
  const g = new THREE.Group(), [f0, f1, f2, f3] = G.fin, [v0, v1, v2, v3] = G.ventral_fin;
  g.add(dikey({ hucum: [f0, f1], firar: [f3, f2], z0: f3[1], z1: f1[1], t: 0.15 }, mat, 'dikey-kuyruk'));
  g.add(dikey({ hucum: [v3, v0], firar: [v2, v1], z0: v3[1], z1: v1[1], t: 0.12 }, mat, 'ventral'));
  g.add(stabilizer(G, mat));
  return g;
}

/** Engines, main gearbox and mast at their design positions. */
function tahrik(G, M, motorMat) {
  const g = new THREE.Group(), E = G.engine, [mx0, mx1, mz0, mz1] = G.mgb;
  for (const s of [-1, 1]) {
    g.add(cubuk([E.x[0], s * E.y, E.z], [E.x[1], s * E.y, E.z], E.d / 2, motorMat, 'motor', 32));
    g.add(cubuk([E.x[1], s * E.y, E.z], [E.x[1] + 0.45, s * (E.y + 0.35), E.z + 0.12], 0.14, M.sicak, 'egzoz'));
  }
  g.add(kutu(mx0, mx1, -0.45, 0.45, mz0, mz1, malzeme(RENK.aktarma, { metalness: 0.4 }), 'mgb'));
  const { hub, ax } = eksen(G);
  g.add(cubuk(noktaEksen(hub, ax, -0.9), hub, 0.12, M.metal, 'mil'));
  return g;
}

/** Hub point and unit vector of the tilted rotor axis. */
function eksen(G) {
  const R = G.main_rotor, tl = R.tilt_deg * Math.PI / 180;
  return { hub: [R.hub[0], 0, R.hub[1]], ax: [-Math.sin(tl), 0, Math.cos(tl)] };
}
const noktaEksen = (hub, ax, d) => hub.map((v, i) => v + d * ax[i]);

/** Swashplate with three dual servos and the pitch links; returns the servo foot points. */
function kumandaBasi(G, M, servo1, servo2) {
  const g = new THREE.Group(), { hub, ax } = eksen(G), R = G.main_rotor, ust = G.mgb[3];
  const c = noktaEksen(hub, ax, -0.36), rs = 0.30, tl = R.tilt_deg * Math.PI / 180;
  const halka = (d, r, mat, ad) => g.add(cubuk(noktaEksen(c, ax, d), noktaEksen(c, ax, d + 0.05), r, mat, ad, 36));
  halka(-0.06, rs, M.celik, 'sabit-tabla'); halka(0.0, rs - 0.02, M.dokum, 'doner-tabla');
  const cevre = (d, r, a) => { const y = r * Math.sin(a), x = r * Math.cos(a), o = noktaEksen(c, ax, d); return [o[0] + x * Math.cos(tl), y, o[2] + x * Math.sin(tl)]; };
  for (let i = 0; i < R.blades; i++) {
    const a = (i + 0.5) * TAU / R.blades + 0.25;
    g.add(cubuk(cevre(0.05, rs - 0.05, a), cevre(0.24, 0.36, a), 0.014, M.celik, 'pitch-link', 10));
  }
  const ayak = [Math.PI, Math.PI / 3, -Math.PI / 3].map((a) => {
    const t = cevre(-0.06, rs - 0.03, a), alt = [t[0], t[1] * 1.15, ust - 0.02], orta = t.map((v, i) => (v + alt[i]) / 2);
    g.add(cubuk(alt, orta, 0.055, servo1, 'servo-1', 18), cubuk(orta, t.map((v, i) => orta[i] + 0.8 * (v - orta[i])), 0.045, servo2, 'servo-2', 18));
    g.add(cubuk(orta, t, 0.02, M.celik, 'servo-mili', 10));
    return { alt, orta };
  });
  return { grup: g, ayak };
}

function yakit(G, M) {
  const g = new THREE.Group(), hatMat = malzeme(0x9c4a0a), vana = malzeme(0x1c2530, { metalness: 0.5 });
  const [, tx1, ty0, ty1, tz0] = G.fuel_tank, E = G.engine, zemin = G.cabin.floor_z, x = 0.5 * (G.door[1] + tx1);
  const hucre = yakitHucresi(G), yan = (z) => yariEn(G.skins.body, x, z) - 0.06, zc = zemin - 0.14;
  g.add(tahrik(G, M, malzeme(RENK.guc, { metalness: 0.4 })), kuyruk(G, malzeme(0xc9d2dc, { transparent: true, opacity: 0.35 })), kuyrukRotor(G, M));
  for (const s of [-1, 1]) {
    const m = mesh(loftDelikli(hucre, { dx: 0.08, kapak: { bas: true, son: true } }), malzeme(RENK.yakit, { transparent: true, opacity: 0.82 }), 'yakit-tanki');
    m.position.y = s * (ty0 + ty1) / 2; g.add(m);
    const pompa = [x, s * (ty0 + 0.10), tz0 + 0.12];
    g.add(cubuk(pompa, [x, pompa[1], tz0 + 0.30], 0.07, vana, 'pompa'));
    const ust = G.skins.cowling[0][0][2] - 0.10, giris = [x, s * E.y, E.z - E.d / 2 + 0.02];
    g.add(hat([[x, pompa[1], tz0 + 0.22], [x, s * yan(zc), zc], [x, s * yan(2.0), 2.0], [x, s * yan(2.8), 2.8], [x, s * E.y, ust], giris], 0.028, hatMat, 'besleme'));
    const kes = [x, s * E.y, ust + 0.04];
    g.add(kutu(kes[0] - 0.07, kes[0] + 0.07, kes[1] - 0.07, kes[1] + 0.07, kes[2] - 0.05, kes[2] + 0.05, vana, 'kesme-vanasi'));
  }
  g.add(hat([[x, -yan(zc), zc], [x, yan(zc), zc]], 0.028, hatMat, 'capraz-besleme'), kutu(x - 0.09, x + 0.09, -0.09, 0.09, zc - 0.07, zc + 0.07, vana, 'capraz-vana'));
  const dolum = [5.95, G.sponson[3] - 0.06, 1.28];                                                             // starboard side only
  g.add(cubuk(dolum, [dolum[0], dolum[1] + 0.10, dolum[2]], 0.06, M.celik, 'dolum-baglantisi'));
  g.add(camKabuk(G), inisTakimi(G, M.metalKoyu, M.conta));
  return { grup: g, etiketler: [
    { ad: 'Fuel cell, one in each sponson', p: [6.2, -ty1, 1.1], d: [-150, 100] },
    { ad: 'Boost pump', p: [x, -(ty0 + 0.10), tz0 + 0.25], d: [150, 130] },
    { ad: 'Cross-feed valve, normally closed', p: [x, 0, zc], d: [-190, 80] },
    { ad: 'Shut-off valve at the firewall', p: [x, -E.y, G.skins.cowling[0][0][2] - 0.06], d: [270, -10] },
    { ad: 'Engine', p: [E.x[0] + 0.45, -E.y, E.z + 0.30], d: [170, -190] },
    { ad: 'Pressure connector, starboard side', p: dolum, d: [-60, -110] },
  ] };
}

function hidrolik(G, M) {
  const g = new THREE.Group(), bir = malzeme(SISTEM.bir), iki = malzeme(SISTEM.iki), [mx0, mx1, mz0, mz1] = G.mgb, T = G.tail_rotor.hub, L = G.gear;
  g.add(tahrik(G, M, malzeme(SISTEM.motor, { metalness: 0.3, transparent: true, opacity: 0.55 })), anaRotor(G, M, { palasiz: true }), kuyrukRotor(G, M), kuyruk(G, malzeme(0xc9d2dc, { transparent: true, opacity: 0.35 })));
  const bas = kumandaBasi(G, M, bir, iki); g.add(bas.grup);
  const zp = mz0 + 0.16, dep = [mx0 - 0.42, mx0 - 0.12];
  for (const [s, mat, ad] of [[-1, bir, '1'], [1, iki, '2']]) {
    g.add(cubuk([mx1, s * 0.25, zp], [mx1 + 0.22, s * 0.25, zp], 0.075, mat, `pompa-${ad}`));                   // pump on the gearbox
    g.add(kutu(dep[0], dep[1], s * 0.30 - 0.14, s * 0.30 + 0.14, mz0 + 0.02, mz0 + 0.27, mat, `depo-${ad}`));     // reservoir and manifold
    g.add(hat([[mx1 + 0.12, s * 0.25, zp], [mx1 + 0.12, s * 0.51, zp], [mx0 - 0.05, s * 0.51, zp], [dep[1], s * 0.36, zp]], 0.016, mat, `basinc-${ad}`));
    for (const a of bas.ayak) {
      const q = ad === '1' ? a.alt : a.orta;
      g.add(hat([[dep[0] + 0.15, s * 0.30, mz0 + 0.25], [dep[0] + 0.15, s * 0.30, mz1 + 0.05], [q[0], q[1] + s * 0.05, q[2] + 0.06]], 0.012, mat, `servo-hatti-${ad}`));
    }
    const boom = G.tail_shaft.path.slice(1).map(([x, z]) => [x, s * 0.10, z - 0.12]);
    g.add(hat([[mx1 + 0.17, s * 0.25, zp], ...boom.slice(0, -1), [T[0] - 0.25, s * 0.06, T[2] - 0.05]], 0.016, mat, `kuyruk-hatti-${ad}`));
  }
  g.add(cubuk([T[0] - 0.42, -0.02, T[2]], [T[0] - 0.29, -0.02, T[2]], 0.06, bir, 'kuyruk-servo-1'), cubuk([T[0] - 0.29, -0.02, T[2]], [T[0] - 0.16, -0.02, T[2]], 0.05, iki, 'kuyruk-servo-2'));
  // system 2: priority valve, then the gear legs, brakes and rotor brake
  const xv = dep[0] - 0.25, yv = yariEn(G.skins.body, xv, 2.6) - 0.08, za = G.cabin.floor_z - 0.12;
  g.add(kutu(xv - 0.1, xv + 0.1, 0.22, 0.38, mz0 - 0.08, mz0 + 0.08, malzeme(0x1c2530), 'oncelik-vanasi'));
  g.add(hat([[dep[0], 0.30, mz0 + 0.06], [xv, 0.30, mz0], [xv, yv - 0.35, 3.08], [xv, yv, 2.6], [xv, yv, za]], 0.016, iki, 'takim-hatti'));
  g.add(hat([[xv, yv, za], [xv, 0.4, za], [L.nose_x, 0.15, za - 0.05], [L.nose_x, 0, L.nose_trunnion_z]], 0.016, iki, 'burun-hatti'));
  for (const s of [-1, 1]) g.add(hat([[xv, s > 0 ? yv : 0.4, za], [xv, s * (s > 0 ? yv : 1.25), za], [L.main_x - 0.1, s * 1.25, za], [L.main_x, s * L.track / 2, L.main_trunnion_z]], 0.016, iki, 'ana-takim-hatti'));
  g.add(camKabuk(G, 0.13), inisTakimi(G, M.metalKoyu, M.conta));
  return { grup: g, etiketler: [
    { ad: 'System 1: reservoir and manifold', p: [dep[0] + 0.1, -0.40, mz0 + 0.12], d: [-315, 130] },
    { ad: 'System 2: reservoir and manifold', p: [dep[0] + 0.1, 0.30, mz0 + 0.27], d: [-250, -150] },
    { ad: 'One pump for each system on the gearbox', p: [mx1 + 0.2, -0.25, zp], d: [280, -215] },
    { ad: 'Three servos with two stages each', p: bas.ayak[0].orta, d: [-250, -230] },
    { ad: 'Priority valve of System 2', p: [xv, 0.30, mz0 + 0.02], d: [-235, -50] },
    { ad: 'Servo of the tail rotor, two stages', p: [T[0] - 0.29, 0, T[2]], d: [-170, -200] },
    { ad: 'Lines of System 2 to the landing gear', p: [xv, -1.25, za], d: [-110, 160] },
  ] };
}

function kumanda(G, M) {
  const g = new THREE.Group(), cub = malzeme(SISTEM.cubuk, { metalness: 0.3 }), pedal = malzeme(SISTEM.iki), gri = malzeme(SISTEM.motor, { metalness: 0.3, transparent: true, opacity: 0.4 });
  const f = G.cabin.floor_z, C = G.crew, T = G.tail_rotor.hub, xb = C.x + 1.05, zt = 3.13, [mx0, , mz0, mz1] = G.mgb;
  g.add(tahrik(G, M, gri), anaRotor(G, M, { palasiz: true }), kuyrukRotor(G, M), kuyruk(G, malzeme(0xc9d2dc, { transparent: true, opacity: 0.35 })));
  const bas = kumandaBasi(G, M, malzeme(SISTEM.bir), malzeme(SISTEM.iki)); g.add(bas.grup);
  for (const s of [-1, 1]) {
    const y = s * C.y;
    g.add(cubuk([C.x - 0.42, y, f - 0.06], [C.x - 0.36, y, f + 0.62], 0.022, cub, 'lovye'), cubuk([C.x + 0.10, y - 0.32, f + 0.02], [C.x - 0.28, y - 0.32, f + 0.36], 0.022, cub, 'kolektif'));
    for (const d of [-0.12, 0.12]) g.add(kutu(C.x - 0.78, C.x - 0.72, y + d - 0.05, y + d + 0.05, f + 0.05, f + 0.24, pedal, 'pedal'));
  }
  const alt = f - 0.08;
  g.add(cubuk([C.x - 0.42, -C.y, alt], [C.x - 0.42, C.y, alt], 0.016, cub, 'lovye-baglanti'), cubuk([C.x + 0.10, -C.y - 0.32, f], [C.x + 0.10, C.y - 0.32, f], 0.016, cub, 'kolektif-baglanti'), cubuk([C.x - 0.75, -C.y, f + 0.03], [C.x - 0.75, C.y, f + 0.03], 0.016, pedal, 'pedal-baglanti'));
  bas.ayak.forEach((a, i) => {
    const y = 0.10 * (i - 1), xs = i === 1 ? C.x + 0.10 : C.x - 0.42;                                        // two cyclic rods, one collective
    g.add(hat([[xs, y, alt], [xb, y, alt], [xb, y, zt], [mx0 - 0.25, y, zt], [mx0 - 0.25, y, mz1 + 0.03], [a.alt[0], a.alt[1], mz1 + 0.03]], 0.014, cub, 'kumanda-cubugu'));
  });
  g.add(kutu(mx0 - 0.34, mx0 - 0.16, -0.2, 0.2, mz0 + 0.12, mz0 + 0.32, malzeme(0x1c2530), 'karistirici'));
  const boom = G.tail_shaft.path.slice(1, -1).map(([x, z]) => [x, 0.16, z - 0.12]);
  g.add(hat([[C.x - 0.75, 0.24, f + 0.03], [C.x - 0.75, 0.24, alt], [xb, 0.24, alt], [xb, 0.24, zt], [G.mgb[1] + 0.2, 0.24, zt], ...boom, [T[0] - 0.42, 0.02, T[2] - 0.02]], 0.014, pedal, 'pedal-cubugu'));
  g.add(cubuk([T[0] - 0.42, -0.02, T[2]], [T[0] - 0.29, -0.02, T[2]], 0.06, malzeme(SISTEM.bir), 'kuyruk-servo-1'), cubuk([T[0] - 0.29, -0.02, T[2]], [T[0] - 0.16, -0.02, T[2]], 0.05, malzeme(SISTEM.iki), 'kuyruk-servo-2'));
  g.add(camKabuk(G, 0.13), inisTakimi(G, malzeme(SISTEM.motor, { transparent: true, opacity: 0.35 }), malzeme(0x3a4048, { transparent: true, opacity: 0.35 })));
  return { grup: g, etiketler: [
    { ad: 'Cyclic and collective sticks', p: [C.x - 0.36, -C.y, f + 0.6], d: [120, 235] },
    { ad: 'Pedals', p: [C.x - 0.75, -C.y, f + 0.15], d: [60, 130] },
    { ad: 'Mixing unit', p: [mx0 - 0.25, -0.2, mz0 + 0.25], d: [-200, -200] },
    { ad: 'Swashplate and three servos', p: bas.ayak[2].orta, d: [290, -190] },
    { ad: 'Rods to the main rotor', p: [4.6, -0.10, zt], d: [-200, -120] },
    { ad: 'Pedal rod to the tail rotor', p: [12.4, 0.16, 2.70], d: [30, 130] },
    { ad: 'Fourth servo: pitch of the tail rotor', p: [T[0] - 0.29, 0, T[2]], d: [-190, -190] },
  ] };
}

/** Port sponson with cell, float pack, gas bottle and the main leg, extended or retracted. */
function inis(G, M, kapali) {
  const g = new THREE.Group(), L = G.gear, y = L.track / 2, [, , ty0, ty1] = G.fuel_tank, [nx0, nx1, ny0, ny1, nz0, nz1] = G.float_bottle;
  const saydam = new THREE.MeshStandardMaterial({ color: 0x8fa3b8, roughness: 0.6, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide });
  g.add(kabuk(izgaraYuzey(G.skins.sponson), saydam, 'sponson'));
  const h = mesh(loftDelikli(yakitHucresi(G), { dx: 0.08, kapak: { bas: true, son: true } }), malzeme(RENK.yakit), 'yakit-tanki'); h.position.y = (ty0 + ty1) / 2; g.add(h);
  const p = mesh(loftDelikli(samandiraPaketi(G), { kapak: { bas: true, son: true } }), malzeme(RENK.samandira), 'samandira'); p.position.y = h.position.y; g.add(p);
  g.add(cubuk([(nx0 + nx1) / 2, ny0, (nz0 + nz1) / 2], [(nx0 + nx1) / 2, ny1, (nz0 + nz1) / 2], (nx1 - nx0) / 2, malzeme(RENK.tup), 'azot-tupu', 28));
  const [sx0, sx1, sz0, sz1] = L.main_stowed_box, mafsal = [L.main_x, y, L.main_trunnion_z];
  const dingil = kapali ? [(sx0 + sx1) / 2, y, (sz0 + sz1) / 2] : [L.main_x, y, L.wheel_r];
  const teker = mesh(new THREE.CylinderGeometry(L.wheel_r, L.wheel_r, 0.2, 40), M.conta, 'teker'); teker.position.set(...dingil);
  const jant = mesh(new THREE.CylinderGeometry(0.55 * L.wheel_r, 0.55 * L.wheel_r, 0.21, 32), M.metal, 'jant'); jant.position.set(...dingil);
  g.add(teker, jant, cubuk(mafsal, dingil, 0.06, M.metalKoyu, 'ana-dikme'), cubuk([mafsal[0], y - 0.2, mafsal[2]], [mafsal[0], y + 0.2, mafsal[2]], 0.05, M.celik, 'mafsal'));
  g.add(cubuk([mafsal[0] + 0.62, y - 0.12, mafsal[2] + 0.22], mafsal.map((v, i) => v + 0.45 * (dingil[i] - v) + (i === 1 ? -0.12 : 0)), 0.03, malzeme(SISTEM.iki), 'kaldirma-silindiri'));
  g.scale.y = -1;                                                                                              // built to starboard, shown to port
  return { grup: g, etiketler: [
    { ad: 'Fuel cell', p: [6.4, -ty1, 1.1], d: [0, -190] },
    { ad: 'Float pack', p: [(G.float_bay_x[0] + G.float_bay_x[1]) / 2, -ty1, 1.2], d: [-120, -230] },
    { ad: 'Gas bottle', p: [(nx0 + nx1) / 2, -ny1, nz1 - 0.05], d: [110, -170] },
    { ad: kapali ? 'Main wheel, retracted' : 'Main wheel, extended', p: [dingil[0], -y - 0.1, dingil[2]], d: kapali ? [60, 230] : [230, 95] },
    // the retracted wheel hides the actuator, which is named in the picture with the gear extended
    ...(kapali ? [] : [{ ad: 'Actuator', p: [mafsal[0] + 0.5, 0.12 - y, mafsal[2] + 0.14], d: [190, -60] }]),
  ] };
}

function deniz(G, M) {
  const g = new THREE.Group(), F = G.floats, Y = izgaraYuzey(G.skins.body), sari = malzeme(RENK.samandira), w = F.waterline_z;
  const boya = new THREE.MeshPhysicalMaterial({ color: 0xdfe3e8, roughness: 0.42, metalness: 0.08, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  g.add(kabuk(Y, boya, 'govde', { kapak: { bas: true } }), kabuk(izgaraYuzey(G.skins.cowling), boya, 'kaporta', { tAralik: [-Math.PI / 2, Math.PI / 2] }), kuyruk(G, boya), anaRotor(G, M), kuyrukRotor(G, M), cam(G, Y, M));
  for (const s of [-1, 1]) {
    const sp = kabuk(izgaraYuzey(G.skins.sponson), boya, 'sponson'); sp.scale.y = s; g.add(sp);
    for (const f of [F.nose, F.sponson]) {
      const r = f.d / 2, m = mesh(new THREE.CapsuleGeometry(r, f.x[1] - f.x[0] - 2 * r, 12, 36), sari, 'samandira-acik');
      m.rotation.z = Math.PI / 2; m.position.set((f.x[0] + f.x[1]) / 2, s * f.y, f.z); g.add(m);
    }
  }
  const salMat = malzeme(SISTEM.sal), xs = (G.door[0] + G.door[1]) / 2, ys = F.sponson.y + F.sponson.d / 2 + 1.75;
  for (const s of [-1, 1]) {
    for (const [z, r] of [[0.10, 0.16], [0.36, 0.14]]) { const t = mesh(new THREE.TorusGeometry(1.5, r, 16, 48), salMat, 'sal'); t.position.set(xs, s * ys, w + z); g.add(t); }
    const taban = mesh(new THREE.CylinderGeometry(1.5, 1.5, 0.05, 40), salMat, 'sal-tabani'); taban.rotation.x = Math.PI / 2; taban.position.set(xs, s * ys, w + 0.08); g.add(taban);
  }
  const su = mesh(new THREE.CircleGeometry(11.5, 96), new THREE.MeshStandardMaterial({ color: SISTEM.deniz, roughness: 0.25, transparent: true, opacity: 0.62, side: THREE.DoubleSide }), 'su');
  su.position.set(8.6, 0, w); su.castShadow = false; g.add(su);
  return { grup: g, etiketler: [
    { ad: 'Nose floats', p: [F.nose.x[0] + 0.2, -F.nose.y - 0.2, w], d: [-40, 130] },
    { ad: 'Sponson floats', p: [5.7, -F.sponson.y - 0.3, w], d: [-190, 140] },
    { ad: 'Aft cabin door', p: [xs, -1.42, 2.3], d: [160, -230] },
    { ad: 'Raft, one at each door', p: [xs + 0.9, -ys - 1.1, w + 0.3], d: [170, 60] },
  ] };
}

/** Cockpit from behind and above, without the seats: panel, displays, centre console and controls. */
function kokpit(G, M) {
  const g = new THREE.Group(), f = G.cabin.floor_z, px = G.panel_x, C = G.crew, Y = izgaraYuzey(G.skins.body), x1 = G.cabin.x[0];
  const kab = new THREE.MeshStandardMaterial({ color: 0x9fb0c2, roughness: 0.7, transparent: true, opacity: 0.30, depthWrite: false, side: THREE.DoubleSide });
  const govde = G.skins.body.filter((s) => s[0][0] <= x1);
  g.add(kabuk(izgaraYuzey(govde), kab, 'govde', { kapak: { bas: true } }), kutu(px - 0.25, x1, -0.9, 0.9, f - 0.05, f, malzeme(RENK.zemin), 'kokpit-tabani'));
  g.add(kutu(px - 0.06, px + 0.06, -0.95, 0.95, f + 0.45, f + 0.82, M.panel, 'panel'), kutu(px - 0.16, px + 0.12, -1.0, 1.0, f + 0.82, f + 0.85, malzeme(0x3b4754), 'gunesluk'));
  const camlar = cam(G, Y, M);
  camlar.children = camlar.children.filter((o) => o.name === 'on-cam' || o.name.startsWith('kokpit'));
  g.add(camlar);
  const ekran = (y, z, w, h, mat, ad) => { const e = mesh(new THREE.PlaneGeometry(w, h), mat, ad); e.position.set(px + 0.066, y, z); e.rotation.set(Math.PI / 2, Math.PI / 2, 0); g.add(e); };
  for (const [i, y] of [-0.7, -0.25, 0.25, 0.7].entries()) ekran(y, f + 0.64, 0.34, 0.27, i % 3 ? M.mfd : M.pfd, 'ekran');
  ekran(0, f + 0.70, 0.11, 0.11, M.pfd, 'yedek-gosterge');
  g.add(kutu(px + 0.06, C.x + 0.35, -0.13, 0.13, f, f + 0.42, M.panel, 'orta-konsol'));
  const cub = malzeme(SISTEM.cubuk, { metalness: 0.3 }), pedal = malzeme(SISTEM.iki);
  for (const s of [-1, 1]) {
    const y = s * C.y;
    g.add(cubuk([C.x - 0.42, y, f], [C.x - 0.36, y, f + 0.62], 0.022, cub, 'lovye'), cubuk([C.x + 0.10, y - 0.30, f + 0.02], [C.x - 0.28, y - 0.30, f + 0.36], 0.022, cub, 'kolektif'));
    for (const d of [-0.12, 0.12]) g.add(kutu(C.x - 0.68, C.x - 0.63, y + d - 0.05, y + d + 0.05, f + 0.05, f + 0.24, pedal, 'pedal'));
  }
  return { grup: g, etiketler: [
    { ad: 'Two displays for each pilot', p: [px + 0.07, -0.7, f + 0.68], d: [-150, -260] },
    { ad: 'Standby instrument', p: [px + 0.07, 0, f + 0.70], d: [0, -300] },
    { ad: 'Cyclic stick', p: [C.x - 0.36, C.y, f + 0.6], d: [330, -60] },
    { ad: 'Collective lever', p: [C.x - 0.25, C.y - 0.30, f + 0.34], d: [330, 160] },
    { ad: 'Pedals', p: [C.x - 0.63, C.y + 0.12, f + 0.15], d: [230, 60] },
    { ad: 'Centre console', p: [C.x + 0.2, 0, f + 0.42], d: [-300, 190] },
  ] };
}

const KUR = {
  yakit, hidrolik, kumanda, kokpit, deniz, 'inis-acik': (G, M) => inis(G, M, false), 'inis-kapali': (G, M) => inis(G, M, true),
};

export function sistemKur(G, ad) {
  if (!KUR[ad]) throw new Error(`unknown system picture: ${ad}`);
  const r = KUR[ad](G, heliMalzemeleri());
  r.grup.name = ad;
  if (ad !== 'deniz') r.grup.traverse((o) => { o.castShadow = false; });                                       // a clear skin throws no shadow
  return r;
}
