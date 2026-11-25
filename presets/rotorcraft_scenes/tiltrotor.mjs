/* tiltrotor.mjs — sahne 5 için sade ama özenli bir tiltrotor bloğu (heli-parcalar'a ek değil, ayrı).
 *
 * Saf modül (three, DOM yok, rastgelelik yok). Helikopter kitiyle aynı çerçeve ve malzemeler:
 * +X ileri, +Y sol, +Z yukarı, metre; orijin kanat dönme ekseninin altında, z = 0 gövde altı.
 *
 *   const T = tiltrotorKur(M);               // M = heliMalzemeleri()
 *   T.userData.guncelle({ nacelleDeg, psi }); // 90° = helikopter kipi (itki yukarı), 0° = uçak kipi
 *
 * Ölçüler SINIF-TİPİK model seçimidir (marka/tip yok): proprotor yarıçapı 5,8 m
 * (rotorcraft-model AIRFRAMES.tiltrotor.radiusM ile aynı), kanat açıklığı nacelle
 * merkezleri arası 14 m, gövde ≈ 17,5 m. Üretim çizimi değildir.
 */
import * as THREE from 'three';
import { latheX, cylX, cylY } from '../core/geometry-axis.mjs';
import { superElipsGovde, loftDelikli, yama, nacaProfil, kanatLoft, TAU } from '../rotorcraft_blocks/heli-geometri.mjs';

export const TILT = Object.freeze({ R: 5.8, nacelleY: 7.0, pivotZ: 4.2, pivotX: 0.3, pala: 3 });

const v2 = (pts) => pts.map(([r, a]) => new THREE.Vector2(r, a));
function m(geo, mat) { const o = new THREE.Mesh(geo, mat); o.castShadow = true; o.receiveShadow = true; return o; }
const yatayCevir = new THREE.Matrix4().set(0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1);   // (x,y,z) → (y, −x, z): açıklık −Y, hücum +X
const dikeyCevir = new THREE.Matrix4().set(0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1);    // (x,y,z) → (y, z, x): açıklık +Z, hücum +X

export function tiltrotorKur(M) {
  const g = new THREE.Group(); g.name = 'tiltrotor';
  /* Gövde: süperelips istasyonlar; burun aşağı eğik, arka rampa yukarı kalkık. */
  const Y = superElipsGovde([
    { x: -9.6, zt: 3.72, zb: 3.30, zc: 3.52, w: 0.18, nt: 2.2, nb: 2.2 },
    { x: -7.2, zt: 3.62, zb: 2.55, zc: 3.05, w: 0.66, nt: 2.6, nb: 2.6 },
    { x: -4.0, zt: 3.62, zb: 1.15, zc: 2.30, w: 1.16, nt: 3.0, nb: 3.4 },
    { x: 0.0, zt: 3.72, zb: 0.86, zc: 2.20, w: 1.24, nt: 3.0, nb: 3.8 },
    { x: 4.0, zt: 3.68, zb: 0.86, zc: 2.15, w: 1.22, nt: 2.9, nb: 3.6 },
    { x: 6.1, zt: 3.40, zb: 0.98, zc: 2.08, w: 1.06, nt: 2.5, nb: 3.0 },
    { x: 7.4, zt: 2.78, zb: 1.30, zc: 1.98, w: 0.66, nt: 2.2, nb: 2.4 },
    { x: 8.1, zt: 2.20, zb: 1.86, zc: 2.02, w: 0.06, nt: 2.0, nb: 2.0 },
  ]);
  g.add(m(loftDelikli(Y, { dx: 0.1, dt: TAU / 96, kapak: { bas: true, son: true } }), M.boya));
  /* Ön cam ve yan camlar: gövde yüzeyinin kaydırılmış yamaları. */
  for (const h of [{ x0: 6.15, x1: 7.25, t0: -0.95, t1: 0.95 }, { x0: 5.0, x1: 6.0, t0: 0.85, t1: 1.35 }, { x0: 5.0, x1: 6.0, t0: -1.35, t1: -0.85 }]) {
    const c = m(yama(Y, { ...h, kaydir: 0.006, nx: 12, nt: 12 }), M.cam); c.castShadow = false; g.add(c);
  }
  /* Livre: şampanya ince şerit, cam hattının altında. */
  for (const t of [[1.62, 1.68], [-1.68, -1.62]]) g.add(m(yama(Y, { x0: -7.0, x1: 7.3, t0: t[0], t1: t[1], kaydir: 0.003, nx: 120, nt: 2 }), M.serit));
  /* Yan sponsonlar (iniş takımı yuvası). */
  const sp = superElipsGovde([
    { x: -2.6, zt: 1.75, zb: 1.05, zc: 1.35, w: 0.05, nt: 2, nb: 2 },
    { x: -1.6, zt: 1.85, zb: 0.92, zc: 1.32, w: 0.42, nt: 2.4, nb: 2.8 },
    { x: 2.0, zt: 1.85, zb: 0.92, zc: 1.32, w: 0.42, nt: 2.4, nb: 2.8 },
    { x: 3.0, zt: 1.75, zb: 1.05, zc: 1.35, w: 0.05, nt: 2, nb: 2 },
  ]);
  for (const s of [1, -1]) { const o = m(loftDelikli(sp, { dx: 0.12, dt: TAU / 40, kapak: { bas: true, son: true } }), M.boya); o.position.y = 1.18 * s; g.add(o); }
  /* Kanat sırtı kaportası. */
  const kp = superElipsGovde([
    { x: -2.4, zt: 3.70, zb: 3.40, zc: 3.55, w: 0.2, nt: 2, nb: 2 },
    { x: -1.2, zt: 4.22, zb: 3.40, zc: 3.60, w: 0.9, nt: 2.6, nb: 2 },
    { x: 1.8, zt: 4.26, zb: 3.40, zc: 3.60, w: 0.9, nt: 2.6, nb: 2 },
    { x: 3.0, zt: 3.72, zb: 3.40, zc: 3.55, w: 0.2, nt: 2, nb: 2 },
  ]);
  g.add(m(loftDelikli(kp, { dx: 0.1, dt: TAU / 64, kapak: { bas: true, son: true } }), M.boya));
  /* Kanat: NACA 0021-tipi kalın kesit, hafif ileri süpürme, uçlarda nacelle. */
  const kesit = nacaProfil(0.02, 0.4, 0.21, 30);
  const kanat = [];
  for (const y of [-6.4, -4.8, -3.2, -1.6, 0, 1.6, 3.2, 4.8, 6.4]) kanat.push({ r: y, veter: 2.55 - 0.06 * Math.abs(y) / 6.4, burulma: 0, profil: kesit, ileri: TILT.pivotX + 0.04 * Math.abs(y), yukari: 0 });
  const kg = kanatLoft(kanat, { eksenOran: 0.25 }); kg.applyMatrix4(yatayCevir); kg.computeVertexNormals(); kg.translate(0, 0, TILT.pivotZ);
  g.add(m(kg, M.boya));
  /* Flaperon çizgileri: firar kenarında ince koyu yarık. */
  /* Kuyruk: H-kuyruk, uçlarda iki dikey. */
  const ys = [-2.9, -1.45, 0, 1.45, 2.9].map(r => ({ r, veter: 1.65, burulma: 0, profil: nacaProfil(0, 0.4, 0.12, 22), ileri: -8.6, yukari: 0 }));
  const yg = kanatLoft(ys, { eksenOran: 0.25 }); yg.applyMatrix4(yatayCevir); yg.computeVertexNormals(); yg.translate(0, 0, 3.72);
  g.add(m(yg, M.boya));
  for (const s of [1, -1]) {
    const dk = [[3.0, 1.9, -8.45], [4.6, 1.55, -8.75], [6.0, 1.15, -9.05]].map(([z, v, x]) => ({ r: z, veter: v, burulma: 0, profil: nacaProfil(0, 0.4, 0.11, 22), ileri: x }));
    const dg = kanatLoft(dk, { eksenOran: 0.25 }); dg.applyMatrix4(dikeyCevir); dg.computeVertexNormals(); dg.translate(0, 2.9 * s, 0);
    g.add(m(dg, M.boya));
  }
  /* Nacelle + proprotor (iki yan; ters dönüş). */
  const nacelleler = [], rotorlar = [];
  const nacelleGeo = latheX(v2([[0, -2.3], [0.42, -2.25], [0.68, -1.6], [0.80, -0.6], [0.82, 0.6], [0.76, 1.6], [0.62, 2.3], [0.5, 2.6], [0, 2.62]]), 48, M.boya).geometry;
  const spinnerGeo = latheX(v2([[0, 0], [0.52, 0], [0.5, 0.25], [0.4, 0.6], [0.22, 0.88], [0, 0.98]]), 40, M.boyaAcik).geometry;
  const palaIst = [];
  for (const [r, c, tw] of [[0.55, 0.42, 34], [0.9, 0.66, 30], [1.8, 0.72, 22], [3.0, 0.66, 12], [4.2, 0.58, 4], [5.2, 0.5, -2], [5.8, 0.34, -5]]) {
    palaIst.push({ r, veter: c, burulma: tw * Math.PI / 180, profil: nacaProfil(0.02, 0.4, r < 1 ? 0.24 : 0.11, 24) });
  }
  const palaGeo = kanatLoft(palaIst); palaGeo.rotateY(-Math.PI / 2);   // açıklık → +Z, hücum +Y, kalınlık −X
  for (const s of [1, -1]) {
    const piv = new THREE.Group(); piv.position.set(TILT.pivotX, TILT.nacelleY * s, TILT.pivotZ); g.add(piv);
    piv.add(m(nacelleGeo, M.boya));
    const kol = cylY(0.16, 0.16, 0.5, 20, M.metalKoyu); kol.position.y = -0.3 * s; piv.add(kol);   // dönme mili yuvası
    const egz = cylX(0.18, 0.2, 0.3, 20, M.sicak); egz.position.set(-2.2, 0.35 * s, 0.35); piv.add(egz);
    const don = new THREE.Group(); don.position.x = 2.62; piv.add(don);
    don.add(m(spinnerGeo, M.boyaAcik));
    for (let i = 0; i < TILT.pala; i++) {
      const a = new THREE.Group(); a.rotation.x = i * TAU / TILT.pala; don.add(a);
      const p = m(palaGeo, M.kompozit); p.position.x = 0.2; p.scale.y = s; a.add(p);   // sol/sağ ters dönüş: hücum kenarı aynalanır
    }
    nacelleler.push(piv); rotorlar.push({ don, s });
  }
  g.userData.guncelle = ({ nacelleDeg = 90, psi = 0 } = {}) => {
    for (const n of nacelleler) n.rotation.y = -nacelleDeg * Math.PI / 180;
    for (const { don, s } of rotorlar) don.rotation.x = psi * s;
  };
  g.userData.guncelle({ nacelleDeg: 90, psi: 0 });
  g.userData.olcu = TILT;
  return g;
}
