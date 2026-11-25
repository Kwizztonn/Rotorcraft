/* heli-parcalar.mjs — AYRI AYRI tasarlanmış bloklardan hafif çift motorlu helikopter.
 *
 * Saf modül (three.js, DOM yok, zamanlayıcı yok, rastgelelik yok). Bloklar
 * birbirine bağımlı değildir; hepsi aynı HELİKOPTER ÇERÇEVESİNDE kurulur
 * (+X ileri, +Y sol, +Z yukarı, metre; orijin: ana rotor mili ekseni, z = 0
 * kızak altı / zemin). Böylece `helikopterKur()` blokları dönüşümsüz yan yana
 * koyar ve montaj animasyonu her bloğu kendi yuvasına geri getirir.
 *
 * DIŞA AKTARIM (başka sayfalar bunu kullanır — rotorcraft_anatomy/dynamics/scenes)
 *   BLOKLAR                     [{ id, ad, gorev, olcu, kaynak }] — kütüphane sırası
 *   MONTAJ_SIRASI               [{ id, gelis: [dx,dy,dz], baslangic, sure, adim }]
 *   OLCU                        sınıf-tipik ölçüler (kaynakları README'de)
 *   KUYRUK_ORANI                kuyruk / ana rotor devir oranı (= 5,5)
 *   heliMalzemeleri()           paylaşılan malzeme takımı (heli-geometri.mjs)
 *   blokKur(id, { M, kaportaAcik, milKaportasi })  → THREE.Group (adlı, userData.blok = id)
 *   helikopterKur({ M, kaportaAcik, milKaportasi }) → THREE.Group 'helikopter' (10 blok)
 *   rotorGuncelle(kok, { psi, kolektif, boyuna, yanal, kuyrukHatve })
 *        → { palaHatve: [4], egikTabla: { egimXDeg, egimYDeg, yukselmeM }, kuyrukPsi }
 *        Hem tam helikopterde hem tek blokta çalışır (blok içindeki rig'leri bulur).
 *   egikTablaPozu(kolektif, boyuna, yanal) → { rotX, rotY, yukselme } (saf; rotorcraft-model.swashplateState'ten)
 *   rotorAzimutu(t, { rpm, yavaslatma }) → ana rotor azimutu (rad)
 *   montajPozu(kok, t)          → montaj koreografisini t saniyesine uygular; { adim, bitti, ilerleme }
 *   montajToplamSure            koreografinin uzunluğu (s)
 *   heliMontajBeyani(THREE, kok, { assemblyFromScene }) → { parts, nodes } patlatma için beyan
 *
 * Ölçek: ana rotor Ø 11,0 m, kuyruk rotoru Ø 2,0 m, gövde ≈ 11,4 m, gövde
 * genişliği 1,63 m, yükseklik ≈ 3,3 m — README "Kaynaklar".
 */
import * as THREE from 'three';
import {
  cylX, cylY, cylZ, coneX, latheX, latheY, latheZ, latheXYonlu, PHI_X, pahliKutuGeo, kureGeoZ,
} from '../core/geometry-axis.mjs';
import { swashplateState, rad } from './rotorcraft-model.mjs';
import {
  TAU, superElipsGovde, loftDelikli, yama, yuzeyCizgisi, dikdortgenYol, supur, nacaProfil,
  kanatLoft, cubukYerlestir, heliMalzemeleri,
} from './heli-geometri.mjs';

export { heliMalzemeleri };

/* ── ÖLÇÜLER ─────────────────────────────────────────────────────────── */
/* Team 3 change: a page may set globalThis.HELI_OLCU before importing this kit to override any of the
   values below (rotor radius, blade count, chord, twist, rpm …). Defaults are unchanged. */
const OLCU_EK = (typeof globalThis !== 'undefined' && globalThis.HELI_OLCU) || {};
export const OLCU = Object.freeze({
  palaBurulmaDeg: -10,     // doğrusal burulma (°/R), 0,75R'de 0
  ...{
  anaRotorR: 5.5,          // Ø 11,00 m — EASA TCDS R.005 (A109); Bell 429 Ø 10,97 m (EASA TCDS IM.R.506)
  kuyrukRotorR: 1.0,       // Ø 2,00 m — EASA TCDS R.005 (A109 sonraki modeller)
  anaRotorDevir: 385,      // %100 NR = 385 dev/dk — EASA TCDS R.005 (A109)
  palaSayisi: 4,           // A109 ve Bell 429: dört palalı ana rotor (TCDS)
  kuyrukPalaSayisi: 4,     // Bell 429: dört palalı kuyruk rotoru (TCDS IM.R.506)
  palaVeter: 0.30,         // VARSAYIM: dolgunluk σ = Nc/(πR) ≈ 0,07 → c ≈ 0,30 m (doğrulanmadı)
  govdeGenislik: 1.63,     // Bell 429 gövde genişliği (TCDS IM.R.506)
  govdeUzunluk: 11.45,     // A109 gövde uzunluğu (TCDS R.005); modelde burun–dikey stabilizör ≈ 11,4 m
  yukseklik: 3.30,         // A109 (TCDS R.005); Bell 429 3,23 m
  kizakIz: 2.10,           // model seçimi (kaynak yok)
  gobekZ: 3.14,            // rotor göbeği yüksekliği (model; tepe kapak ≈ 3,30 m = TCDS yüksekliği)
  },
  ...OLCU_EK,
});
/* Kuyruk rotoru devir oranı. TCDS'ler kuyruk rotoru devrini vermez; oran EŞİT
   UÇ HIZI varsayımıyla türetilir: Ω_k·R_k = Ω_a·R_a  ⇒  Ω_k/Ω_a = R_a/R_k = 5,5.
   (Uç hızı 2π·385/60·5,5 ≈ 222 m/s.) Varsayımdır, ölçüm değildir. */
export const KUYRUK_ORANI = OLCU.anaRotorR / OLCU.kuyrukRotorR;

const MAST = new THREE.Vector3(0, 0, 0);
const GOBEK_Z = OLCU.gobekZ;
export const EGIK_Z0 = 2.84;     // eğik tabla merkezi (kolektif 0)
const HORN_KOL = 0.14;           // hatve kolu (hücum kenarı yönünde), m
const HORN_R = 0.28;             // hatve kolu ucunun mil eksenine radyal uzaklığı
const LUG_R = Math.hypot(HORN_R, HORN_KOL);
export const LUG_FAZ = Math.atan2(HORN_KOL, HORN_R);   // hatve çubuğu palayı ≈ 26,6° önden tutar
const KONLAMA = rad(2.5);                       // pala ön konlama açısı
const KUYRUK_MERKEZ = new THREE.Vector3(-6.62, 0.30, 2.18);
const TGB_MERKEZ = new THREE.Vector3(-6.62, 0.06, 2.18);

/* ── küçük yardımcılar ──────────────────────────────────────────────── */
const V = (x, y, z) => new THREE.Vector3(x, y, z);
function m(geo, mat, { golgeAt = true, golgeAl = true } = {}) {
  const o = new THREE.Mesh(geo, mat);
  o.castShadow = golgeAt; o.receiveShadow = golgeAl;
  return o;
}
function grup(ad) { const g = new THREE.Group(); if (ad) g.name = ad; return g; }
function kutu(M, mat, en, boy, der, pah = 0.006) { return m(pahliKutuGeo(en, boy, der, pah), mat); }
function yerlestir(o, x, y, z) { o.position.set(x, y, z); return o; }
function golgele(o, at = true, al = true) { o.traverse(n => { if (n.isMesh) { n.castShadow = at; n.receiveShadow = al; } }); return o; }
/** Torus, ekseni X (halka YZ düzleminde). */
function halkaX(R, r, mat, seg = 48) { const g = new THREE.TorusGeometry(R, r, 8, seg); g.rotateY(Math.PI / 2); return m(g, mat); }
/** Torus, ekseni Z (halka XY düzleminde). */
function halkaZ(R, r, mat, seg = 48) { return m(new THREE.TorusGeometry(R, r, 8, seg), mat); }
/** Torus, ekseni Y. */
function halkaY(R, r, mat, seg = 48) { const g = new THREE.TorusGeometry(R, r, 8, seg); g.rotateX(Math.PI / 2); return m(g, mat); }
/** a→b arasında çubuk (Y eksenli birim silindir). */
function cubuk(mat, r, a, b, seg = 12) { return cubukYerlestir(m(cylY(r, r, 1, seg, mat).geometry, mat), a, b); }
/** Altıgen cıvata başları, Z eksenli halka üzerinde. */
function civataHalkasi(mat, R, n, z, d = 0.012) {
  const g = grup();
  for (let i = 0; i < n; i++) {
    const a = i * TAU / n;
    const b = cylZ(d, d, d * 0.7, 6, mat);
    b.position.set(Math.cos(a) * R, Math.sin(a) * R, z);
    b.rotation.z = a;
    g.add(b);
  }
  return golgele(g, false, true);
}
/** Profil noktaları [[r, eksen]] → Vector2 */
const v2 = (pts) => pts.map(([r, a]) => new THREE.Vector2(r, a));
/** Basit süpürülmüş açıklık bıçağı (anten, tel kesici): XZ düzleminde çokgen, Y'de kalınlık. */
function bicak(mat, pts, kal = 0.012) {
  const s = new THREE.Shape(pts.map(([x, z]) => new THREE.Vector2(x, z)));
  const g = new THREE.ExtrudeGeometry(s, { depth: kal, bevelEnabled: true, bevelThickness: 0.002, bevelSize: 0.002, bevelSegments: 1 });
  g.translate(0, 0, -kal / 2);
  g.rotateX(Math.PI / 2);                 // şekil düzlemi XY → XZ (y → z), kalınlık −Y
  return m(g, mat);
}
/** 2-çubuklu bağlantının diz noktası (makas): A, B uçlar; L1, L2 kollar; u tercih edilen bükülme yönü. */
function diz(A, B, L1, L2, u) {
  const d = B.clone().sub(A), D = Math.max(1e-6, d.length());
  const e = d.multiplyScalar(1 / D);
  const a = (L1 * L1 - L2 * L2 + D * D) / (2 * D);
  const h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  const up = u.clone().addScaledVector(e, -u.dot(e)).normalize();
  return A.clone().addScaledVector(e, a).addScaledVector(up, h);
}

/* ══════════════════════════════════════════════════════════════════════
   1) GÖVDE / KABİN
   ══════════════════════════════════════════════════════════════════════ */
/* Gövde istasyonları (x artan). Burun: profil ucu PCHIP ile ara değerlenir. */
export const GOVDE_ISTASYON = Object.freeze([
  { x: -2.25, zt: 2.09, zb: 1.51, zc: 1.80, w: 0.38, nt: 2.2, nb: 2.2 },
  { x: -1.60, zt: 2.06, zb: 0.80, zc: 1.28, w: 0.70, nt: 2.6, nb: 2.8 },
  { x: -1.00, zt: 2.07, zb: 0.57, zc: 1.12, w: 0.80, nt: 2.9, nb: 3.6 },
  { x: 0.00, zt: 2.08, zb: 0.55, zc: 1.10, w: 0.815, nt: 3.0, nb: 3.8 },
  { x: 1.60, zt: 2.08, zb: 0.55, zc: 1.10, w: 0.815, nt: 3.0, nb: 3.8 },
  { x: 2.45, zt: 2.02, zb: 0.55, zc: 1.02, w: 0.80, nt: 2.7, nb: 3.5 },
  { x: 3.10, zt: 1.82, zb: 0.555, zc: 0.92, w: 0.74, nt: 2.4, nb: 3.1 },
  { x: 3.62, zt: 1.47, zb: 0.58, zc: 0.83, w: 0.57, nt: 2.2, nb: 2.7 },
  { x: 3.92, zt: 1.16, zb: 0.63, zc: 0.79, w: 0.31, nt: 2.1, nb: 2.3 },
  { x: 4.05, zt: 0.86, zb: 0.76, zc: 0.80, w: 0.025, nt: 2.0, nb: 2.0 },
]);
/* Camlar (sol yan; sağ yan θ → −θ ile aynalanır). */
export const PENCERELER = Object.freeze([
  { ad: 'on-cam', x0: 2.45, x1: 3.45, t0: 0.06, t1: 1.02 },
  { ad: 'cene-cami', x0: 3.18, x1: 3.78, t0: 1.78, t1: 2.48 },
  { ad: 'kokpit-kapi-cami', x0: 1.48, x1: 2.30, t0: 1.04, t1: 1.54 },
  { ad: 'kabin-kapi-cami', x0: -0.48, x1: 0.88, t0: 1.06, t1: 1.52 },
  { ad: 'arka-cam', x0: -1.40, x1: -0.86, t0: 1.08, t1: 1.50 },
]);
const ayna = (h) => ({ ...h, t0: -h.t1, t1: -h.t0 });

function govdeKur(M) {
  const g = grup('govde');
  const Y = superElipsGovde(GOVDE_ISTASYON);
  const delik = [...PENCERELER, ...PENCERELER.map(ayna)];
  /* Dış kabuk: koyu antrasit metalik boya. */
  const kabuk = m(loftDelikli(Y, { dx: 0.05, dt: TAU / 120, delikler: delik, kapak: { bas: true } }), M.boya);
  kabuk.name = '';
  g.add(kabuk);
  /* İç kaplama: aynı delikler, 25 mm içeride, arka yüzü görünen koyu döşeme.
     Camdan bakınca boşluk değil KABİN görünür. */
  g.add(m(loftDelikli(Y, { dx: 0.08, dt: TAU / 72, delikler: delik, kaydir: -0.025, x0: -1.95 }), M.ic, { golgeAt: false, golgeAl: false }));
  /* Camlar + çerçeveler. */
  for (const h of delik) {
    g.add(m(yama(Y, { ...h, kaydir: -0.004, nx: 14, nt: 12 }), M.cam, { golgeAt: false, golgeAl: false }));
    g.add(m(yuzeyCizgisi(Y, dikdortgenYol(h.x0, h.x1, h.t0, h.t1), { r: 0.013, kaydir: 0.003, kapali: true, adim: 0.025 }), M.cerceve));
  }
  /* Livre: tek ton şampanya şerit, cam hattının altında burundan kuyruğa. */
  for (const s of [1, -1]) {
    const t0 = s > 0 ? 1.63 : -1.72, t1 = s > 0 ? 1.72 : -1.63;
    g.add(m(yama(Y, { x0: -2.25, x1: 3.84, t0, t1, kaydir: 0.0014, nx: 140, nt: 3 }), M.serit));
  }
  /* Panel derzleri: kapılar, burun kapağı, bagaj kapağı, istasyon ekleri. */
  const derz = (yol, kapali = true) => g.add(m(yuzeyCizgisi(Y, yol, { r: 0.0042, kaydir: 0.0012, kapali, adim: 0.03, radyal: 5 }), M.oluk, { golgeAt: false }));
  for (const s of [1, -1]) {
    const T = (a) => a * s;
    derz(dikdortgenYol(1.38, 2.40, T(0.98), T(2.30)));        // kokpit kapısı
    derz(dikdortgenYol(-0.62, 1.02, T(0.98), T(2.27)));       // kayar kabin kapısı
    derz(dikdortgenYol(2.62, 3.08, T(1.82), T(2.36)));        // burun aviyonik kapağı
    derz(dikdortgenYol(-2.05, -1.62, T(1.18), T(1.92)));      // bagaj kapağı
    derz([[3.62, T(1.15)], [3.62, T(Math.PI - 0.001)]], false);   // radom eki
    derz([[-1.45, T(2.75)], [3.55, T(2.75)]], false);         // karın boyuna derzi
    /* Kayar kapı rayı: kapının arkasından gövde boyunca, cam hattının hemen altında. */
    g.add(m(yuzeyCizgisi(Y, [[-1.62, T(1.585)], [1.02, T(1.585)]], { r: 0.011, kaydir: 0.011, adim: 0.04, radyal: 8 }), M.metalKoyu));
    g.add(m(yuzeyCizgisi(Y, [[-1.55, T(2.22)], [0.98, T(2.22)]], { r: 0.008, kaydir: 0.008, adim: 0.04, radyal: 6 }), M.metalKoyu));
    /* Kapı kolları: yüzeyden kalkan küçük U tutamaklar. */
    for (const [x, t] of [[1.52, 1.74], [0.86, 1.72]]) {
      const p = Y.P(x, T(t)), n = Y.N(x, T(t));
      const a = p.clone().addScaledVector(n, 0.004), b = p.clone().addScaledVector(n, 0.035);
      const egri = new THREE.CatmullRomCurve3([a, b.clone().add(V(0.02, 0, 0)), b.clone().add(V(-0.12, 0, 0)), a.clone().add(V(-0.14, 0, 0))]);
      g.add(m(supur(egri, 0.008, { seg: 16, radyal: 8 }), M.metal));
    }
    /* Pitot tüpleri: burun üstünde L biçimli. */
    {
      const p = Y.P(3.80, T(0.78)), n = Y.N(3.80, T(0.78));
      const a = p.clone().addScaledVector(n, -0.01), b = p.clone().addScaledVector(n, 0.07);
      const egri = new THREE.CatmullRomCurve3([a, b, b.clone().add(V(0.05, 0, 0.004)), b.clone().add(V(0.2, 0, 0.006))]);
      g.add(m(supur(egri, (u) => (u < 0.5 ? 0.009 : 0.0055), { seg: 24, radyal: 8, kapak: true }), M.metal));
    }
    /* Alt sponsonlar: kabin altında, kapı eşiğinin altında kalan yakıt sponsonları. */
    const sp = superElipsGovde([
      { x: -0.85, zt: 0.60, zb: 0.48, zc: 0.55, w: 0.02, nt: 2, nb: 2 },
      { x: -0.55, zt: 0.66, zb: 0.43, zc: 0.56, w: 0.15, nt: 2.4, nb: 2.6 },
      { x: 0.70, zt: 0.66, zb: 0.43, zc: 0.56, w: 0.16, nt: 2.4, nb: 2.6 },
      { x: 1.00, zt: 0.61, zb: 0.47, zc: 0.55, w: 0.02, nt: 2, nb: 2 },
    ]);
    const spm = m(loftDelikli(sp, { dx: 0.05, dt: TAU / 40, kapak: { bas: true, son: true } }), M.boya);
    spm.position.y = 0.62 * s;
    g.add(spm);
  }
  /* İstasyon ekleri (tam halka). */
  derz([[-1.52, -Math.PI + 0.001], [-1.52, Math.PI - 0.001]], false);
  /* Tel kesiciler (üst: ön cam üstünde; alt: burun altında). */
  {
    const p = Y.P(2.40, 0), k = bicak(M.metalKoyu, [[0, 0], [0.30, 0.02], [0.05, 0.24], [-0.02, 0.22]], 0.012);
    k.position.copy(p).add(V(0, 0, -0.01)); g.add(k);
    const q = Y.P(3.40, Math.PI), k2 = bicak(M.metalKoyu, [[0, 0], [0.32, -0.04], [0.04, -0.20], [-0.03, -0.18]], 0.012);
    k2.position.copy(q).add(V(0, 0, 0.01)); g.add(k2);
  }
  /* Antenler (bıçak): karın altında iki tane. */
  for (const x of [-0.65, 1.95]) {
    const p = Y.P(x, Math.PI), a = bicak(M.boyaAcik, [[0, 0], [0.22, 0], [0.13, -0.15], [0.06, -0.15]], 0.014);
    a.position.copy(p).add(V(-0.1, 0, 0.01)); g.add(a);
  }
  /* Karın çakar ışığı (kırmızı) + arama/iniş farı. */
  {
    const p = Y.P(0.25, Math.PI);
    const taban = cylZ(0.055, 0.06, 0.03, 24, M.metalKoyu); taban.position.copy(p).add(V(0, 0, -0.01)); g.add(taban);
    const kub = m(kureGeoZ(0.045, 20, 10, 0, TAU, Math.PI / 2, Math.PI / 2), M.kirmizi, { golgeAt: false });
    kub.position.copy(p).add(V(0, 0, -0.025)); g.add(kub);
    const f = Y.P(3.35, Math.PI);
    const govdeF = cylZ(0.10, 0.11, 0.07, 32, M.metalKoyu); govdeF.position.copy(f).add(V(0, 0, -0.03)); g.add(govdeF);
    const lens = cylZ(0.085, 0.085, 0.01, 32, M.lens); lens.position.copy(f).add(V(0, 0, -0.07)); g.add(lens);
    const ref = cylZ(0.07, 0.07, 0.006, 32, M.beyaz); ref.position.copy(f).add(V(0, 0, -0.064)); g.add(ref);
  }
  /* Yakıt dolum kapağı (sağ). */
  {
    const p = Y.P(-1.20, -1.95), n = Y.N(-1.20, -1.95);
    const c = cylY(0.045, 0.045, 0.01, 24, M.metalKoyu);
    c.quaternion.setFromUnitVectors(V(0, 1, 0), n); c.position.copy(p).addScaledVector(n, 0.004); g.add(c);
  }
  golgele(g);
  for (const c of g.children) if (c.material === M.cam || c.material === M.ic) { c.castShadow = false; c.receiveShadow = false; }
  g.userData.yuzey = Y;
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   2) KOKPİT İÇİ
   ══════════════════════════════════════════════════════════════════════ */
function koltuk(M, { yon = 1 } = {}) {
  const k = grup();
  const pan = kutu(M, M.koltuk, 0.46, 0.48, 0.09, 0.025); pan.position.set(0, 0, 0.42); k.add(pan);
  const sirt = kutu(M, M.koltuk, 0.09, 0.48, 0.62, 0.025);
  sirt.position.set(-0.24, 0, 0.74); sirt.rotation.y = -0.2; k.add(sirt);
  const bas = kutu(M, M.koltuk, 0.08, 0.30, 0.18, 0.02); bas.position.set(-0.30, 0, 1.12); bas.rotation.y = -0.2; k.add(bas);
  /* çarpma sönümlemeli çerçeve: iki yan kızak + ayaklar */
  for (const s of [1, -1]) {
    k.add(cubuk(M.metalKoyu, 0.014, V(-0.20, 0.22 * s, 0.02), V(0.20, 0.22 * s, 0.02)));
    k.add(cubuk(M.metalKoyu, 0.012, V(0.16, 0.22 * s, 0.02), V(0.16, 0.22 * s, 0.38)));
    k.add(cubuk(M.metalKoyu, 0.012, V(-0.18, 0.22 * s, 0.02), V(-0.22, 0.22 * s, 0.40)));
    /* omuz kemerleri */
    const kemer = kutu(M, M.kemer, 0.012, 0.05, 0.50, 0.002);
    kemer.position.set(-0.17, 0.10 * s, 0.76); kemer.rotation.y = -0.2; k.add(kemer);
  }
  k.rotation.z = yon > 0 ? 0 : Math.PI;
  return k;
}
function kokpitKur(M) {
  const g = grup('kokpit');
  /* Taban (kabin döşemesi). */
  const taban = kutu(M, M.doseme, 4.30, 1.30, 0.03, 0.01); taban.position.set(0.80, 0, 0.71); g.add(taban);
  const koltuklar = grup('koltuklar');
  for (const y of [0.38, -0.38]) koltuklar.add(yerlestir(koltuk(M), 1.72, y, 0.70));
  /* Kabin: karşılıklı (club) yerleşim, 2 × 3 koltuk. */
  for (const y of [0.45, 0, -0.45]) {
    koltuklar.add(yerlestir(koltuk(M, { yon: -1 }), 0.52, y, 0.70));
    koltuklar.add(yerlestir(koltuk(M), -0.78, y, 0.70));
  }
  g.add(koltuklar);
  /* Gösterge paneli + siperlik + dört ekran. */
  const panel = grup('gosterge-paneli');
  const govdeP = kutu(M, M.panel, 0.10, 1.22, 0.44, 0.012); govdeP.position.set(0, 0, 0); panel.add(govdeP);
  const siper = kutu(M, M.panel, 0.34, 1.26, 0.035, 0.012); siper.position.set(0.10, 0, 0.235); panel.add(siper);
  [[0.46, 'pfd'], [0.22, 'mfd'], [-0.22, 'mfd'], [-0.46, 'pfd']].forEach(([y, tur]) => {
    const cer = kutu(M, M.conta, 0.012, 0.215, 0.185, 0.004); cer.position.set(-0.052, y, 0.02); panel.add(cer);
    const ekran = m(new THREE.PlaneGeometry(0.19, 0.16), M[tur], { golgeAt: false, golgeAl: false });
    ekran.rotation.y = -Math.PI / 2;
    ekran.position.set(-0.059, y, 0.02); panel.add(ekran);
    /* çerçeve tuşları (yan sıralar) */
    for (let i = 0; i < 4; i++) for (const s of [1, -1]) {
      const tus = kutu(M, M.metalKoyu, 0.008, 0.012, 0.016, 0.002);
      tus.position.set(-0.06, y + s * 0.112, -0.045 + i * 0.03); panel.add(tus);
    }
  });
  panel.rotation.y = 0.26;                      // üstü öne yatık: yüz pilotun bakışına dik
  panel.position.set(2.72, 0, 1.15);
  g.add(panel);
  /* Orta konsol + tavan konsolu. */
  const konsol = kutu(M, M.panel, 0.70, 0.24, 0.30, 0.02); konsol.position.set(2.25, 0, 0.86); g.add(konsol);
  for (let i = 0; i < 6; i++) {
    const d = cylZ(0.012, 0.012, 0.02, 12, M.metal); d.position.set(2.0 + i * 0.09, (i % 2 ? 0.05 : -0.05), 1.02); g.add(d);
  }
  const tavan = kutu(M, M.panel, 0.70, 0.34, 0.07, 0.015); tavan.position.set(1.95, 0, 1.97); g.add(tavan);
  /* Kumandalar: çevrimsel (dizler arasında), kolektif (koltuğun solunda), pedallar. */
  const kum = grup('kumandalar');
  for (const y of [0.38, -0.38]) {
    kum.add(cubuk(M.metalKoyu, 0.016, V(2.12, y, 0.72), V(2.16, y, 1.24)));
    const tut = latheZ(v2([[0, 0], [0.024, 0.01], [0.03, 0.06], [0.026, 0.12], [0.012, 0.15], [0, 0.152]]), 16, M.kablo);
    tut.position.set(2.16, y, 1.22); tut.rotation.y = 0.12; kum.add(tut);
    const kol = cubuk(M.metalKoyu, 0.017, V(1.50, y + 0.28, 0.80), V(1.98, y + 0.28, 1.00)); kum.add(kol);
    const gaz = cylX(0.026, 0.026, 0.13, 16, M.kablo); gaz.position.set(1.98, y + 0.28, 1.00); gaz.rotation.y = -0.4; kum.add(gaz);
    for (const s of [1, -1]) {
      const pedal = kutu(M, M.metalKoyu, 0.04, 0.09, 0.20, 0.006);
      pedal.position.set(3.02, y + s * 0.12, 0.84); pedal.rotation.y = 0.5; kum.add(pedal);
      kum.add(cubuk(M.metalKoyu, 0.008, V(3.0, y + s * 0.12, 0.74), V(3.04, y + s * 0.12, 0.84)));
    }
  }
  g.add(kum);
  /* İç parçalar gölge ALMAZ: gövde kabuğu güneşi keser ve kabin zifiri kalırdı;
     gerçekte camlardan dolan ışık bu ölçekte yön gölgesinden baskındır. */
  golgele(g, false, false);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   3) İNİŞ TAKIMI
   ══════════════════════════════════════════════════════════════════════ */
function inisTakimiKur(M) {
  const g = grup('inis-takimi');
  const IZ = OLCU.kizakIz / 2;
  /* Bükülmüş çapraz borular: gövde altından dışa ve aşağı kıvrılır (iniş darbesinde esner). */
  for (const [x, r] of [[1.20, 0.042], [-1.05, 0.046]]) {
    const pts = [];
    for (const [y, z] of [[-IZ, 0.10], [-0.98, 0.22], [-0.72, 0.40], [-0.40, 0.555], [0, 0.60], [0.40, 0.555], [0.72, 0.40], [0.98, 0.22], [IZ, 0.10]]) pts.push(V(x, y, z));
    g.add(m(supur(new THREE.CatmullRomCurve3(pts, false, 'centripetal'), r, { seg: 80, radyal: 18 }), M.metal));
    /* gövde bağlantı yatakları */
    for (const s of [1, -1]) {
      const yat = kutu(M, M.metalKoyu, 0.14, 0.10, 0.08, 0.01); yat.position.set(x, 0.40 * s, 0.585); g.add(yat);
      const kel = halkaY(r + 0.008, 0.012, M.metalKoyu, 24); kel.position.set(x, 0.40 * s, 0.555);
      kel.quaternion.setFromUnitVectors(V(0, 1, 0), V(0, 0.75 * s, -0.45).normalize()); g.add(kel);
    }
  }
  /* Kızak boruları (öne kalkık uç), aşınma pabuçları, eyerler, basamak. */
  for (const s of [1, -1]) {
    const y = IZ * s;
    const yol = new THREE.CatmullRomCurve3([V(-2.15, y, 0.06), V(-1.0, y, 0.06), V(1.6, y, 0.06), V(2.15, y, 0.075), V(2.40, y, 0.15), V(2.52, y, 0.30)], false, 'centripetal');
    g.add(m(supur(yol, 0.046, { seg: 90, radyal: 18 }), M.metal));
    /* yuvarlak uç kapakları (düz yelpaze kapak parlak bir disk gibi okunuyordu) */
    for (const u of [0, 1]) { const k = m(new THREE.SphereGeometry(0.046, 18, 12), M.metal); k.position.copy(yol.getPointAt(u)); g.add(k); }
    for (const x of [-1.55, -0.35, 0.85]) {
      const p = kutu(M, M.metalKoyu, 0.36, 0.07, 0.012, 0.004); p.position.set(x, y, 0.009); g.add(p);
      for (const dx of [-0.13, 0.13]) { const v = cylZ(0.008, 0.008, 0.008, 6, M.celik); v.position.set(x + dx, y, 0.017); g.add(v); }
    }
    for (const x of [1.20, -1.05]) {
      const e = kutu(M, M.metalKoyu, 0.16, 0.12, 0.10, 0.012); e.position.set(x, y, 0.11); g.add(e);
      const c = cylY(0.012, 0.012, 0.14, 8, M.celik); c.position.set(x, y, 0.13); g.add(c);
    }
    /* Basamak: kızağa iki dikmeyle bağlı ızgaralı plaka (kabin kapısının altında). */
    const bas = kutu(M, M.metalKoyu, 0.34, 0.16, 0.016, 0.004); bas.position.set(0.30, y - 0.12 * s, 0.34); g.add(bas);
    for (let i = 0; i < 5; i++) { const c = kutu(M, M.celik, 0.006, 0.15, 0.006, 0.001); c.position.set(0.17 + i * 0.065, y - 0.12 * s, 0.351); g.add(c); }
    for (const dx of [-0.12, 0.12]) g.add(cubuk(M.metal, 0.014, V(0.30 + dx, y - 0.04 * s, 0.07), V(0.30 + dx, y - 0.12 * s, 0.335)));
    /* yer taşıma tekerleği bağlantı pabucu */
    const tb = kutu(M, M.metalKoyu, 0.10, 0.05, 0.07, 0.008); tb.position.set(-0.10, y + 0.06 * s, 0.07); g.add(tb);
  }
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   4) MOTOR KAPORTASI + İKİ TURBOŞAFT
   ══════════════════════════════════════════════════════════════════════ */
export const KAPORTA_ISTASYON = Object.freeze([
  { x: -2.82, zt: 2.13, zb: 1.80, zc: 1.98, w: 0.24, nt: 2.4, nb: 2.0 },
  { x: -2.20, zt: 2.56, zb: 1.80, zc: 1.92, w: 0.63, nt: 2.6, nb: 2.0 },
  { x: -1.00, zt: 2.69, zb: 1.78, zc: 1.85, w: 0.72, nt: 2.7, nb: 2.0 },
  { x: 0.10, zt: 2.70, zb: 1.80, zc: 1.86, w: 0.68, nt: 2.7, nb: 2.0 },
  { x: 0.62, zt: 2.52, zb: 1.84, zc: 1.90, w: 0.55, nt: 2.6, nb: 2.0 },
  { x: 0.98, zt: 2.10, zb: 1.96, zc: 2.00, w: 0.22, nt: 2.2, nb: 2.0 },
]);
const KAPORTA_T = 1.62;          // açık kabuğun alt kenarı (θ)
const MENTESE_T = 0.55;          // yan kapakların menteşe hattı (θ)
const KAPAK_ACI = 1.85;          // açık kapak açısı (rad)
const MOTOR_Y = 0.36, MOTOR_Z = 2.30;

function turbosaft(M, s, Yk) {
  const g = grup(s > 0 ? 'motor-sol' : 'motor-sag');
  g.userData.parca = true;
  const ic = grup();
  /* Kasa profili (r, x): öndeki redüksiyon dişli kutusu → elekli giriş → santrifüj
     kompresör → yanma odası → serbest türbin → egzoz toplayıcı. */
  const prof = [[0.0, -0.66], [0.07, -0.66], [0.11, -0.69], [0.145, -0.74], [0.15, -0.80], [0.13, -0.84],
    [0.11, -0.86], [0.11, -1.02], [0.19, -1.04], [0.23, -1.10], [0.245, -1.18], [0.24, -1.26], [0.215, -1.30],
    [0.22, -1.33], [0.226, -1.48], [0.222, -1.56], [0.205, -1.61], [0.19, -1.63], [0.184, -1.75], [0.20, -1.78],
    [0.184, -1.81], [0.175, -1.90], [0.19, -1.93], [0.20, -2.02], [0.0, -2.02]];
  ic.add(m(latheX(v2(prof), 48, M.metal).geometry, M.metal));
  /* Giriş eleği: kompresör gözünü saran tel kafes. */
  ic.add(m(latheX(v2([[0.205, -0.86], [0.205, -1.02]]), 48, M.elek).geometry, M.elek, { golgeAt: false }));
  for (const x of [-0.86, -1.02]) { const h = halkaX(0.205, 0.008, M.metalKoyu, 48); h.position.x = x; ic.add(h); }
  /* Flanşlar (kasa ekleri). */
  for (const [x, r] of [[-1.04, 0.19], [-1.30, 0.217], [-1.60, 0.208], [-1.78, 0.202], [-1.93, 0.19]]) {
    const h = halkaX(r + 0.006, 0.009, M.metalKoyu, 56); h.position.x = x; ic.add(h);
  }
  /* Yanma odası: 10 yakıt memesi + yakıt halkası (manifold). */
  const man = halkaX(0.255, 0.008, M.bronz, 64); man.position.x = -1.40; ic.add(man);
  for (let k = 0; k < 10; k++) {
    const a = k * TAU / 10, d = V(0, Math.cos(a), Math.sin(a));
    const meme = cylY(0.014, 0.018, 0.05, 10, M.bronz);
    meme.quaternion.setFromUnitVectors(V(0, 1, 0), d);
    meme.position.set(-1.40, d.y * 0.235, d.z * 0.235); ic.add(meme);
  }
  /* Türbin bölgesi ısı tonu: sıcak bant. */
  ic.add(m(latheX(v2([[0.187, -1.63], [0.187, -1.92]]), 48, M.sicak).geometry, M.sicak));
  /* Aksesuar dişli kutusu + marş jeneratörü + yakıt kontrol ünitesi (altta). */
  const akb = kutu(M, M.metalKoyu, 0.24, 0.26, 0.12, 0.012); akb.position.set(-0.82, 0, -0.19); ic.add(akb);
  const mj = cylX(0.07, 0.07, 0.22, 24, M.metalKoyu); mj.position.set(-0.80, 0.11 * s, -0.27); ic.add(mj);
  const fcu = kutu(M, M.bronz, 0.14, 0.10, 0.09, 0.01); fcu.position.set(-0.95, -0.10 * s, -0.27); ic.add(fcu);
  /* Ateşleme kabloları + yakıt hattı. */
  for (const a of [0.6, 2.5]) {
    const p0 = V(-1.48, Math.cos(a) * 0.23, Math.sin(a) * 0.23);
    ic.add(m(supur(new THREE.CatmullRomCurve3([p0, V(-1.25, Math.cos(a) * 0.28, Math.sin(a) * 0.26), V(-0.95, 0.05, -0.17)]), 0.007, { seg: 24, radyal: 6 }), M.kablo));
  }
  ic.add(m(supur(new THREE.CatmullRomCurve3([V(-0.95, -0.10 * s, -0.22), V(-1.15, -0.16 * s, -0.22), V(-1.38, -0.2 * s, -0.12), V(-1.40, -0.17 * s, -0.17)]), 0.008, { seg: 24, radyal: 6 }), M.yakit));
  /* Çıkış mili flanşı (öne, MGB'ye). */
  const cf = cylX(0.06, 0.06, 0.03, 24, M.celik); cf.position.x = -0.645; ic.add(cf);
  ic.position.set(0, MOTOR_Y * s, MOTOR_Z);
  g.add(ic);
  /* Egzoz kanalı: türbin arkasından dışa ve hafif yukarı kıvrılır, kaporta yan
     açıklığından çıkar; ağız genişler (difüzör). Çıkış noktası kaporta yüzeyinden ölçülür. */
  const cikis = Yk.P(-2.24, 1.08 * s).add(Yk.N(-2.24, 1.08 * s).multiplyScalar(0.07));
  const yol = new THREE.CatmullRomCurve3([V(-1.98, MOTOR_Y * s, MOTOR_Z), V(-2.13, (MOTOR_Y + 0.07) * s, MOTOR_Z + 0.03),
    V(-2.22, (MOTOR_Y + 0.22) * s, MOTOR_Z + 0.07), cikis], false, 'centripetal');
  g.add(m(supur(yol, (u) => 0.15 + 0.035 * u * u, { seg: 40, radyal: 28 }), M.sicak));
  const dudak = halkaX(0.185, 0.012, M.sicak, 40);
  dudak.quaternion.setFromUnitVectors(V(1, 0, 0), yol.getTangentAt(1)); dudak.position.copy(cikis); g.add(dudak);
  /* Motor bağlantıları: ön ve arka ayaklar güverteye. */
  for (const [x, dy] of [[-0.86, 0.14], [-0.86, -0.14], [-1.85, 0]]) {
    g.add(cubuk(M.metalKoyu, 0.016, V(x, MOTOR_Y * s + dy * 0.6, MOTOR_Z - 0.16), V(x, MOTOR_Y * s + dy, 2.04)));
  }
  golgele(g);
  for (const c of g.children[0].children) if (c.material === M.elek) c.castShadow = false;
  return g;
}

function motorKaportaKur(M, { kaportaAcik = false } = {}) {
  const g = grup('kaporta-motor');
  const Yk = superElipsGovde(KAPORTA_ISTASYON);
  const boya2 = M.boyaCift || (M.boyaCift = Object.assign(M.boya.clone(), { side: THREE.DoubleSide, name: 'boya-cift' }));
  const mastDelik = { x0: -0.32, x1: 0.32, t0: -0.48, t1: 0.48 };
  /* Ön sabit kesit (mil çevresi), arka sabit kesit, sırt, iki yan kapak. */
  g.add(m(loftDelikli(Yk, { x0: -0.32, x1: 0.98, tAralik: [-KAPORTA_T, KAPORTA_T], delikler: [mastDelik], dx: 0.05, dt: TAU / 120 }), boya2));
  g.add(m(loftDelikli(Yk, { x0: -2.82, x1: -2.45, tAralik: [-KAPORTA_T, KAPORTA_T], dx: 0.05, dt: TAU / 120 }), boya2));
  g.add(m(loftDelikli(Yk, { x0: -2.45, x1: -0.32, tAralik: [-MENTESE_T, MENTESE_T], dx: 0.05, dt: TAU / 120 }), boya2));
  /* Mil körüğü: kaporta deliğini kapatan lastik yaka. */
  g.add(m(latheZ(v2([[0.30, 2.62], [0.31, 2.66], [0.29, 2.70], [0.23, 2.72], [0.12, 2.73]]), 40, M.conta).geometry, M.conta));
  /* Şerit (sırt boyunca ince). */
  const giris = { x0: -0.82, x1: -0.44, t0: 0.95, t1: 1.40 };
  const egzoz = { x0: -2.40, x1: -2.08, t0: 0.84, t1: 1.34 };
  for (const s of [1, -1]) {
    const pivot = grup();
    const hT = MENTESE_T * s;
    const H = Yk.P(-1.2, hT);
    pivot.position.copy(H);
    const dlk = [giris, egzoz].map(h => (s > 0 ? h : ayna(h)));
    const kapak = m(loftDelikli(Yk, { x0: -2.45, x1: -0.32, tAralik: s > 0 ? [MENTESE_T, KAPORTA_T] : [-KAPORTA_T, -MENTESE_T], delikler: dlk, dx: 0.05, dt: TAU / 120 }), boya2);
    kapak.position.copy(H).negate();
    pivot.add(kapak);
    /* kapak çerçevesi derzleri ve giriş eleği */
    const kenar = m(yuzeyCizgisi(Yk, dikdortgenYol(-2.45, -0.32, hT, KAPORTA_T * s), { r: 0.0045, kaydir: 0.0012, kapali: true, adim: 0.03, radyal: 5 }), M.oluk, { golgeAt: false });
    kenar.position.copy(H).negate(); pivot.add(kenar);
    const gh = dlk[0];
    const elek = m(yama(Yk, { ...gh, kaydir: -0.006, nx: 10, nt: 10, uvMetre: true }), M.elek, { golgeAt: false });
    elek.position.copy(H).negate(); pivot.add(elek);
    for (const h of dlk) {
      const c = m(yuzeyCizgisi(Yk, dikdortgenYol(h.x0, h.x1, h.t0, h.t1), { r: 0.011, kaydir: 0.002, kapali: true, adim: 0.025 }), M.metalKoyu);
      c.position.copy(H).negate(); pivot.add(c);
    }
    /* menteşeler + kilit mandalları */
    for (const x of [-2.2, -1.4, -0.6]) {
      const mt = cylX(0.012, 0.012, 0.09, 10, M.metal); mt.position.copy(Yk.P(x, hT)).sub(H).add(V(0, 0, 0.006)); pivot.add(mt);
    }
    for (const x of [-2.0, -0.9]) {
      const p = Yk.P(x, 1.52 * s), n = Yk.N(x, 1.52 * s);
      const mn = kutu(M, M.metal, 0.10, 0.02, 0.03, 0.004); mn.position.copy(p).addScaledVector(n, 0.008).sub(H);
      mn.quaternion.setFromUnitVectors(V(0, 1, 0), n); pivot.add(mn);
    }
    pivot.rotation.x = kaportaAcik ? s * KAPAK_ACI : 0;  // menteşe ekseni X: kapak yukarı ve dışa açılır
    pivot.name = '';
    pivot.userData.kaportaKapak = s;
    g.add(pivot);
    /* motor */
    g.add(turbosaft(M, s, Yk));
  }
  /* Panjur oluğu (sırtın arkasında) + GPS anteni + kırmızı çarpışma önleme ışığı. */
  for (let i = 0; i < 6; i++) {
    const x = -2.30 + i * 0.07;
    g.add(m(yuzeyCizgisi(Yk, [[x, -0.30], [x, 0.30]], { r: 0.006, kaydir: 0.001, adim: 0.02, radyal: 5 }), M.oluk, { golgeAt: false }));
  }
  {
    const p = Yk.P(-1.55, 0);
    const gps = latheZ(v2([[0.06, 0], [0.06, 0.012], [0.045, 0.024], [0, 0.028]]), 24, M.boyaAcik); gps.position.copy(p).add(V(0, 0, -0.004)); g.add(gps);
    const q = Yk.P(-2.62, 0);
    const taban = cylZ(0.04, 0.045, 0.03, 20, M.metalKoyu); taban.position.copy(q).add(V(0, 0, 0.005)); g.add(taban);
    const lamba = m(kureGeoZ(0.035, 18, 8, 0, TAU, 0, Math.PI / 2), M.kirmizi, { golgeAt: false }); lamba.position.copy(q).add(V(0, 0, 0.02)); g.add(lamba);
  }
  golgele(g);
  g.userData.yuzey = Yk;
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   5) ANA DİŞLİ KUTUSU (MGB) + BAĞLANTI ÇUBUKLARI
   ══════════════════════════════════════════════════════════════════════ */
function mgbKur(M) {
  const g = grup('mgb');
  /* Gövde: alt kasa (konik dişli kademesi), şişkin orta (planet), daralan üst kapak. */
  const prof = [[0.0, 2.04], [0.29, 2.04], [0.31, 2.07], [0.31, 2.20], [0.335, 2.26], [0.33, 2.31],
    [0.29, 2.40], [0.25, 2.47], [0.215, 2.50], [0.20, 2.53], [0.15, 2.545], [0.145, 2.57], [0.10, 2.58], [0.095, 2.62], [0.0, 2.62]];
  g.add(m(latheZ(v2(prof), 64, M.dokum).geometry, M.dokum));
  /* Dış takviye kaburgaları (12) */
  for (let i = 0; i < 12; i++) {
    const a = i * TAU / 12 + 0.13;
    const k = kutu(M, M.dokum, 0.05, 0.016, 0.20, 0.004);
    k.position.set(Math.cos(a) * 0.325, Math.sin(a) * 0.325, 2.16); k.rotation.z = a; g.add(k);
  }
  g.add(civataHalkasi(M.celik, 0.255, 18, 2.475, 0.011));
  g.add(civataHalkasi(M.celik, 0.12, 10, 2.585, 0.009));
  const taban = halkaZ(0.305, 0.014, M.metalKoyu, 64); taban.position.z = 2.06; g.add(taban);
  /* Giriş gövdeleri: iki motordan gelen miller (serbest tekerlek birimi şişkinliği). */
  for (const s of [1, -1]) {
    const gir = cylX(0.075, 0.09, 0.42, 32, M.dokum); gir.position.set(-0.41, 0.30 * s, MOTOR_Z); g.add(gir);
    const ftb = cylX(0.10, 0.10, 0.09, 32, M.metalKoyu); ftb.position.set(-0.52, 0.30 * s, MOTOR_Z); g.add(ftb);
    const fl = halkaX(0.085, 0.01, M.metalKoyu, 32); fl.position.set(-0.62, 0.30 * s, MOTOR_Z); g.add(fl);
    /* motor çıkış miline geçiş kaplini */
    const kap = cylX(0.04, 0.04, 0.05, 16, M.celik); kap.position.set(-0.645, MOTOR_Y * s, MOTOR_Z); g.add(kap);
    g.add(cubuk(M.celik, 0.03, V(-0.62, 0.30 * s, MOTOR_Z), V(-0.645, MOTOR_Y * s, MOTOR_Z)));
  }
  /* Kuyruk rotoru tahrik çıkışı (arkada, alçakta). */
  const kc = cylX(0.06, 0.07, 0.14, 24, M.dokum); kc.position.set(-0.37, 0, 2.12); g.add(kc);
  const kcf = halkaX(0.065, 0.009, M.metalKoyu, 24); kcf.position.set(-0.44, 0, 2.12); g.add(kcf);
  /* Hidrolik pompalar + yağ gözetleme camı + yağ soğutucu borusu. */
  for (const s of [1, -1]) {
    const p = cylX(0.05, 0.05, 0.16, 20, M.metalKoyu); p.position.set(0.36, 0.14 * s, 2.24); g.add(p);
    const pk = kutu(M, M.metalKoyu, 0.06, 0.07, 0.07, 0.008); pk.position.set(0.28, 0.14 * s, 2.24); g.add(pk);
  }
  const gc = cylY(0.022, 0.022, 0.01, 20, M.lens); gc.position.set(0.12, 0.335, 2.14); g.add(gc);
  g.add(m(supur(new THREE.CatmullRomCurve3([V(0.25, -0.22, 2.12), V(0.45, -0.38, 2.10), V(0.62, -0.42, 2.07)]), 0.012, { seg: 20, radyal: 8 }), M.yakit));
  /* Dört bağlantı çubuğu (MGB üst flanşından tavan güvertesine, rotor itkisini taşır). */
  for (const [sx, sy] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
    const ust = V(0.19 * sx, 0.19 * sy, 2.44), alt = V(0.62 * sx, 0.50 * sy, 2.07);
    g.add(cubuk(M.celik, 0.024, ust, alt, 16));
    for (const [p, r] of [[ust, 0.03], [alt, 0.032]]) {
      const goz = m(new THREE.SphereGeometry(r, 16, 12), M.metalKoyu); goz.position.copy(p); g.add(goz);
    }
    const ayak = kutu(M, M.metalKoyu, 0.12, 0.10, 0.05, 0.01); ayak.position.set(alt.x, alt.y, 2.045); g.add(ayak);
    const kulak = kutu(M, M.metalKoyu, 0.08, 0.08, 0.06, 0.01); kulak.position.copy(ust).multiplyScalar(1).setZ(2.43); kulak.position.x *= 1.25; kulak.position.y *= 1.25; g.add(kulak);
  }
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   6) ANA ROTOR BAŞLIĞI: mil, sabit + dönen eğik tabla, makaslar,
      hatve çubukları, pala kavramaları, sönümleyiciler, servolar
   ══════════════════════════════════════════════════════════════════════ */
/** Eğik tabla pozu: rotorcraft-model.swashplateState'in halka eğimleri, hatve
    kolu oranıyla (HORN_KOL / LUG_R) tablaya taşınır; böylece hatve çubuğu
    ucundaki yükseklik farkı = kol × çevrimsel açı ve çubuk boyu sabit kalır. */
export function egikTablaPozu(kolektif = 0, boyuna = 0, yanal = 0) {
  const s = swashplateState(kolektif, boyuna, yanal, 0);
  const K = HORN_KOL / LUG_R;
  return {
    rotX: Math.atan(K * Math.tan(rad(s.ringTiltXDeg))),
    rotY: Math.atan(K * Math.tan(rad(s.ringTiltYDeg))),
    yukselme: HORN_KOL * Math.sin(rad(18)) * s.ringLift,
  };
}

/* Yakın plan malzemeleri: dövme titanyum göbek, eloksallı alüminyum tabla, siyah
   elastomer, kadmiyum kaplı cıvata. M'ye bir kez eklenir; M.dispose() hepsini bırakır. */
function basMalzemeleri(M) {
  if (M.titanyum) return M;
  const firca = M.metal.roughnessMap;
  M.titanyum = new THREE.MeshPhysicalMaterial({ color: 0x7a7670, metalness: 1, roughness: 0.5, roughnessMap: firca, name: 'titanyum' });
  M.eloksal = new THREE.MeshPhysicalMaterial({ color: 0x343a42, metalness: 0.75, roughness: 0.42, roughnessMap: firca, clearcoat: 0.35, clearcoatRoughness: 0.35, name: 'eloksal' });
  M.aluminyum = new THREE.MeshPhysicalMaterial({ color: 0x8f949b, metalness: 1, roughness: 0.52, roughnessMap: firca, name: 'aluminyum' });
  M.elastomer = new THREE.MeshStandardMaterial({ color: 0x17181b, metalness: 0, roughness: 0.6, name: 'elastomer' });
  M.kadmiyum = new THREE.MeshPhysicalMaterial({ color: 0xb4a684, metalness: 1, roughness: 0.3, name: 'kadmiyum' });
  return M;
}
/** Düzlemsel profil (XY) → Z boyunca kalınlık; kenarlar pahlı (işlenmiş kenar parlak çizgi verir). */
function levha(shape, kal, pah = 0.003, seg = 14) {
  const g = new THREE.ExtrudeGeometry(shape, { depth: kal - 2 * pah, bevelEnabled: true, bevelThickness: pah, bevelSize: pah, bevelSegments: 1, curveSegments: seg });
  g.translate(0, 0, -(kal - 2 * pah) / 2);
  return g;
}
/** p0 → p1 arası incelen kol; uçta yuvarlak göz (delik isteğe bağlı). */
function kol2D(p0, p1, w0, w1, { delik = 0, kok = true } = {}) {
  const dx = p1[0] - p0[0], dy = p1[1] - p0[1], L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L, nx = -uy, ny = ux;
  const s = new THREE.Shape();
  const a = Math.atan2(uy, ux);
  s.moveTo(p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2);
  s.lineTo(p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2);
  s.absarc(p1[0], p1[1], w1 / 2, a - Math.PI / 2, a + Math.PI / 2, false);
  s.lineTo(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2);
  if (kok) s.absarc(p0[0], p0[1], w0 / 2, a + Math.PI / 2, a + Math.PI * 1.5, false);
  else s.lineTo(p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2);
  if (delik > 0) { const h = new THREE.Path(); h.absarc(p1[0], p1[1], delik, 0, TAU, true); s.holes.push(h); }
  return s;
}
/** Dört kollu dövme göbek plakası: r(θ) kollarda R1'e çıkan yumuşak yıldız, kollarda hafifletme deliği. */
function gobekSekli(R0, R1, n, w0, w1, rMil, delikR, delikr) {
  const s = new THREE.Shape(), N = 160;
  for (let k = 0; k < N; k++) {
    const t = k / N * TAU;
    let d = Infinity;
    for (let i = 0; i < n; i++) d = Math.min(d, Math.abs((((t - i * TAU / n + Math.PI) % TAU) + TAU) % TAU - Math.PI));
    const f = d <= w0 ? 1 : d >= w1 ? 0 : 0.5 + 0.5 * Math.cos(Math.PI * (d - w0) / (w1 - w0));
    const r = R0 + (R1 - R0) * f;
    if (k === 0) s.moveTo(r * Math.cos(t), r * Math.sin(t)); else s.lineTo(r * Math.cos(t), r * Math.sin(t));
  }
  s.closePath();
  const mh = new THREE.Path(); mh.absarc(0, 0, rMil, 0, TAU, true); s.holes.push(mh);
  for (let i = 0; i < n; i++) {
    const a = i * TAU / n, h = new THREE.Path();
    h.absarc(Math.cos(a) * delikR, Math.sin(a) * delikR, delikr, 0, TAU, true); s.holes.push(h);
  }
  return s;
}
/** Yerel eksen tabanı: Y = yon, X = tercih edilen yan yöne dik bileşen. */
const _bx = new THREE.Vector3(), _by = new THREE.Vector3(), _bz = new THREE.Vector3(), _bm = new THREE.Matrix4();
function tabanaYonelt(o, yon, yan) {
  _by.copy(yon).normalize();
  _bx.copy(yan).addScaledVector(_by, -yan.dot(_by));
  if (_bx.lengthSq() < 1e-10) _bx.set(1, 0, 0).addScaledVector(_by, -_by.x);
  _bx.normalize();
  _bz.crossVectors(_bx, _by);
  _bm.makeBasis(_bx, _by, _bz);
  o.quaternion.setFromRotationMatrix(_bm);
  return o;
}
/* (x, y, z) → (z, x, y): XY'de çizilen profil yerel YZ düzlemine, kalınlık yerel X'e (hatve kolu). */
const YZ_DUZLEM = new THREE.Matrix4().set(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1);

function rotorBasligiKur(M) {
  basMalzemeleri(M);
  const g = grup('rotor-basligi');
  const sabit = grup();          // dönmeyen parçalar (servo ayakları, sabit makas tabanı, kılavuz, körük)
  g.add(sabit);
  /* ── dönen grup: mil, göbek, elastomerik yataklar, kavramalar, sönümleyiciler ── */
  const don = grup(); don.name = '';
  g.add(don);
  /* Mil: kademeli çaplar (kanallı alt uç, yatak yuvası, göbek oturağı, dişli tepe). */
  don.add(latheZ(v2([[0, 2.56], [0.066, 2.56], [0.071, 2.565], [0.071, 2.655], [0.078, 2.662], [0.078, 2.722],
    [0.075, 2.728], [0.075, 3.072], [0.071, 3.078], [0.071, 3.198], [0.058, 3.204], [0.058, 3.25], [0, 3.25]]), 48, M.metal));
  for (let i = 0; i < 20; i++) {               // mil kanalları (MGB çıkışına geçme)
    const a = i * TAU / 20, k = kutu(M, M.celik, 0.006, 0.008, 0.058, 0.0015);
    k.position.set(Math.cos(a) * 0.071, Math.sin(a) * 0.071, 2.596); k.rotation.z = a; don.add(k);
  }
  /* Döner makas yakası: mil üstünde sıkma bileziği + çift kulak (π/4 yönünde). */
  don.add(latheZ(v2([[0.075, 2.995], [0.102, 2.995], [0.108, 3.001], [0.108, 3.039], [0.102, 3.045], [0.075, 3.045]]), 48, M.titanyum));
  for (const s of [1, -1]) {
    const kulak = m(levha(kol2D([0.09, 0], [0.15, 0], 0.05, 0.034, { delik: 0.007 }), 0.011, 0.002), M.titanyum);
    kulak.geometry.rotateX(Math.PI / 2);
    kulak.position.set(0, 0, 3.02); kulak.rotation.z = Math.PI / 4;
    kulak.position.x += Math.cos(Math.PI / 4 + Math.PI / 2) * 0.016 * s; kulak.position.y += Math.sin(Math.PI / 4 + Math.PI / 2) * 0.016 * s;
    don.add(kulak);
  }
  /* Göbek: dövme titanyum gövde + alt/üst yıldız plaka (iki plakalı elastomerik başlık). */
  don.add(latheZ(v2([[0.078, 3.084], [0.118, 3.084], [0.128, 3.094], [0.128, 3.186], [0.118, 3.196], [0.078, 3.196]]), 64, M.titanyum));
  const plakaGeo = levha(gobekSekli(0.148, 0.272, OLCU.palaSayisi, 0.13, 0.56, 0.072, 0.168, 0.026), 0.020, 0.0035, 16);
  for (const z of [GOBEK_Z + 0.052, GOBEK_Z - 0.052]) { const p = m(plakaGeo, M.titanyum); p.position.z = z; don.add(p); }
  don.add(civataHalkasi(M.kadmiyum, 0.105, 10, GOBEK_Z + 0.065, 0.010));
  /* Mil somunu: kilit pulu + altıgen somun + emniyet kapağı (düz kubbe yerine). */
  { const p = cylZ(0.094, 0.094, 0.006, 48, M.celik); p.position.z = 3.205; don.add(p); }
  { const s6 = cylZ(0.086, 0.086, 0.034, 6, M.titanyum); s6.position.z = 3.225; s6.rotation.z = Math.PI / 6; don.add(s6); }
  don.add(latheZ(v2([[0, 3.242], [0.052, 3.242], [0.056, 3.246], [0.056, 3.262], [0.047, 3.276], [0.026, 3.284], [0, 3.286]]), 40, M.metal));
  for (let i = 0; i < 6; i++) {               // somun emniyet cıvataları
    const a = i * TAU / 6 + Math.PI / 6, b = cylZ(0.008, 0.008, 0.008, 6, M.kadmiyum);
    b.position.set(Math.cos(a) * 0.07, Math.sin(a) * 0.07, 3.246); don.add(b);
  }

  const kavrama = [], hornUc = [];
  /* Paylaşılan geometriler (dört kol için bir kez). */
  const kenetGeo = levha(kol2D([0.20, 0], [0.47, 0], 0.13, 0.104), 0.016, 0.003);   // pala kenet plakası (kv yerel x)
  const hornGeo = levha(kol2D([0.022, 0.012], [HORN_KOL, -0.06], 0.05, 0.034, { delik: 0.0085 }), 0.024, 0.003);
  hornGeo.applyMatrix4(YZ_DUZLEM);
  const kavramaGeo = latheX(v2([[0, 0.085], [0.044, 0.085], [0.052, 0.09], [0.058, 0.098], [0.058, 0.118], [0.052, 0.126],
    [0.047, 0.15], [0.045, 0.19], [0.05, 0.215], [0.06, 0.232], [0.06, 0.25], [0, 0.25]]), 40, M.metal).geometry;
  kavramaGeo.scale(1, 1, 0.82);               // yassı kesit: kenet plakalarına geçer
  for (let i = 0; i < OLCU.palaSayisi; i++) {
    const a = i * TAU / OLCU.palaSayisi;
    const az = grup(); az.rotation.z = a; az.position.z = GOBEK_Z; don.add(az);
    /* Küresel elastomerik yatak: hatve ekseninde, çelik ara saclar + kauçuk katmanlar (lamine). */
    for (let k = 0; k < 9; k++) {
      const x = 0.212 + k * 0.0105;
      const sac = cylX(0.041, 0.041, 0.0028, 28, M.celik); sac.position.x = x; az.add(sac);
      if (k < 8) { const el = cylX(0.0385, 0.0385, 0.0077, 28, M.elastomer); el.position.x = x + 0.00525; az.add(el); }
    }
    /* Yatak yuvası: plakalar arası iki gövde cıvatası + dış flanş. */
    for (const s of [1, -1]) {
      const c = cylZ(0.0095, 0.0095, 0.13, 12, M.celik); c.position.set(0.245, 0.058 * s, 0); az.add(c);
      for (const z of [0.0675, -0.0675]) { const h = cylZ(0.016, 0.016, 0.009, 6, M.kadmiyum); h.position.set(0.245, 0.058 * s, z); az.add(h); }
    }
    { const f = latheX(v2([[0.03, 0.296], [0.05, 0.296], [0.054, 0.30], [0.054, 0.31], [0.03, 0.31]]), 40, M.titanyum); az.add(f); }
    /* Kavrama: hatve pivotu (yerel X = açıklık; orijin r = 0,20). */
    const kv = grup(); kv.position.x = 0.20; az.add(kv);
    kv.add(m(kavramaGeo, M.aluminyum));
    for (const z of [0.045, -0.045]) { const p = m(kenetGeo, M.aluminyum); p.position.z = z; kv.add(p); }
    const ag = kutu(M, M.aluminyum, 0.05, 0.11, 0.075, 0.006); ag.position.set(0.245, 0, 0); kv.add(ag);    // kenet gövdesi (ağ)
    /* Pala cıvataları: kadmiyum baş + pul üstte, emniyetli somun altta. */
    for (const x of [0.335, 0.425]) {
      const c = cylZ(0.011, 0.011, 0.13, 16, M.celik); c.position.set(x, 0, 0); kv.add(c);
      const bas = cylZ(0.021, 0.021, 0.012, 6, M.kadmiyum); bas.position.set(x, 0, 0.06); kv.add(bas);
      const pul = cylZ(0.025, 0.025, 0.003, 24, M.celik); pul.position.set(x, 0, 0.0535); kv.add(pul);
      const somun = cylZ(0.019, 0.019, 0.016, 6, M.kadmiyum); somun.position.set(x, 0, -0.062); kv.add(somun);
      const ucc = latheZ(v2([[0, -0.07], [0.01, -0.07], [0.008, -0.076], [0, -0.077]]), 12, M.celik); ucc.position.set(x, 0, 0); kv.add(ucc);
    }
    /* Hatve boynuzu: kavrama kökünden hücum kenarına (+Y) ve aşağı; uçta rotil gözü. */
    const horn = m(hornGeo, M.titanyum); horn.position.x = HORN_R - 0.20; kv.add(horn);
    const uc = new THREE.Object3D(); uc.position.set(HORN_R - 0.20, HORN_KOL, -0.06); kv.add(uc);
    const top = m(new THREE.SphereGeometry(0.012, 16, 12), M.celik); top.position.copy(uc.position); kv.add(top);
    const pim = cylX(0.0055, 0.0055, 0.05, 10, M.celik); pim.position.copy(uc.position); kv.add(pim);
    for (const dx of [0.024, -0.024]) { const s6 = cylX(0.0105, 0.0105, 0.008, 6, M.kadmiyum); s6.position.copy(uc.position); s6.position.x += dx; kv.add(s6); }
    /* Sarkma durdurucu: alt plakada kavramanın altına uzanan takoz. */
    const dur = kutu(M, M.elastomer, 0.04, 0.05, 0.016, 0.004); dur.position.set(0.255, 0, -0.072); az.add(dur);
    kavrama.push(kv); hornUc.push(uc);
    /* Sürükleme sönümleyicisi (elastomerik): göbek kulağından kavramanın firar yanına. */
    const ta = V(0.128, -0.088, 0).applyAxisAngle(V(0, 0, 1), a).setZ(GOBEK_Z);
    const tb = V(0.46, -0.083, 0).applyAxisAngle(V(0, 0, 1), a).setZ(GOBEK_Z);
    const kulak = kutu(M, M.titanyum, 0.05, 0.035, 0.11, 0.006); kulak.position.copy(ta); kulak.rotation.z = a - 0.6; don.add(kulak);
    const sd = grup(); sd.position.copy(ta); tabanaYonelt(sd, tb.clone().sub(ta), V(0, 0, 1)); don.add(sd);
    const Ls = ta.distanceTo(tb);
    sd.add(m(latheY(v2([[0, 0.03], [0.026, 0.03], [0.031, 0.04], [0.031, 0.17], [0.026, 0.18], [0.02, 0.19], [0, 0.19]]), 32, M.eloksal).geometry, M.eloksal));
    for (let k = 0; k < 5; k++) { const h = halkaY(0.0315, 0.0035, M.elastomer, 20); h.position.y = 0.075 + k * 0.016; sd.add(h); }
    const sCub = cylY(0.011, 0.011, Ls - 0.21, 16, M.hidrolik); sCub.position.y = 0.19 + (Ls - 0.21) / 2; sd.add(sCub);
    for (const y of [0, Ls]) {
      const goz = halkaX(0.017, 0.006, M.titanyum, 18); goz.position.y = y; sd.add(goz);
      const kTop = m(new THREE.SphereGeometry(0.011, 12, 10), M.celik); kTop.position.y = y; sd.add(kTop);
    }
    const kopru = cylY(0.014, 0.017, 0.03, 16, M.titanyum); kopru.position.y = 0.017; sd.add(kopru);
  }

  /* ── eğik tabla: pivot (yükselir + eğilir) → sabit halka; dönen halka (ψ ile döner) ── */
  const pivot = grup(); pivot.position.z = EGIK_Z0; g.add(pivot);
  const kure = m(new THREE.SphereGeometry(0.088, 32, 20), M.titanyum); kure.scale.z = 0.62; pivot.add(kure);
  /* Kılavuz boru (sabit) + kauçuk körük: körük tablanın altını MGB'ye bağlar, kolektifle boy değiştirir. */
  sabit.add(latheZ(v2([[0.077, 2.74], [0.087, 2.74], [0.091, 2.746], [0.091, 2.892], [0.087, 2.898], [0.077, 2.898]]), 48, M.hidrolik));
  const KORUK_Z0 = 2.635, KORUK_H0 = EGIK_Z0 - 0.045 - KORUK_Z0;
  const korukProf = [];
  for (let k = 0; k <= 12; k++) korukProf.push([k % 2 ? 0.112 : 0.096, k / 12]);
  const koruk = latheZ(v2([[0.082, 0], ...korukProf, [0.082, 1]]), 48, M.elastomer);
  koruk.position.z = KORUK_Z0; koruk.scale.z = KORUK_H0; sabit.add(koruk);
  const halka = (ri, ro, z0, z1, pah) => latheZ(v2([[ri, z0], [ro - pah, z0], [ro, z0 + pah], [ro, z1 - pah], [ro - pah, z1], [ri, z1]]), 72, null).geometry;
  /* Sabit halka: eloksallı alüminyum, alt yüzde kaburga. */
  pivot.add(m(halka(0.108, 0.236, -0.041, -0.004, 0.006), M.eloksal));
  pivot.add(m(halka(0.20, 0.226, -0.052, -0.04, 0.004), M.eloksal));
  /* Yatak ek yeri: iki halka arasında parlak ince bilezik. */
  pivot.add(m(halka(0.115, 0.206, -0.004, 0.007, 0.0015), M.hidrolik));
  const servoUc = [], servoAci = [0, Math.PI / 2, Math.PI];
  const kulakGeo = levha(kol2D([0.21, 0], [0.268, 0], 0.05, 0.034, { delik: 0.006 }), 0.010, 0.0018);
  kulakGeo.rotateX(Math.PI / 2);              // düzlem XZ: kulak dikey, kalınlık Y (teğet)
  const kulakCifti = (ebeveyn, a, z, ayrik, mat) => {
    for (const s of [1, -1]) {
      const k = m(kulakGeo, mat); k.rotation.z = a; k.position.set(-Math.sin(a) * ayrik * s, Math.cos(a) * ayrik * s, z); ebeveyn.add(k);
    }
    const pim = cylY(0.0055, 0.0055, ayrik * 2 + 0.03, 10, M.celik); pim.rotation.z = a; pim.position.set(Math.cos(a) * 0.268, Math.sin(a) * 0.268, z); ebeveyn.add(pim);
    for (const s of [1, -1]) {
      const h = cylY(0.0095, 0.0095, 0.007, 6, M.kadmiyum); h.rotation.z = a;
      h.position.set(Math.cos(a) * 0.268 - Math.sin(a) * (ayrik + 0.012) * s, Math.sin(a) * 0.268 + Math.cos(a) * (ayrik + 0.012) * s, z); ebeveyn.add(h);
    }
  };
  for (const a of servoAci) {
    kulakCifti(pivot, a, -0.04, 0.017, M.eloksal);
    const u = new THREE.Object3D(); u.position.set(Math.cos(a) * 0.265, Math.sin(a) * 0.265, -0.04); pivot.add(u); servoUc.push(u);
    const t = m(new THREE.SphereGeometry(0.0115, 14, 10), M.celik); t.position.copy(u.position); pivot.add(t);
  }
  const sabitMakasUc = new THREE.Object3D(); sabitMakasUc.position.set(0, -0.24, -0.03); pivot.add(sabitMakasUc);
  { const a = -Math.PI / 2; const k = m(levha(kol2D([0.2, 0], [0.245, 0], 0.05, 0.036, { delik: 0.006 }), 0.026, 0.003), M.eloksal); k.rotation.z = a; k.position.z = -0.03; pivot.add(k); }
  /* Dönen halka: işlenmiş alüminyum + dört kol (uçta hatve çubuğu rotili). */
  const donenHalka = grup(); donenHalka.position.z = 0.025; pivot.add(donenHalka);
  donenHalka.add(m(halka(0.10, 0.205, -0.018, 0.018, 0.005), M.aluminyum));
  donenHalka.add(civataHalkasi(M.kadmiyum, 0.15, 12, 0.019, 0.0075));
  const lugUc = [];
  const donKolGeo = levha(kol2D([0.17, 0], [LUG_R, 0], 0.07, 0.04, { delik: 0.009 }), 0.022, 0.003);
  for (let i = 0; i < OLCU.palaSayisi; i++) {
    const a = i * TAU / OLCU.palaSayisi + LUG_FAZ;
    const k = m(donKolGeo, M.aluminyum); k.rotation.z = a; k.position.z = 0.018; donenHalka.add(k);
    const u = new THREE.Object3D(); u.position.set(Math.cos(a) * LUG_R, Math.sin(a) * LUG_R, 0.018); donenHalka.add(u); lugUc.push(u);
    const top = m(new THREE.SphereGeometry(0.012, 14, 10), M.celik); top.position.copy(u.position); donenHalka.add(top);
  }
  { const a = Math.PI / 4; const k = m(levha(kol2D([0.17, 0], [0.205, 0], 0.045, 0.032, { delik: 0.006 }), 0.03, 0.003), M.aluminyum); k.rotation.z = a; k.position.z = 0.02; donenHalka.add(k); }
  const donMakasUc = new THREE.Object3D(); donMakasUc.position.set(0.20 * Math.cos(Math.PI / 4), 0.20 * Math.sin(Math.PI / 4), 0.02); donenHalka.add(donMakasUc);
  const yakaUc = new THREE.Object3D(); yakaUc.position.set(0.15 * Math.cos(Math.PI / 4), 0.15 * Math.sin(Math.PI / 4), 3.02); don.add(yakaUc);

  /* ── dinamik bağlantılar: her güncellemede iki uç arasına yeniden kurulur ── */
  /* Hatve çubuğu: ölçülen gövde (birim silindir, boy = scale.y) + gerdirme somunu grubu (boyu sabit, ölçeksiz). */
  const hatveCubuk = [];
  for (let i = 0; i < OLCU.palaSayisi; i++) {
    const c = m(cylY(0.0085, 0.0085, 1, 16, M.titanyum).geometry, M.titanyum); g.add(c);
    const gr = grup();
    gr.add(cylY(0.0145, 0.0145, 0.056, 6, M.titanyum));                  // altıgen gerdirme gövdesi
    for (const y of [0.037, -0.037]) { const s6 = cylY(0.0135, 0.0135, 0.01, 6, M.kadmiyum); s6.position.y = y; s6.rotation.y = Math.PI / 6; gr.add(s6); }
    const gozA = halkaX(0.0175, 0.0055, M.titanyum, 18), gozB = halkaX(0.0175, 0.0055, M.titanyum, 18);
    const boyunA = cylY(0.0095, 0.012, 0.02, 12, M.titanyum), boyunB = cylY(0.012, 0.0095, 0.02, 12, M.titanyum);
    g.add(gr, gozA, gozB, boyunA, boyunB);
    hatveCubuk.push({ c, gr, gozA, gozB, boyunA, boyunB });
  }
  /* Makaslar: iki kiriş (ölçekli) + üç mafsal göbeği (ölçeksiz, menteşe ekseninde). */
  const makasKur = () => {
    const kollar = [0, 1].map(() => { const c = m(pahliKutuGeo(0.026, 1, 0.018, 0.004), M.titanyum); g.add(c); return c; });
    const gobekler = [0, 1, 2].map(() => {
      const gr = grup();
      gr.add(cylY(0.019, 0.019, 0.034, 20, M.titanyum));
      for (const y of [0.021, -0.021]) { const h = cylY(0.011, 0.011, 0.007, 6, M.kadmiyum); h.position.y = y; gr.add(h); }
      g.add(gr); return gr;
    });
    return { kollar, gobekler };
  };
  const makas = { don: makasKur(), sabit: makasKur() };
  /* Servolar: ölçeksiz gövde grubu (silindir, rakorlar, manifold, hortum) + krom mil (ölçekli). */
  const servo = servoAci.map((a) => {
    const taban = V(Math.cos(a) * 0.28, Math.sin(a) * 0.28, 2.50);
    const kok = grup(); kok.position.copy(taban); kok.rotation.z = a; g.add(kok);
    const govdeG = grup(); kok.add(govdeG);
    govdeG.add(latheY(v2([[0, 0.0], [0.024, 0.0], [0.03, 0.012], [0.036, 0.016], [0.036, 0.15], [0.032, 0.158], [0.032, 0.17], [0.018, 0.176], [0, 0.176]]), 36, M.eloksal));
    for (const y of [0.04, 0.125]) { const h = halkaY(0.0365, 0.004, M.titanyum, 36); h.position.y = y; govdeG.add(h); }
    const man = kutu(M, M.eloksal, 0.04, 0.07, 0.05, 0.006); man.position.set(0.04, 0.085, 0); govdeG.add(man);
    for (const z of [0.014, -0.014]) {
      const r = cylX(0.007, 0.007, 0.018, 6, M.kadmiyum); r.position.set(0.068, 0.10, z); govdeG.add(r);
      govdeG.add(m(supur(new THREE.CatmullRomCurve3([V(0.075, 0.10, z), V(0.088, 0.075, z * 1.3), V(0.072, 0.03, z * 1.5), V(0.05, 0.0, z * 1.5)]), 0.006, { seg: 16, radyal: 8 }), M.kablo));
    }
    for (const s of [1, -1]) { const k = kutu(M, M.eloksal, 0.03, 0.04, 0.008, 0.002); k.position.set(0, -0.004, 0.02 * s); govdeG.add(k); }
    const ayak = kutu(M, M.eloksal, 0.07, 0.07, 0.03, 0.006); ayak.position.copy(taban).setZ(2.47); ayak.rotation.z = a; sabit.add(ayak);
    const cubukS = m(cylY(0.0125, 0.0125, 1, 16, M.hidrolik).geometry, M.hidrolik); g.add(cubukS);
    const rot = cylY(0.016, 0.016, 0.03, 16, M.titanyum); g.add(rot);
    return { a, taban, kok, govdeG, cubukS, rot };
  });
  const sabitMakasTaban = V(0, -0.17, 2.58);
  const smAyak = kutu(M, M.eloksal, 0.05, 0.05, 0.04, 0.006); smAyak.position.copy(sabitMakasTaban); sabit.add(smAyak);

  const tmp = V(0, 0, 0), tmp2 = V(0, 0, 0), _q = new THREE.Quaternion(), _yonY = V(0, 1, 0);
  const yerel = (o, h) => g.worldToLocal(o.getWorldPosition(h));
  const yerlestirEksen = (o, p, eksen) => { o.position.copy(p); o.quaternion.setFromUnitVectors(_yonY, eksen); };
  g.userData.rotorRig = {
    tur: 'bas',
    /* ölçüm tutamakları (validator): dönen grup, eğik tabla pivotu, hatve çubukları */
    donen: don, egikTabla: pivot, hatveCubuklari: hatveCubuk.map(c => c.c), kavramalar: kavrama,
    guncelle({ psi, kolektif, boyuna, yanal }) {
      don.rotation.z = psi;
      const poz = egikTablaPozu(kolektif, boyuna, yanal);
      pivot.position.z = EGIK_Z0 + poz.yukselme;
      pivot.rotation.set(poz.rotX, poz.rotY, 0);
      koruk.scale.z = Math.max(0.05, pivot.position.z - 0.045 - KORUK_Z0);
      donenHalka.rotation.z = psi;
      const hatve = [];
      for (let i = 0; i < kavrama.length; i++) {
        const psiI = psi + i * TAU / kavrama.length;
        const th = swashplateState(kolektif, boyuna, yanal, (psiI + LUG_FAZ) * 180 / Math.PI).pitchDeg;
        kavrama[i].rotation.x = rad(th);
        hatve.push(th);
      }
      g.updateMatrixWorld(true);
      for (let i = 0; i < kavrama.length; i++) {
        const a = yerel(lugUc[i], tmp.clone()), b = yerel(hornUc[i], tmp2.clone());
        const H = hatveCubuk[i], d = b.clone().sub(a), L = d.length(), e = d.clone().multiplyScalar(1 / L);
        cubukYerlestir(H.c, a.clone().addScaledVector(e, 0.03), b.clone().addScaledVector(e, -0.03));
        const yan = V(-a.y, a.x, 0);           // rotil gözü ekseni: teğet
        H.gr.position.copy(a).lerp(b, 0.5); tabanaYonelt(H.gr, e, yan);
        for (const [goz, boyun, p, s] of [[H.gozA, H.boyunA, a, 1], [H.gozB, H.boyunB, b, -1]]) {
          goz.position.copy(p); tabanaYonelt(goz, e, yan);
          boyun.position.copy(p).addScaledVector(e, 0.03 * s); tabanaYonelt(boyun, e, yan);
        }
      }
      /* makaslar: iki kollu bağlantı, diz dışa bükülür; göbekler menteşe ekseninde */
      const bagla = (A, B, mk, u) => {
        const L = A.distanceTo(B) * 0.62 + 0.03;
        const K = diz(A, B, L, L, u);
        cubukYerlestir(mk.kollar[0], A, K); cubukYerlestir(mk.kollar[1], K, B);
        const n = B.clone().sub(A).cross(u).normalize();
        [A, K, B].forEach((p, j) => yerlestirEksen(mk.gobekler[j], p, n));
      };
      const A = yerel(yakaUc, V()), B = yerel(donMakasUc, V());
      bagla(A, B, makas.don, V(Math.cos(psi + Math.PI / 4), Math.sin(psi + Math.PI / 4), 0));
      const C = yerel(sabitMakasUc, V());
      bagla(sabitMakasTaban.clone(), C, makas.sabit, V(0, -1, 0));
      /* servolar: gövde tabanda sabit (mafsallı), mil eğik tablaya uzanır */
      servo.forEach((s, k) => {
        const ust = yerel(servoUc[k], V());
        const yon = ust.clone().sub(s.taban).normalize();
        _q.setFromAxisAngle(V(0, 0, 1), -s.a);
        s.govdeG.quaternion.setFromUnitVectors(_yonY, yon.clone().applyQuaternion(_q));
        const govdeUc = s.taban.clone().addScaledVector(yon, 0.17);
        cubukYerlestir(s.cubukS, govdeUc, ust.clone().addScaledVector(yon, -0.02));
        yerlestirEksen(s.rot, ust.clone().addScaledVector(yon, -0.018), yon);
      });
      return { hatve, poz };
    },
  };
  g.userData.rotorRig.guncelle({ psi: 0, kolektif: 6, boyuna: 0, yanal: 0 });
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   7) ANA ROTOR PALALARI (4)
   ══════════════════════════════════════════════════════════════════════ */
const PALA_KOK = 0.55;                                   // kavrama ucu (pala kökü) yarıçapı
/* Team 3 change: blade stations were laid out for R = 5,5 m. Stations outboard of the cuff (r > 1,05 m) are
   stretched linearly so the blade reaches OLCU.anaRotorR; for R = 5,5 m this is the identity. */
const KAF = 1.05, R_TASARIM = 5.5;
const rr = (r) => (r <= KAF ? r : KAF + (r - KAF) * (OLCU.anaRotorR - KAF) / (R_TASARIM - KAF));
const burulma = (r) => rad(OLCU.palaBurulmaDeg) * (rr(r) / OLCU.anaRotorR - 0.75);   // doğrusal burulma, 0,75R'de 0
/** Pala istasyonları (yerel r = global r − kök). */
function palaIstasyonlari() {
  const c = OLCU.palaVeter, R = OLCU.anaRotorR;
  const naca = (t) => nacaProfil(0.02, 0.4, t, 30);
  const elips = (th) => nacaProfil(0, 0.4, 0.12, 30).map(([s, z]) => [s, Math.sign(z) * 0.5 * th * Math.sqrt(Math.max(0, 1 - (2 * s - 1) ** 2))]);
  const karis = (A, B, f) => A.map(([s, z], i) => [s * (1 - f) + B[i][0] * f, z * (1 - f) + B[i][1] * f]);
  const ist = [];
  const ekle = (r, veter, profil, ileri = 0, yukari = 0) => ist.push({ r: rr(r) - PALA_KOK, veter, burulma: burulma(r), profil, ileri, yukari });
  /* kök bağlantısı (kalın elips) → manşet geçişi → profil */
  ekle(0.55, 0.13, elips(0.55));
  ekle(0.66, 0.14, elips(0.52));
  for (const [r, f] of [[0.76, 0.25], [0.86, 0.55], [0.96, 0.85], [1.05, 1]]) {
    const v = 0.14 + (c - 0.14) * f;
    ekle(r, v, karis(elips(0.52 * 0.14 / v), naca(0.13), f));
  }
  for (let r = 1.4; r <= 4.8 + 1e-9; r += 0.425) ekle(r, c, naca(0.12 - 0.02 * (r - 1.4) / 3.4));
  for (const [r, v] of [[5.04, 0.265], [5.28, 0.22]]) ekle(r, v, naca(0.095));
  return ist;
}
function palaUcu() {
  const R = OLCU.anaRotorR;
  const ist = [];
  /* ok uçlu kapak: hücum kenarı geriye süpürülür, uç hafifçe aşağı iner (anhedral) */
  for (const [r, v, t, sw, dz] of [[5.28, 0.22, 0.095, 0, 0], [5.34, 0.205, 0.092, -0.022, -0.002], [5.40, 0.185, 0.088, -0.048, -0.005],
    [5.45, 0.16, 0.084, -0.074, -0.009], [5.485, 0.13, 0.08, -0.095, -0.013], [5.50, 0.10, 0.075, -0.11, -0.016]]) {
    ist.push({ r: rr(r) - PALA_KOK, veter: v, burulma: burulma(r), profil: nacaProfil(0.02, 0.4, t, 30), ileri: sw, yukari: dz });
  }
  return ist;
}
/** Ön kenar erozyon şeridi: profilin hücum kenarına yakın %14'lük açık kesiti, dışa 1,6 mm kaydırılmış. */
function erozyonIstasyonlari() {
  const c = OLCU.palaVeter;
  const ist = [];
  /* İndeksle seç (s değeriyle değil): kamburluk s'yi istasyondan istasyona
     kaydırır ve nokta sayısı değişirse loft kopar. Simetrik kosinüs aralığında
     x ≤ 0,14 olan nokta sayısı sabittir. */
  const N = 60;
  let k = 0; for (let i = 0; i < N; i++) if (0.5 * (1 - Math.cos(Math.PI * i / (N - 1))) <= 0.14) k++;
  const kes = (prof, veter) => {
    const alt = prof.slice(N - 1 - (k - 1), N - 1 + k);
    /* 2B normal boyunca kaydır (veter birimine çevrilmiş) */
    const d = 0.0016 / veter;
    return alt.map(([s, z], i) => {
      const a = alt[Math.max(0, i - 1)], b = alt[Math.min(alt.length - 1, i + 1)];
      let tx = b[0] - a[0], tz = b[1] - a[1]; const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
      return [s + tz * d, z - tx * d];
    });
  };
  for (let r = 1.3; r <= 5.26; r += 0.33) {
    const v = r <= 4.8 ? c : c + (0.22 - c) * (r - 4.8) / 0.48;
    const t = r <= 4.8 ? 0.12 - 0.02 * Math.max(0, r - 1.4) / 3.4 : 0.095;
    ist.push({ r: rr(r) - PALA_KOK, veter: v, burulma: burulma(r), profil: kes(nacaProfil(0.02, 0.4, t, N), v) });
  }
  return ist;
}
function anaPalalarKur(M) {
  const g = grup('ana-palalar');
  const don = grup(); don.position.z = GOBEK_Z; g.add(don);
  const govdeGeo = kanatLoft(palaIstasyonlari());
  const ucGeo = kanatLoft(palaUcu(), { kapakBas: false });
  const erGeo = kanatLoft(erozyonIstasyonlari(), { kapakBas: false, kapakSon: false });
  const hatve = [];
  for (let i = 0; i < OLCU.palaSayisi; i++) {
    const az = grup(); az.rotation.z = i * TAU / OLCU.palaSayisi; don.add(az);
    const kon = grup(); kon.position.x = PALA_KOK; kon.rotation.y = -KONLAMA; az.add(kon);
    const h = grup(); kon.add(h);
    h.add(m(govdeGeo, M.kompozit), m(ucGeo, M.ucKapak), m(erGeo, M.erozyon));
    /* trim tabı: firar kenarında küçük ayar levhası */
    const r0 = 3.75, tab = kutu(M, M.metalKoyu, 0.30, 0.04, 0.004, 0.001);
    const tb = grup(); tb.position.x = rr(r0) - PALA_KOK; tb.rotation.x = burulma(r0); h.add(tb);
    tab.position.set(0, -0.75 * OLCU.palaVeter - 0.016, 0); tb.add(tab);
    hatve.push(h);
  }
  g.userData.rotorRig = {
    tur: 'pala',
    donen: don, hatveDugumleri: hatve,
    guncelle({ psi, kolektif, boyuna, yanal }) {
      don.rotation.z = psi;
      const out = [];
      hatve.forEach((h, i) => {
        const psiI = psi + i * TAU / hatve.length;
        const th = swashplateState(kolektif, boyuna, yanal, (psiI + LUG_FAZ) * 180 / Math.PI).pitchDeg;
        h.rotation.x = rad(th); out.push(th);
      });
      return { hatve: out };
    },
  };
  g.userData.rotorRig.guncelle({ psi: 0, kolektif: 6, boyuna: 0, yanal: 0 });
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   8) KUYRUK KONİSİ + TAHRİK MİLİ
   ══════════════════════════════════════════════════════════════════════ */
export const KUYRUK_ISTASYON = Object.freeze([
  { x: -6.82, zt: 2.12, zb: 1.86, zc: 1.99, w: 0.12, nt: 2.1, nb: 2.1 },
  { x: -6.55, zt: 2.13, zb: 1.84, zc: 1.985, w: 0.15, nt: 2.1, nb: 2.1 },
  { x: -5.00, zt: 2.07, zb: 1.72, zc: 1.895, w: 0.215, nt: 2.1, nb: 2.1 },
  { x: -3.50, zt: 2.06, zb: 1.60, zc: 1.83, w: 0.29, nt: 2.1, nb: 2.1 },
  { x: -2.15, zt: 2.07, zb: 1.53, zc: 1.80, w: 0.36, nt: 2.15, nb: 2.15 },
]);
const MIL_Z = (x) => 2.12 + (2.18 - 2.12) * (x + 2.2) / (-6.42 + 2.2);   // kuyruk konisi tepesinin 5 cm üstü

function kuyrukKonisiKur(M, { milKaportasi = 'tam' } = {}) {
  const g = grup('kuyruk-konisi');
  const Y = superElipsGovde(KUYRUK_ISTASYON);
  g.add(m(loftDelikli(Y, { dx: 0.08, dt: TAU / 72, kapak: { bas: true, son: true } }), M.boya));
  for (const s of [1, -1]) {
    g.add(m(yama(Y, { x0: -6.70, x1: -2.15, t0: s > 0 ? 1.63 : -1.72, t1: s > 0 ? 1.72 : -1.63, kaydir: 0.0014, nx: 90, nt: 3 }), M.serit));
  }
  for (const x of [-3.40, -4.60, -5.80]) g.add(m(yuzeyCizgisi(Y, [[x, -Math.PI + 0.001], [x, Math.PI - 0.001]], { r: 0.004, kaydir: 0.0012, adim: 0.03, radyal: 5 }), M.oluk, { golgeAt: false }));
  /* Akış ayırıcı şerit (strake): sol üst omuzda, kuyruk rotoru yükünü azaltır. */
  g.add(m(yuzeyCizgisi(Y, [[-2.45, 0.92], [-5.30, 0.92]], { r: 0.011, kaydir: 0.02, adim: 0.04, radyal: 8 }), M.boyaAcik));
  /* Alt bıçak anten. */
  { const p = Y.P(-3.2, Math.PI); const a = bicak(M.boyaAcik, [[0, 0], [0.22, 0], [0.13, -0.15], [0.06, -0.15]], 0.014); a.position.copy(p).add(V(-0.1, 0, 0.01)); g.add(a); }
  /* Tahrik mili: 4 segment, esnek disk kaplinler, askı yatakları. */
  const x0 = -2.20, x1 = -6.42, n = 4;
  const milGrup = grup();
  for (let i = 0; i < n; i++) {
    const xa = x0 + (x1 - x0) * i / n, xb = x0 + (x1 - x0) * (i + 1) / n;
    const a = V(xa - 0.04, 0, MIL_Z(xa - 0.04)), b = V(xb + 0.04, 0, MIL_Z(xb + 0.04));
    milGrup.add(cubuk(M.metal, 0.032, a, b, 20));
  }
  for (let i = 0; i <= n; i++) {
    const x = x0 + (x1 - x0) * i / n, z = MIL_Z(x);
    const kap = cylX(0.058, 0.058, 0.05, 28, M.metalKoyu); kap.position.set(x, 0, z); milGrup.add(kap);
    for (const dx of [-0.03, 0.03]) { const d = cylX(0.05, 0.05, 0.008, 28, M.celik); d.position.set(x + dx, 0, z); milGrup.add(d); }
    if (i > 0 && i < n) {
      /* askı yatağı: güverte ayağı + yatak gövdesi (askı ortada, kaplinin yanında) */
      const xh = x - 0.22;
      const ayak = kutu(M, M.metalKoyu, 0.12, 0.16, 0.05, 0.01); ayak.position.set(xh, 0, Y.P(xh, 0).z + 0.012); milGrup.add(ayak);
      const yat = cylX(0.055, 0.055, 0.07, 24, M.metal); yat.position.set(xh, 0, MIL_Z(xh)); milGrup.add(yat);
      for (const s of [1, -1]) milGrup.add(cubuk(M.metalKoyu, 0.012, V(xh, 0.06 * s, Y.P(xh, 0).z + 0.03), V(xh, 0.03 * s, MIL_Z(xh) - 0.02)));
    }
  }
  /* Uç kaplin: ilk segment öne, MGB çıkışına giden hatta. */
  g.add(milGrup);
  /* Mil kaportası: üstte yarım kabuk. 'kesik' = sağ yarı açık (mili görmek için). */
  const L = x0 - x1, egim = Math.atan2(MIL_Z(x0) - MIL_Z(x1), x0 - x1);
  const prof = v2([[0.0, -0.03], [0.09, -0.01], [0.10, 0.04], [0.10, L - 0.04], [0.09, L + 0.01], [0.0, L + 0.03]]);
  /* tam: üstü ve iki yanı örter, kenarlar koni yüzeyine oturur; kesik: yalnız sağ yarı (soldan mil görünür) */
  const aci = milKaportasi === 'kesik' ? 2.3 : 4.4;
  const yon = milKaportasi === 'kesik' ? PHI_X.ust + 1.0 : PHI_X.ust;   // kesik: sağ yarıyı örter, kameranın baktığı sol yan açık
  const kap = latheXYonlu(prof, 40, M.boyaCift || (M.boyaCift = Object.assign(M.boya.clone(), { side: THREE.DoubleSide, name: 'boya-cift' })), yon, aci);
  const kg = grup('mil-kaportasi');
  kg.add(kap); kap.position.set(x1, 0, 0);
  kg.position.set(0, 0, MIL_Z(x1)); kg.rotation.y = -egim;
  /* kaporta, kökeni x1'de; eksen X boyunca L uzunlukta: x1 → x0 */
  g.add(kg);
  kg.name = '';
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   9) DİKEY + YATAY STABİLİZÖR (uç plakalı)
   ══════════════════════════════════════════════════════════════════════ */
/** kanatLoft geometrisini döndür: açıklık → Z (dikey) ya da açıklık → −Y (yatay). */
const dikeyCevir = new THREE.Matrix4().set(0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1);    // (x,y,z) → (y, z, x)
const yatayCevir = new THREE.Matrix4().set(0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1);  // (x,y,z) → (y, −x, z)
function stabilizorlerKur(M) {
  const g = grup('stabilizorler');
  const naca = nacaProfil(0, 0.4, 0.12, 26);
  /* Dikey stabilizör: kök veteri 0,95 m, tepe 0,55 m, hücum kenarı ~40° süpürülü; alt (ventral) parça kuyruk kızağını taşır. */
  const dk = [[1.50, 0.50, -6.82], [1.98, 0.95, -6.64], [2.40, 0.86, -6.96], [2.80, 0.68, -7.22], [3.05, 0.55, -7.42]]
    .map(([z, v, xle]) => ({ r: z, veter: v, burulma: 0, profil: naca, ileri: xle }));
  const dg = kanatLoft(dk, { eksenOran: 0 }); dg.applyMatrix4(dikeyCevir); dg.computeVertexNormals();
  g.add(m(dg, M.boya));
  /* tepe: çarpışma önleme ışığı + firar kenarında beyaz seyrüsefer ışığı */
  const tepe = kutu(M, M.metalKoyu, 0.18, 0.08, 0.04, 0.01); tepe.position.set(-7.55, 0, 3.06); g.add(tepe);
  const kL = m(kureGeoZ(0.032, 16, 8, 0, TAU, 0, Math.PI / 2), M.kirmizi, { golgeAt: false }); kL.position.set(-7.55, 0, 3.08); g.add(kL);
  const bL = m(new THREE.SphereGeometry(0.025, 12, 8), M.beyaz, { golgeAt: false }); bL.position.set(-7.97, 0, 2.95); g.add(bL);
  /* dikey stabilizör üstünde şerit (livre devamı): ince yama yerine bıçak profilli kuşak */
  /* Kuyruk kızağı (korumalı boru). */
  const kiz = new THREE.CatmullRomCurve3([V(-6.98, 0, 1.56), V(-7.08, 0, 1.30), V(-7.30, 0, 1.24), V(-7.45, 0, 1.36)], false, 'centripetal');
  g.add(m(supur(kiz, 0.022, { seg: 30, radyal: 10, kapak: true }), M.metal));
  /* Yatay stabilizör: açıklık 2,6 m, veter 0,55 m, ters kamburluk yerine simetrik profil, −2° açı. */
  const ys = [-1.30, -0.65, 0, 0.65, 1.30].map((r) => ({ r, veter: 0.55 - 0.06 * Math.abs(r) / 1.3, burulma: rad(-2), profil: naca, ileri: -4.75 - 0.03 * Math.abs(r) / 1.3, yukari: 0 }));
  const yg = kanatLoft(ys, { eksenOran: 0 }); yg.applyMatrix4(yatayCevir); yg.computeVertexNormals(); yg.translate(0, 0, 1.94);
  g.add(m(yg, M.boya));
  /* Uç plakaları + seyrüsefer ışıkları (sol kırmızı, sağ yeşil). */
  for (const s of [1, -1]) {
    const up = [[1.68, 0.36, -4.83], [1.94, 0.46, -4.78], [2.32, 0.34, -4.92]].map(([z, v, xle]) => ({ r: z, veter: v, burulma: 0, profil: nacaProfil(0, 0.4, 0.10, 20), ileri: xle }));
    const ug = kanatLoft(up, { eksenOran: 0 }); ug.applyMatrix4(dikeyCevir); ug.computeVertexNormals(); ug.translate(0, 1.31 * s, 0);
    g.add(m(ug, M.boya));
    const isik = m(new THREE.SphereGeometry(0.026, 12, 8), s > 0 ? M.kirmizi : M.yesil, { golgeAt: false });
    isik.position.set(-4.80, 1.345 * s, 1.95); g.add(isik);
    /* uç plakasına şampanya çizgi: livrenin tek ton tekrarı */
    const c = kutu(M, M.serit, 0.30, 0.004, 0.035, 0.001); c.position.set(-5.0, 1.345 * s, 2.12); c.rotation.y = 0.12; g.add(c);
  }
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   10) KUYRUK ROTORU: 90° dişli kutusu, göbek, 4 pala
   ══════════════════════════════════════════════════════════════════════ */
function kuyrukRotoruKur(M) {
  const g = grup('kuyruk-rotoru');
  const C = TGB_MERKEZ;
  /* 90° dişli kutusu: giriş (öne, mil), konik dişli gövdesi, çıkış (sola, göbeğe). */
  const gir = cylX(0.06, 0.07, 0.17, 28, M.dokum); gir.position.set(C.x + 0.15, C.y - 0.06, C.z); g.add(gir);
  const fl = halkaX(0.068, 0.01, M.metalKoyu, 28); fl.position.set(C.x + 0.23, C.y - 0.06, C.z); g.add(fl);
  const gov = m(new THREE.SphereGeometry(0.115, 32, 20), M.dokum); gov.position.copy(C); gov.scale.set(1, 0.9, 1); g.add(gov);
  const cik = cylY(0.07, 0.085, 0.16, 28, M.dokum); cik.position.set(C.x, C.y + 0.12, C.z); g.add(cik);
  for (let i = 0; i < 4; i++) { const h = halkaY(0.09, 0.006, M.metalKoyu, 28); h.position.set(C.x, C.y + 0.07 + i * 0.03, C.z); g.add(h); }
  const kapak = cylZ(0.03, 0.03, 0.03, 16, M.metalKoyu); kapak.position.set(C.x, C.y, C.z + 0.12); g.add(kapak);
  const ayak = kutu(M, M.metalKoyu, 0.22, 0.14, 0.05, 0.01); ayak.position.set(C.x + 0.02, C.y - 0.05, C.z - 0.10); g.add(ayak);
  /* Dönen grup (ekseni Y). */
  const don = grup(); don.position.copy(KUYRUK_MERKEZ); g.add(don);
  const gobek = cylY(0.075, 0.075, 0.07, 28, M.metalKoyu); don.add(gobek);
  const kubbe = latheX(v2([[0.06, 0], [0.055, 0.03], [0.03, 0.05], [0, 0.055]]), 24, M.metalKoyu);
  kubbe.rotation.z = Math.PI / 2; kubbe.position.y = 0.035; don.add(kubbe);
  /* hatve değiştirme örümceği (dış yanda) */
  const orumcek = cylY(0.03, 0.03, 0.06, 16, M.metalKoyu); orumcek.position.y = 0.09; don.add(orumcek);
  const R = OLCU.kuyrukRotorR, naca = nacaProfil(0, 0.4, 0.12, 22);
  const ist = [];
  for (const [r, v] of [[0.12, 0.09], [0.20, 0.155], [0.50, 0.155], [0.85, 0.15], [0.96, 0.14], [1.0, 0.11]]) {
    ist.push({ r, veter: v, burulma: rad(-6) * (r / R - 0.75), profil: r < 0.15 ? nacaProfil(0, 0.4, 0.3, 22) : naca });
  }
  const palaGeo = kanatLoft(ist); palaGeo.rotateX(-Math.PI / 2);   // hücum kenarı −Z (dönüş yönü), kalınlık Y
  const hatveler = [];
  for (let i = 0; i < OLCU.kuyrukPalaSayisi; i++) {
    const az = grup(); az.rotation.y = i * TAU / OLCU.kuyrukPalaSayisi + Math.PI / 4; don.add(az);
    const h = grup(); az.add(h); h.rotation.x = rad(8);
    h.add(m(palaGeo, M.kompozit));
    const uc = kutu(M, M.ucKapak, 0.05, 0.019, 0.125, 0.004); uc.position.set(0.975, 0, 0); uc.rotation.x = 0; h.add(uc);
    const kv = cylX(0.03, 0.035, 0.12, 16, M.metal); kv.position.x = 0.10; h.add(kv);
    /* hatve bağlantısı: örümcekten pala koluna */
    const kolU = new THREE.Object3D(); kolU.position.set(0.12, 0.05, -0.07); h.add(kolU);
    hatveler.push({ h, kolU, az });
  }
  const linkler = hatveler.map(() => { const c = m(cylY(0.008, 0.008, 1, 8, M.celik).geometry, M.celik); don.add(c); return c; });
  const tmp = V(0, 0, 0);
  g.userData.rotorRig = {
    tur: 'kuyruk',
    donen: don,
    guncelle({ psiKuyruk, kuyrukHatve = 8 }) {
      don.rotation.y = psiKuyruk;
      hatveler.forEach(({ h }) => { h.rotation.x = rad(kuyrukHatve); });
      don.updateMatrixWorld(true);
      hatveler.forEach(({ kolU, az }, i) => {
        const b = don.worldToLocal(kolU.getWorldPosition(tmp.clone()));
        const a = V(0, 0.11, 0).add(V(Math.cos(az.rotation.y), 0, -Math.sin(az.rotation.y)).multiplyScalar(0.035));
        cubukYerlestir(linkler[i], a, b);
      });
      return { psiKuyruk };
    },
  };
  g.userData.rotorRig.guncelle({ psiKuyruk: 0, kuyrukHatve: 8 });
  golgele(g);
  return g;
}

/* ══════════════════════════════════════════════════════════════════════
   KÜTÜPHANE · MONTAJ · GÜNCELLEME
   ══════════════════════════════════════════════════════════════════════ */
export const BLOKLAR = Object.freeze([
  { id: 'govde', ad: 'Gövde ve kabin', kisa: 'Gövde',
    gorev: 'Mürettebatı, yolcuyu ve yükü taşır; motor, dişli kutusu, iniş takımı ve kuyruk konisi bu yapıya bağlanır. Kayar kapı geniş kabin girişi verir; koyu renkli cam paneller çerçevelidir.',
    olcu: [['Gövde genişliği', '1,63 m'], ['Gövde uzunluğu', '≈ 11,4 m'], ['Cam paneli', '10']],
    kaynak: 'Genişlik: Bell 429 TCDS; uzunluk: A109 TCDS (11,45 m)' },
  { id: 'inis-takimi', ad: 'Kızaklı iniş takımı', kisa: 'İniş takımı',
    gorev: 'Bükülmüş çapraz borular iniş darbesini esneyerek söndürür; kızak boruları yükü zemine yayar, aşınma pabuçları kızağı korur, basamak kabine çıkışı verir.',
    olcu: [['Kızak izi', '2,10 m'], ['Çapraz boru', '2 adet'], ['Kızak boyu', '≈ 4,6 m']],
    kaynak: 'Model seçimi (TCDS kızak izini vermez)' },
  { id: 'kokpit', ad: 'Kokpit ve kabin içi', kisa: 'Kokpit',
    gorev: 'Çevrimsel kol rotor diskini eğer, kolektif kol bütün palaların hatvesini birlikte değiştirir, pedallar kuyruk rotoru hatvesiyle yönü verir. Dört ekran uçuş ve seyrüsefer bilgisini gösterir.',
    olcu: [['Pilot', '2'], ['Yolcu', '6 (karşılıklı)'], ['Ekran', '4']],
    kaynak: 'Yerleşim modeldir; sınıfta tipik 1–2 pilot + 6–7 yolcu' },
  { id: 'kaporta-motor', ad: 'Motor kaportası ve iki turboşaft', kisa: 'Motorlar',
    gorev: 'Her motor havayı elekli girişten alır, santrifüj kompresörde sıkıştırır, yanma odasında yakar ve serbest türbinle mile güç verir; egzoz yana atılır. Yan kapaklar menteşeden açılır.',
    olcu: [['Motor', '2 turboşaft'], ['Güç (sınıf)', '418–544 kW'], ['Kademe', 'santrifüj']],
    kaynak: 'Güç: AW109 PW206C 418 kW, Bell 429 PW207D1 544 kW kalkış' },
  { id: 'mgb', ad: 'Ana dişli kutusu (MGB)', kisa: 'MGB',
    gorev: 'İki motorun gücünü birleştirip ana rotor devrine indirir ve kuyruk rotoru çıkışını verir. Dört bağlantı çubuğu rotor itkisini tavan güvertesine aktarır.',
    olcu: [['Çıkış devri', '385 dev/dk'], ['Giriş', '2 motor'], ['Bağlantı çubuğu', '4']],
    kaynak: '%100 NR = 385 dev/dk: A109 TCDS' },
  { id: 'rotor-basligi', ad: 'Ana rotor başlığı', kisa: 'Rotor başlığı',
    gorev: 'Sabit ve dönen eğik tabla, kolektif ve çevrimsel girdiyi hatve çubuklarıyla palalara taşır. Kavramalar elastomerik yataklarda hatve ekseninde döner; makaslar tablaları mile ve gövdeye kenetler, sönümleyiciler sürükleme salınımını söndürür.',
    olcu: [['Pala kavraması', '4 · elastomerik yatak'], ['Servo', '3 hidrolik'], ['Hatve kolu', '0,14 m']],
    kaynak: 'Geometri modeldir; kinematik rotorcraft-model.swashplateState' },
  { id: 'ana-palalar', ad: 'Ana rotor palaları', kisa: 'Palalar',
    gorev: 'Kanat kesitli kompozit palalar uca doğru burulur ve incelir; ok uçlu kapak uçtaki sıkıştırılabilirliği ve gürültüyü azaltır, ön kenar şeridi kum ve yağmur erozyonunu karşılar.',
    olcu: [['Çap', '11,0 m'], ['Pala', '4'], ['Veter', '≈ 0,30 m'], ['Burulma', '−10°']],
    kaynak: 'Çap: A109 TCDS; veter: σ ≈ 0,07 varsayımı (doğrulanmadı)' },
  { id: 'kuyruk-konisi', ad: 'Kuyruk konisi ve tahrik mili', kisa: 'Kuyruk konisi',
    gorev: 'Kuyruk rotorunu tork kolunun ucuna taşır. Dört segmentli tahrik mili askı yataklarında döner; disk kaplinler gövde esnemesini karşılar, mil kaportası onu örter.',
    olcu: [['Mil', '≈ 4,2 m'], ['Segment', '4'], ['Askı yatağı', '3']],
    kaynak: 'Model seçimi' },
  { id: 'stabilizorler', ad: 'Dikey ve yatay stabilizör', kisa: 'Stabilizörler',
    gorev: 'Dikey stabilizör ileri uçuşta kuyruk rotorunun yükünü alır; uç plakalı yatay stabilizör yunuslama tutumunu düzeltir. Seyrüsefer ışıkları uç plakalarda.',
    olcu: [['Yatay açıklık', '2,6 m'], ['Dikey kök veteri', '0,95 m'], ['Uç plakası', '2']],
    kaynak: 'Model seçimi' },
  { id: 'kuyruk-rotoru', ad: 'Kuyruk rotoru', kisa: 'Kuyruk rotoru',
    gorev: '90° dişli kutusu mili döndürür; dört palalı rotor ana rotorun tepki torkunu dengeler ve pedal girdisiyle yön verir. Devri ana rotora dişliyle bağlıdır.',
    olcu: [['Çap', '2,0 m'], ['Pala', '4'], ['Devir oranı', '5,5 ×']],
    kaynak: 'Çap: A109 TCDS; pala sayısı: Bell 429 TCDS; oran: eşit uç hızı varsayımı' },
]);
const KURUCU = {
  'govde': (M) => govdeKur(M),
  'inis-takimi': (M) => inisTakimiKur(M),
  'kokpit': (M) => kokpitKur(M),
  'kaporta-motor': (M, o) => motorKaportaKur(M, o),
  'mgb': (M) => mgbKur(M),
  'rotor-basligi': (M) => rotorBasligiKur(M),
  'ana-palalar': (M) => anaPalalarKur(M),
  'kuyruk-konisi': (M, o) => kuyrukKonisiKur(M, o),
  'stabilizorler': (M) => stabilizorlerKur(M),
  'kuyruk-rotoru': (M) => kuyrukRotoruKur(M),
};

/** Tek blok. Dönen grup helikopter çerçevesindedir (yuvasında); merkeze almak çağıranın işi. */
export function blokKur(id, { M = null, kaportaAcik, milKaportasi } = {}) {
  if (!KURUCU[id]) throw new Error(`heli-parcalar: bilinmeyen blok '${id}'`);
  const mat = M || heliMalzemeleri();
  const g = KURUCU[id](mat, { kaportaAcik, milKaportasi });
  g.name = id;
  g.userData.blok = id;
  g.userData.parca = true;
  g.userData.bilgi = BLOKLAR.find(b => b.id === id);
  return g;
}

/** Tam helikopter: 10 blok, her biri kendi yuvasında. */
export function helikopterKur({ M = null, kaportaAcik = false, milKaportasi = 'tam' } = {}) {
  const mat = M || heliMalzemeleri();
  const kok = grup('helikopter');
  for (const b of BLOKLAR) kok.add(blokKur(b.id, { M: mat, kaportaAcik, milKaportasi }));
  kok.userData.M = mat;
  return kok;
}

/** Ana rotor azimutu: rpm × görsel yavaşlatma. */
export function rotorAzimutu(t, { rpm = OLCU.anaRotorDevir, yavaslatma = 1 } = {}) {
  return TAU * rpm / 60 * t * yavaslatma;
}

/**
 * Rotor + eğik tabla + kuyruk rotoru. Kökün altındaki her rig'i günceller.
 * Kuyruk azimutu = ψ × KUYRUK_ORANI (dişli bağı).
 */
export function rotorGuncelle(kok, { psi = 0, kolektif = 6, boyuna = 0, yanal = 0, kuyrukHatve = 8 } = {}) {
  const sonuc = { palaHatve: null, egikTabla: null, kuyrukPsi: psi * KUYRUK_ORANI };
  kok.traverse((o) => {
    const r = o.userData.rotorRig;
    if (!r) return;
    if (r.tur === 'kuyruk') r.guncelle({ psiKuyruk: sonuc.kuyrukPsi, kuyrukHatve });
    else {
      const out = r.guncelle({ psi, kolektif, boyuna, yanal });
      if (out.hatve) sonuc.palaHatve = out.hatve;
      if (out.poz) sonuc.egikTabla = { egimXDeg: out.poz.rotX * 180 / Math.PI, egimYDeg: out.poz.rotY * 180 / Math.PI, yukselmeM: out.poz.yukselme };
    }
  });
  if (!sonuc.egikTabla) {
    const p = egikTablaPozu(kolektif, boyuna, yanal);
    sonuc.egikTabla = { egimXDeg: p.rotX * 180 / Math.PI, egimYDeg: p.rotY * 180 / Math.PI, yukselmeM: p.yukselme };
  }
  return sonuc;
}

/* ── Montaj koreografisi ─────────────────────────────────────────────
   Sıra: gövde → iniş takımı → kokpit → MGB → motorlar (kaporta kapakları
   AÇIK gelir) → rotor başlığı → palalar → kuyruk konisi → stabilizörler →
   kuyruk rotoru. MGB motorlardan önce: motor çıkış milleri MGB girişlerine
   bağlanır ve ön kaporta MGB'nin üstünü örter — tersi sırada MGB kaportanın
   içinden geçerdi. Kaporta kapakları kendi adımından sonra kapanır. Her blok
   kendi takılış yönünden gelir (rotor parçaları yukarıdan, kuyruk arkadan,
   kuyruk rotoru yandan). */
const ADIM = 0.85, SURE = 1.15;
export const MONTAJ_SIRASI = Object.freeze([
  ['govde', [0, 0, 1.4]],
  ['inis-takimi', [0, 0, -1.3]],
  ['kokpit', [3.6, 0, 0.2]],
  ['mgb', [0, 0, 2.6]],
  ['kaporta-motor', [0, 0, 2.2]],
  ['rotor-basligi', [0, 0, 2.8]],
  ['ana-palalar', [0, 0, 3.2]],
  ['kuyruk-konisi', [-3.2, 0, 0]],
  ['stabilizorler', [-1.8, 0, 1.2]],
  ['kuyruk-rotoru', [0, 2.4, 0]],
].map(([id, gelis], i) => Object.freeze({ id, gelis, baslangic: i * ADIM, sure: SURE, adim: i + 1 })));
export const montajToplamSure = MONTAJ_SIRASI[MONTAJ_SIRASI.length - 1].baslangic + SURE;

const yumusak = (u) => { const t = Math.min(1, Math.max(0, u)); return 1 - Math.pow(1 - t, 3); };
/** Koreografiyi t saniyesine uygular (saf: aynı t → aynı poz). */
export function montajPozu(kok, t) {
  let adim = 0, ilerleme = 0;
  for (const s of MONTAJ_SIRASI) {
    const b = kok.getObjectByName(s.id);
    if (!b) continue;
    const u = (t - s.baslangic) / s.sure;
    if (u <= 0) { b.visible = false; continue; }
    b.visible = true;
    const k = 1 - yumusak(u);
    b.position.set(s.gelis[0] * k, s.gelis[1] * k, s.gelis[2] * k);
    if (s.id === 'kaporta-motor') {
      /* kapaklar açık iner, blok oturduktan 0,3 s sonra 0,9 s'de kapanır */
      const kap = 1 - yumusak((t - s.baslangic - s.sure - 0.3) / 0.9);
      b.traverse(o => { if (o.userData.kaportaKapak) o.rotation.x = o.userData.kaportaKapak * KAPAK_ACI * kap; });
    }
    if (u > 0) adim = s.adim;
    ilerleme += Math.min(1, u);
  }
  return { adim, bitti: t >= montajToplamSure, ilerleme: ilerleme / MONTAJ_SIRASI.length };
}

/* ── Patlatma beyanı ─────────────────────────────────────────────────
   assemblyFromScene adlı düğümlerden montaj grafiği türetir; burada yalnız
   `userData.parca` taşıyanlar parça sayılır (10 blok + 2 motor) ve ebeveyn
   ilişkisi GERÇEK takılış zincirine çevrilir: palalar başlığa, başlık MGB'ye,
   kuyruk rotoru ve stabilizörler kuyruk konisine, motorlar kaportaya. Kütle
   gösterilmez (ölçülmedi); etiketin ikinci satırı sınıf-tipik ölçüdür. */
const EBEVEYN = Object.freeze({
  'inis-takimi': 'govde', 'kokpit': 'govde', 'kaporta-motor': 'govde', 'mgb': 'govde',
  'rotor-basligi': 'mgb', 'ana-palalar': 'rotor-basligi', 'kuyruk-konisi': 'govde',
  'stabilizorler': 'kuyruk-konisi', 'kuyruk-rotoru': 'kuyruk-konisi',
  'motor-sol': 'kaporta-motor', 'motor-sag': 'kaporta-motor',
});
/* Çıkış yönleri (beyan): rotor sütunu mil boyunca yukarı, kaporta + motorlar
   arkaya-yukarı (sütunla aynı şeride girmesin), kokpit kameraya (sol, +Y) doğru yana ve biraz yukarı,
   kuyruk rotoru kendi mili boyunca sola, stabilizörler koniden yukarı. */
const YON = Object.freeze({
  'inis-takimi': [0, 0, -1], 'kokpit': [0, 1, 0.3], 'kaporta-motor': [-0.75, 0, 0.66],
  'mgb': [0, 0, 1], 'rotor-basligi': [0, 0, 1], 'ana-palalar': [0, 0, 1],
  'kuyruk-konisi': [-1, 0, 0], 'stabilizorler': [0, 0, 1], 'kuyruk-rotoru': [0, 1, 0],
});
const ETIKET = Object.freeze({
  'govde': ['Gövde ve kabin', 'gen. 1,63 m'], 'inis-takimi': ['İniş takımı', 'iz 2,10 m'],
  'kokpit': ['Kokpit', '2 + 6 koltuk'], 'kaporta-motor': ['Motor kaportası', 'menteşeli kapak'],
  'mgb': ['Ana dişli kutusu', '385 dev/dk çıkış'], 'rotor-basligi': ['Rotor başlığı', 'eğik tabla + 4 kavrama'],
  'ana-palalar': ['Ana rotor palaları', 'Ø 11,0 m'], 'kuyruk-konisi': ['Kuyruk konisi', '4 segment mil'],
  'stabilizorler': ['Stabilizörler', 'açıklık 2,6 m'], 'kuyruk-rotoru': ['Kuyruk rotoru', 'Ø 2,0 m'],
  'motor-sol': ['Turboşaft (sol)', 'santrifüj kompresör'], 'motor-sag': ['Turboşaft (sağ)', 'serbest türbin'],
});
export function heliMontajBeyani(THREE_, kok, { assemblyFromScene }) {
  const sira = new Map(MONTAJ_SIRASI.map(s => [s.id, s.adim]));
  const d = assemblyFromScene(THREE_, kok, { maxDepth: 3, minOran: 0.01, adAyikla: (o) => (o.userData.parca ? o.name : '') });
  let parts = d.parts.filter(p => !p.sentetik);
  const nodes = d.nodes;
  for (const p of d.parts) if (p.sentetik) nodes.delete(p.id);
  for (const p of parts) {
    p.parent = EBEVEYN[p.id] ?? null;
    if (YON[p.id]) p.dir = YON[p.id].slice();
    const [ad, no] = ETIKET[p.id] || [p.id, ''];
    p.ad = ad; p.tech = { no };
    p.massKg = undefined; p.tahmini = false;
    p.step = sira.get(p.id) ?? (sira.get(EBEVEYN[p.id]) ?? 1) + 0.5;
    p.why = `Blok: ${ad}. Ebeveyn takılış zincirinden (heli-parcalar EBEVEYN tablosu).`;
  }
  return { parts, nodes };
}
