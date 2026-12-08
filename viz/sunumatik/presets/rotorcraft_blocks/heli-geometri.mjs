/* heli-geometri.mjs — helikopter kitinin geometri ve malzeme altyapısı.
 *
 * Saf modül: DOM yok, zamanlayıcı yok, Math.random yok (tohumlu üreteç). node'da
 * `scripts/three-resolver.mjs` ile yüklenir; bu yüzden dokular tuvalle değil
 * DataTexture ile üretilir.
 *
 * İçerik
 *   pchip(xs, ys)                  tekdüze kübik ara değerleme (aşmasız spline) — gövde profilleri
 *   superElipsGovde(istasyonlar)   istasyon tablosundan P(x, θ) yüzey işlevi (θ = 0 tepe, +π/2 sol/+Y)
 *   loftDelikli(yuzey, ...)        ızgara loft; (x, θ) dikdörtgen DELİKLER ızgara çizgisine oturur
 *   yama(yuzey, ...)               yüzeyin bir parçası, normal boyunca kaydırılmış (cam, şerit, elek)
 *   yuzeyCizgisi(yuzey, ...)       yüzeye yapışık ince boru (panel derzi, cam çerçevesi, ray)
 *   supur(egri, rFn, ...)          değişken yarıçaplı boru süpürmesi (egzoz, kızak, çapraz boru)
 *   nacaProfil(m, p, t, n)         NACA 4 haneli profil (kapalı döngü, kosinüs aralıklı)
 *   kanatLoft(istasyonlar, ...)    profil istasyonlarından kapalı kanat/pala yüzeyi
 *   cubukYerlestir(mesh, a, b)     birim boyda Y eksenli silindiri iki nokta arasına oturtur
 *   heliMalzemeleri()              boya, cam, fırçalanmış metal, kompozit, ekran… (MeshStandard/Physical)
 *
 * Eksen sözleşmesi: +X ileri, +Y sol, +Z yukarı, birim metre. Silindir/koni/torna
 * yalnız core/geometry-axis.mjs yardımcılarıyla kurulur (çıplak sınıf yasak).
 */
import * as THREE from 'three';

export const TAU = Math.PI * 2;

/* ── tohumlu üreteç (mulberry32) ─────────────────────────────────────── */
export function tohumlu(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* ── PCHIP: Fritsch–Carlson tekdüze kübik Hermite ─────────────────────
   Gövde profilinde Catmull-Rom AŞAR: burun ucunda yükseklik eğrisi kontrol
   noktalarının dışına taşar ve cam çizgisinde bir tümsek çıkar. PCHIP
   veri tekdüze olan aralıkta tekdüze kalır — profil kontrol noktalarının
   arasında kalır, ama yine C¹ süreklidir. */
export function pchip(xs, ys) {
  const n = xs.length;
  const h = [], d = [];
  for (let i = 0; i < n - 1; i++) { h.push(xs[i + 1] - xs[i]); d.push((ys[i + 1] - ys[i]) / h[i]); }
  const m = new Array(n).fill(0);
  m[0] = d[0]; m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) {
    if (d[i - 1] * d[i] <= 0) m[i] = 0;
    else {
      const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1];
      m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]);
    }
  }
  return (x) => {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    let i = 0;
    while (i < n - 2 && x > xs[i + 1]) i++;
    const t = (x - xs[i]) / h[i], t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
      + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1];
  };
}

/**
 * Süperelips gövde. İstasyon: { x, zt, zb, zc, w, nt, nb }
 *   zt/zb: tepe ve taban z'si, zc: en geniş yerin z'si, w: yarı genişlik,
 *   nt/nb: üst/alt yarının üssü (2 = elips, 3 = köşeli kutu).
 * Her alan x boyunca PCHIP ile ara değerlenir.
 * Döner: { P(x, θ, hedef?), N(x, θ, hedef?), x0, x1, alan(x) }
 *   θ = 0 tepe, +π/2 sol yan (+Y), ±π taban, −π/2 sağ yan.
 */
export function superElipsGovde(ist) {
  const xs = ist.map(s => s.x);
  const alan = {};
  for (const k of ['zt', 'zb', 'zc', 'w', 'nt', 'nb']) alan[k] = pchip(xs, ist.map(s => s[k]));
  const kuv = (c, n) => Math.sign(c) * Math.pow(Math.abs(c), 2 / n);
  function P(x, th, hedef = new THREE.Vector3()) {
    const zt = alan.zt(x), zb = alan.zb(x), zc = alan.zc(x), w = alan.w(x);
    const c = Math.cos(th), s = Math.sin(th);
    const n = c >= 0 ? alan.nt(x) : alan.nb(x);
    const z = c >= 0 ? zc + (zt - zc) * kuv(c, n) : zc + (zc - zb) * kuv(c, n);
    return hedef.set(x, w * kuv(s, n), z);
  }
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c2 = new THREE.Vector3(), d2 = new THREE.Vector3();
  /* Dışa bakan birim normal: ∂P/∂x × ∂P/∂θ, işaret merkezden dışarı. */
  function N(x, th, hedef = new THREE.Vector3()) {
    const e = 1e-3;
    P(x + e, th, a); P(x - e, th, b); const tx = a.sub(b);
    P(x, th + e, c2); P(x, th - e, d2); const tt = c2.sub(d2);
    hedef.crossVectors(tx, tt);
    if (hedef.lengthSq() < 1e-14) hedef.set(Math.sign(x) || 1, 0, 0);
    const p = P(x, th, b);
    const dis = new THREE.Vector3(0, p.y, p.z - alan.zc(x));
    if (hedef.dot(dis) < 0) hedef.negate();
    return hedef.normalize();
  }
  return { P, N, x0: xs[0], x1: xs[xs.length - 1], alan };
}

const birlesikSirala = (dizi, eps = 1e-6) => {
  const s = [...dizi].sort((p, q) => p - q), out = [];
  for (const v of s) if (!out.length || v - out[out.length - 1] > eps) out.push(v);
  return out;
};

/**
 * Izgara loft, delikli. Delik: { x0, x1, t0, t1 } (θ radyan). Deliğin
 * kenarları ızgaraya EKLENİR, yani pencere kenarı bir üçgen kenarına oturur;
 * testereli delik yoktur.
 *   tAralik: [θa, θb] (varsayılan tam tur, kapalı); açık kabuk için daralt
 *   dx, dt: hedef ızgara adımı; ekX/ekT: zorla eklenecek çizgiler
 *   kaydir: normal boyunca öteleme (iç kaplama için negatif)
 *   kapak: { bas: bool, son: bool } uç kapakları (yelpaze)
 */
export function loftDelikli(Y, {
  x0 = Y.x0, x1 = Y.x1, dx = 0.06, dt = TAU / 96, delikler = [], tAralik = null,
  ekX = [], ekT = [], kaydir = 0, kapak = {}, uvOlcek = 1,
} = {}) {
  const kapali = !tAralik;
  const ta = tAralik ? tAralik[0] : -Math.PI, tb = tAralik ? tAralik[1] : Math.PI;
  const nX = Math.max(2, Math.ceil((x1 - x0) / dx));
  let xsL = Array.from({ length: nX + 1 }, (_, i) => x0 + (x1 - x0) * i / nX);
  const nT = Math.max(2, Math.ceil((tb - ta) / dt));
  let tsL = Array.from({ length: nT + 1 }, (_, i) => ta + (tb - ta) * i / nT);
  for (const h of delikler) { xsL.push(h.x0, h.x1); tsL.push(h.t0, h.t1); }
  xsL.push(...ekX); tsL.push(...ekT);
  xsL = birlesikSirala(xsL.filter(x => x >= x0 - 1e-9 && x <= x1 + 1e-9));
  tsL = birlesikSirala(tsL.filter(t => t >= ta - 1e-9 && t <= tb + 1e-9));
  if (kapali && Math.abs(tsL[tsL.length - 1] - tsL[0] - TAU) < 1e-6) tsL.pop();   // dikiş: son sütun ilkine bağlanır
  const nx = xsL.length, nt = tsL.length;
  const poz = new Float32Array(nx * nt * 3), uv = new Float32Array(nx * nt * 2);
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  for (let i = 0; i < nx; i++) for (let j = 0; j < nt; j++) {
    Y.P(xsL[i], tsL[j], p);
    if (kaydir) { Y.N(xsL[i], tsL[j], n); p.addScaledVector(n, kaydir); }
    const k = i * nt + j;
    poz[k * 3] = p.x; poz[k * 3 + 1] = p.y; poz[k * 3 + 2] = p.z;
    uv[k * 2] = xsL[i] * uvOlcek; uv[k * 2 + 1] = tsL[j] * 0.8 * uvOlcek;
  }
  const idx = [];
  const delikte = (xm, tm) => delikler.some(h => xm > h.x0 && xm < h.x1 && tm > h.t0 && tm < h.t1);
  const sutun = kapali ? nt : nt - 1;
  for (let i = 0; i < nx - 1; i++) for (let j = 0; j < sutun; j++) {
    const j2 = (j + 1) % nt;
    const tm = kapali && j2 === 0 ? (tsL[j] + tsL[0] + TAU) / 2 : (tsL[j] + tsL[j2]) / 2;
    const tmN = tm > Math.PI ? tm - TAU : tm;
    if (delikte((xsL[i] + xsL[i + 1]) / 2, tmN)) continue;
    const a = i * nt + j, b = i * nt + j2, c = (i + 1) * nt + j2, d = (i + 1) * nt + j;
    idx.push(a, d, c, a, c, b);
  }
  let geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(poz, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  /* Sarım yönü ÖLÇÜLÜR: normal merkezden dışa bakmalı. Bakmıyorsa çevir. */
  const nA = geo.attributes.normal;
  let isaret = 0;
  for (let k = 0; k < nx * nt; k += Math.max(1, Math.floor(nx * nt / 50))) {
    const i = Math.floor(k / nt), j = k % nt;
    Y.N(xsL[i], tsL[j], n);
    isaret += n.x * nA.getX(k) + n.y * nA.getY(k) + n.z * nA.getZ(k);
  }
  if (isaret < 0) {
    for (let q = 0; q < idx.length; q += 3) { const t = idx[q + 1]; idx[q + 1] = idx[q + 2]; idx[q + 2] = t; }
    geo.setIndex(idx); geo.computeVertexNormals();
  }
  if (kapak.bas || kapak.son) {
    const parca = [geo];
    for (const [uc, i] of [[kapak.bas, 0], [kapak.son, nx - 1]]) {
      if (!uc) continue;
      const pts = []; for (let j = 0; j < nt; j++) pts.push(new THREE.Vector3(poz[(i * nt + j) * 3], poz[(i * nt + j) * 3 + 1], poz[(i * nt + j) * 3 + 2]));
      parca.push(yelpaze(pts, i === 0 ? -1 : 1));
    }
    geo = birlestirGeo(parca);
  }
  return geo;
}

/** Halka noktalarından düz kapak; yon: normalin X işareti. */
export function yelpaze(pts, yon = 1) {
  const m = pts.reduce((s, q) => s.add(q), new THREE.Vector3()).multiplyScalar(1 / pts.length);
  const poz = [m.x, m.y, m.z], idx = [];
  for (const q of pts) poz.push(q.x, q.y, q.z);
  for (let j = 0; j < pts.length; j++) {
    const a = 1 + j, b = 1 + (j + 1) % pts.length;
    if (yon > 0) idx.push(0, a, b); else idx.push(0, b, a);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(new Array(poz.length / 3 * 2).fill(0), 2));
  g.setIndex(idx); g.computeVertexNormals();
  /* yön ölçülür: ortalama normal X yönüyle aynı işarette olmalı */
  const nr = g.attributes.normal; let sx = 0; for (let i = 0; i < nr.count; i++) sx += nr.getX(i);
  if (Math.sign(sx) !== Math.sign(yon) && Math.abs(sx) > 1e-6) {
    for (let q = 0; q < idx.length; q += 3) { const t = idx[q + 1]; idx[q + 1] = idx[q + 2]; idx[q + 2] = t; }
    g.setIndex(idx); g.computeVertexNormals();
  }
  return g;
}

/** Aynı öznitelik kümesini taşıyan indeksli geometrileri tek geometride birleştirir. */
export function birlestirGeo(liste) {
  const poz = [], nor = [], uv = [], idx = [];
  let ofs = 0;
  for (const g0 of liste) {
    const g = g0.index ? g0 : g0.toNonIndexed();
    const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      poz.push(p.getX(i), p.getY(i), p.getZ(i));
      if (n) nor.push(n.getX(i), n.getY(i), n.getZ(i)); else nor.push(0, 0, 1);
      if (u) uv.push(u.getX(i), u.getY(i)); else uv.push(0, 0);
    }
    if (g.index) for (let i = 0; i < g.index.count; i++) idx.push(g.index.getX(i) + ofs);
    else for (let i = 0; i < p.count; i++) idx.push(i + ofs);
    ofs += p.count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
  out.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  out.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  out.setIndex(idx);
  return out;
}

/** Yüzey yaması: [x0,x1]×[t0,t1], normal boyunca `kaydir` kadar dışarıda. */
export function yama(Y, { x0, x1, t0, t1, kaydir = 0.002, nx = 18, nt = 18, uvMetre = false }) {
  const poz = [], uv = [], idx = [];
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= nt; j++) {
    const x = x0 + (x1 - x0) * i / nx, t = t0 + (t1 - t0) * j / nt;
    Y.P(x, t, p); Y.N(x, t, n); p.addScaledVector(n, kaydir);
    poz.push(p.x, p.y, p.z);
    uv.push(uvMetre ? x : i / nx, uvMetre ? t * Y.alan.w(x) : j / nt);
  }
  for (let i = 0; i < nx; i++) for (let j = 0; j < nt; j++) {
    const a = i * (nt + 1) + j, b = a + 1, c = a + nt + 2, d = a + nt + 1;
    idx.push(a, d, c, a, c, b);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  /* dışa baksın */
  const nr = g.attributes.normal, k = Math.floor(nr.count / 2);
  Y.N((x0 + x1) / 2, (t0 + t1) / 2, n);
  if (n.x * nr.getX(k) + n.y * nr.getY(k) + n.z * nr.getZ(k) < 0) {
    for (let q = 0; q < idx.length; q += 3) { const t = idx[q + 1]; idx[q + 1] = idx[q + 2]; idx[q + 2] = t; }
    g.setIndex(idx); g.computeVertexNormals();
  }
  return g;
}

/**
 * Yüzeye yapışık ince boru. yol: [[x, θ], ...] (parametre uzayında köşeler);
 * kenarlar yoğun örneklenir, köşe yarıçapı `kose` (parametre birimi, x için m)
 * ile yuvarlanır. kapali: dikdörtgen çerçeve için true.
 */
export function yuzeyCizgisi(Y, yol, { r = 0.004, kaydir = 0.003, kapali = false, adim = 0.03, radyal = 6 } = {}) {
  const pts = [];
  const p = new THREE.Vector3(), n = new THREE.Vector3();
  const L = yol.length;
  const kenarSay = kapali ? L : L - 1;
  for (let k = 0; k < kenarSay; k++) {
    const [xa, ta] = yol[k], [xb, tb] = yol[(k + 1) % L];
    const pa = Y.P(xa, ta, new THREE.Vector3()), pb = Y.P(xb, tb, new THREE.Vector3());
    const m = Math.max(2, Math.ceil(pa.distanceTo(pb) / adim));
    for (let i = 0; i < m; i++) {
      const s = i / m, x = xa + (xb - xa) * s, t = ta + (tb - ta) * s;
      Y.P(x, t, p); Y.N(x, t, n);
      pts.push(p.clone().addScaledVector(n, kaydir));
    }
  }
  if (!kapali) {
    const [x, t] = yol[L - 1]; Y.P(x, t, p); Y.N(x, t, n); pts.push(p.clone().addScaledVector(n, kaydir));
  }
  const egri = new THREE.CatmullRomCurve3(pts, kapali, 'centripetal', 0.5);
  return new THREE.TubeGeometry(egri, Math.max(8, pts.length * 2), r, radyal, kapali);
}
/** Dikdörtgen çerçeve yolu (parametre uzayında). */
export const dikdortgenYol = (x0, x1, t0, t1) => [[x0, t0], [x1, t0], [x1, t1], [x0, t1]];

/**
 * Değişken yarıçaplı süpürme. egri: THREE.Curve (3B), rFn(u) yarıçap (u 0..1),
 * elips: [ky, kz] kesit oranları (yerel normal/binormal). kapak: uçları kapat.
 */
export function supur(egri, rFn, { seg = 48, radyal = 16, kapak = false, elips = [1, 1] } = {}) {
  const fr = egri.computeFrenetFrames(seg, false);
  const poz = [], uv = [], idx = [];
  const p = new THREE.Vector3();
  for (let i = 0; i <= seg; i++) {
    const u = i / seg; egri.getPointAt(u, p);
    const r = typeof rFn === 'function' ? rFn(u) : rFn;
    const N = fr.normals[i], B = fr.binormals[i];
    for (let j = 0; j <= radyal; j++) {
      const a = j / radyal * TAU, c = Math.cos(a) * r * elips[0], s = Math.sin(a) * r * elips[1];
      poz.push(p.x + N.x * c + B.x * s, p.y + N.y * c + B.y * s, p.z + N.z * c + B.z * s);
      uv.push(u * egri.getLength(), j / radyal);
    }
  }
  for (let i = 0; i < seg; i++) for (let j = 0; j < radyal; j++) {
    const a = i * (radyal + 1) + j, b = a + 1, c = a + radyal + 2, d = a + radyal + 1;
    idx.push(a, b, c, a, c, d);
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  /* dışa: ilk halkanın ilk köşesinin normali, merkezden o köşeye giden vektörle aynı yönde */
  egri.getPointAt(0, p);
  const n0 = new THREE.Vector3().fromBufferAttribute(g.attributes.normal, radyal + 1 + 1);
  const v0 = new THREE.Vector3().fromBufferAttribute(g.attributes.position, radyal + 1 + 1);
  egri.getPointAt(1 / seg, p);
  if (n0.dot(v0.sub(p)) < 0) {
    for (let q = 0; q < idx.length; q += 3) { const t = idx[q + 1]; idx[q + 1] = idx[q + 2]; idx[q + 2] = t; }
    g.setIndex(idx); g.computeVertexNormals();
  }
  if (kapak) {
    const halka = (i) => { const out = []; for (let j = 0; j < radyal; j++) { const k = (i * (radyal + 1) + j) * 3; out.push(new THREE.Vector3(poz[k], poz[k + 1], poz[k + 2])); } return out; };
    const t0 = egri.getTangentAt(0), t1 = egri.getTangentAt(1);
    const k0 = yelpazeYonlu(halka(0), t0.clone().negate()), k1 = yelpazeYonlu(halka(seg), t1);
    g = birlestirGeo([g, k0, k1]);
  }
  return g;
}
/** Halka kapağı, normali verilen yöne bakacak şekilde. */
export function yelpazeYonlu(pts, yon) {
  const g = yelpaze(pts, 1);
  const nr = g.attributes.normal;
  const n = new THREE.Vector3().fromBufferAttribute(nr, 0);
  if (n.dot(yon) < 0) {
    const idx = Array.from(g.index.array);
    for (let q = 0; q < idx.length; q += 3) { const t = idx[q + 1]; idx[q + 1] = idx[q + 2]; idx[q + 2] = t; }
    g.setIndex(idx); g.computeVertexNormals();
  }
  return g;
}

/**
 * NACA 4 haneli profil. m: kamburluk (veterin oranı), p: kamburluk konumu,
 * t: kalınlık oranı, n: yüzey başına nokta. Döner: [[s, z], ...] — s = 0 hücum
 * kenarı, 1 firar kenarı; sıra: firar (üst) → hücum → firar (alt), 2n−1 nokta.
 * Firar kenarı kapalı (−0,1036 katsayısı): kapalı loft için.
 */
export function nacaProfil(m = 0.02, p = 0.4, t = 0.12, n = 28) {
  const yt = (x) => 5 * t * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4);
  const yc = (x) => (m === 0 ? 0 : x < p ? m / (p * p) * (2 * p * x - x * x) : m / ((1 - p) ** 2) * ((1 - 2 * p) + 2 * p * x - x * x));
  const dyc = (x) => (m === 0 ? 0 : x < p ? 2 * m / (p * p) * (p - x) : 2 * m / ((1 - p) ** 2) * (p - x));
  const ust = [], alt = [];
  for (let i = 0; i < n; i++) {
    const b = Math.PI * i / (n - 1), x = 0.5 * (1 - Math.cos(b));
    const th = Math.atan(dyc(x)), y = yt(x), c = yc(x);
    ust.push([x - y * Math.sin(th), c + y * Math.cos(th)]);
    alt.push([x + y * Math.sin(th), c - y * Math.cos(th)]);
  }
  return [...ust.reverse(), ...alt.slice(1)];
}

/**
 * Kanat/pala loft. istasyonlar: [{ r, veter, burulma (rad), profil: [[s,z]...],
 * ileri (veter yönünde kaydırma, m), yukari (m) }]. Açıklık +X, hücum kenarı +Y,
 * kalınlık +Z. Yunuslama ekseni veterin %25'inde. Uçlar yelpazeyle kapatılır.
 */
export function kanatLoft(istasyonlar, { eksenOran = 0.25, kapakBas = true, kapakSon = true } = {}) {
  const nP = istasyonlar[0].profil.length;
  const poz = [], uv = [], idx = [];
  istasyonlar.forEach((s, i) => {
    const cb = Math.cos(s.burulma || 0), sb = Math.sin(s.burulma || 0);
    s.profil.forEach(([u, z], j) => {
      const y0 = (eksenOran - u) * s.veter, z0 = z * s.veter;
      const y = y0 * cb - z0 * sb + (s.ileri || 0), zz = y0 * sb + z0 * cb + (s.yukari || 0);
      poz.push(s.r, y, zz);
      uv.push(s.r, j / (nP - 1));
    });
  });
  const nS = istasyonlar.length;
  for (let i = 0; i < nS - 1; i++) for (let j = 0; j < nP - 1; j++) {
    const a = i * nP + j, b = a + 1, c = a + nP + 1, d = a + nP;
    idx.push(a, b, c, a, c, d);
  }
  let g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); g.computeVertexNormals();
  /* ölç: profilin üst yüzünün ortasındaki normal +Z'ye bakmalı */
  const orta = Math.floor(nS / 2) * nP + Math.floor(nP / 4);
  if (g.attributes.normal.getZ(orta) < 0) {
    for (let q = 0; q < idx.length; q += 3) { const t = idx[q + 1]; idx[q + 1] = idx[q + 2]; idx[q + 2] = t; }
    g.setIndex(idx); g.computeVertexNormals();
  }
  const parca = [g];
  const halka = (i) => { const out = []; for (let j = 0; j < nP - 1; j++) { const k = (i * nP + j) * 3; out.push(new THREE.Vector3(poz[k], poz[k + 1], poz[k + 2])); } return out; };
  if (kapakBas) parca.push(yelpazeYonlu(halka(0), new THREE.Vector3(-1, 0, 0)));
  if (kapakSon) parca.push(yelpazeYonlu(halka(nS - 1), new THREE.Vector3(1, 0, 0)));
  return parca.length > 1 ? birlestirGeo(parca) : g;
}

/** Birim yükseklikte (h = 1) Y eksenli silindiri a→b arasına yerleştirir. */
const _Y = new THREE.Vector3(0, 1, 0), _d = new THREE.Vector3();
export function cubukYerlestir(mesh, a, b) {
  _d.subVectors(b, a);
  const L = _d.length();
  mesh.position.addVectors(a, b).multiplyScalar(0.5);
  if (L > 1e-9) mesh.quaternion.setFromUnitVectors(_Y, _d.multiplyScalar(1 / L));
  mesh.scale.set(1, Math.max(L, 1e-6), 1);
  return mesh;
}

/* ── DOKULAR (DataTexture: DOM gerektirmez) ─────────────────────────── */
function veriDokusu(w, h, f, { srgb = false, tekrar = [1, 1] } = {}) {
  const d = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const [r, g, b, a = 255] = f(x, y);
    const k = (y * w + x) * 4;
    d[k] = r; d[k + 1] = g; d[k + 2] = b; d[k + 3] = a;
  }
  const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(tekrar[0], tekrar[1]);
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/** Fırça izi pürüzlülüğü: u boyunca uzun çizgiler (G kanalı = pürüzlülük). */
function fircaDokusu(seed = 7) {
  const rnd = tohumlu(seed), W = 256, H = 256;
  const satir = Array.from({ length: H }, () => rnd());
  const yumusak = satir.map((_, i) => (satir[i] * 0.5 + satir[(i + 1) % H] * 0.25 + satir[(i + H - 1) % H] * 0.25));
  return veriDokusu(W, H, (x, y) => {
    const v = 150 + (yumusak[y] - 0.5) * 70 + (rnd() - 0.5) * 18;
    const c = Math.max(0, Math.min(255, v));
    return [c, c, c];
  }, { tekrar: [3, 3] });
}

/** Boya pürüzlülüğü: çok hafif turuncu kabuk dalgası (boyalı kompozit). */
function boyaDokusu(seed = 21) {
  const rnd = tohumlu(seed), W = 128, H = 128;
  const iz = new Float32Array(W * H).map(() => rnd());
  return veriDokusu(W, H, (x, y) => {
    let s = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) s += iz[((y + dy + H) % H) * W + (x + dx + W) % W];
    const v = 255 * (0.5 + (s / 9 - 0.5) * 0.35);
    return [v, v, v];
  }, { tekrar: [1.2, 1.2] });
}

/** Tel elek: kare ızgara, alfa = tel. */
function elekDokusu() {
  const W = 32;
  return veriDokusu(W, W, (x, y) => {
    const tel = (x % 8 < 2) || (y % 8 < 2);
    return [210, 212, 215, tel ? 255 : 0];
  }, { tekrar: [10, 10] });
}

/** Gösterge ekranı (birincil uçuş ekranı): yapay ufuk + şerit + bölmeler — koyu, ölçülü. */
function pfdDokusu() {
  const W = 192, H = 160;
  return veriDokusu(W, H, (x, y) => {
    const yy = H - 1 - y;                                  // doku v'si yukarı
    const kenar = x < 4 || x > W - 5 || yy < 4 || yy > H - 5;
    if (kenar) return [10, 12, 15];
    const solSerit = x < 36, sagSerit = x > W - 37;
    if (solSerit || sagSerit) {
      const tik = (yy % 14) < 1 && ((solSerit && x > 26) || (sagSerit && x < W - 27));
      return tik ? [170, 178, 190] : [22, 25, 31];
    }
    const ufuk = H * 0.52 + (x - W / 2) * 0.08;
    const gok = yy < ufuk;
    const merdiven = Math.abs(x - W / 2) < 16 && Math.abs(((yy - ufuk) % 18 + 18) % 18) < 1;
    if (Math.abs(yy - ufuk) < 1.2 || merdiven) return [225, 228, 232];
    const sembol = Math.abs(yy - H * 0.52) < 1.5 && Math.abs(x - W / 2) > 10 && Math.abs(x - W / 2) < 30;
    if (sembol) return [216, 179, 106];
    return gok ? [40, 82, 142] : [104, 72, 44];
  }, { srgb: true });
}
/** Çok işlevli ekran: koyu zemin, hareketli harita çizgileri (ince, soğuk). */
function mfdDokusu(seed = 5) {
  const W = 192, H = 160, rnd = tohumlu(seed);
  const yollar = Array.from({ length: 6 }, () => ({ a: rnd() * 2 - 1, b: rnd() * H, c: 0.004 * (rnd() - 0.5) }));
  return veriDokusu(W, H, (x, y) => {
    if (x < 4 || x > W - 5 || y < 4 || y > H - 5) return [10, 12, 15];
    if (y > H - 22) return (x % 32 < 30) ? [26, 30, 37] : [12, 14, 18];
    for (const r of yollar) if (Math.abs(y - (r.a * x + r.b + r.c * x * x)) < 0.9) return [88, 150, 160];
    const halka = Math.abs(Math.hypot(x - W / 2, y - H * 0.42) - 46) < 0.8;
    if (halka) return [150, 158, 170];
    if (Math.hypot(x - W / 2, y - H * 0.42) < 3) return [216, 179, 106];
    return [14, 20, 26];
  }, { srgb: true });
}

/**
 * Malzeme takımı. Boya: koyu antrasit metalik + tek ton şampanya şerit;
 * metal parçalar fırçalanmış, palalar mat kompozit, cam koyu renkli.
 * Döner nesne `dispose()` taşır (dokular paylaşılır).
 */
export function heliMalzemeleri() {
  const firca = fircaDokusu(), boyaPuruz = boyaDokusu(), elek = elekDokusu();
  const pfd = pfdDokusu(), mfd = mfdDokusu();
  const P = (o) => new THREE.MeshPhysicalMaterial(o);
  const S = (o) => new THREE.MeshStandardMaterial(o);
  const M = {
    boya: P({ color: 0x3b4149, metalness: 0.22, roughness: 0.44, roughnessMap: boyaPuruz, clearcoat: 0.75, clearcoatRoughness: 0.16, name: 'boya' }),
    boyaAcik: P({ color: 0x4b525b, metalness: 0.28, roughness: 0.5, roughnessMap: boyaPuruz, clearcoat: 0.6, clearcoatRoughness: 0.2, name: 'boya-acik' }),
    serit: P({ color: 0xc8a463, metalness: 0.55, roughness: 0.36, clearcoat: 0.7, clearcoatRoughness: 0.14, name: 'serit' }),
    cam: P({ color: 0x1c3a40, metalness: 0.0, roughness: 0.04, transparent: true, opacity: 0.4, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.6, depthWrite: false, side: THREE.DoubleSide, name: 'cam' }),
    cerceve: S({ color: 0x131518, metalness: 0.2, roughness: 0.55, name: 'cerceve' }),
    oluk: S({ color: 0x0d0e10, metalness: 0.0, roughness: 0.7, name: 'oluk' }),
    conta: S({ color: 0x0b0c0d, metalness: 0.0, roughness: 0.86, name: 'conta' }),
    metal: P({ color: 0x9aa0a8, metalness: 1, roughness: 0.4, roughnessMap: firca, envMapIntensity: 0.8, name: 'metal' }),
    dokum: P({ color: 0x5b6167, metalness: 0.55, roughness: 0.52, roughnessMap: boyaPuruz, clearcoat: 0.2, clearcoatRoughness: 0.5, name: 'dokum' }),
    metalKoyu: P({ color: 0x6d737b, metalness: 1, roughness: 0.42, roughnessMap: firca, name: 'metal-koyu' }),
    celik: P({ color: 0x8e9399, metalness: 1, roughness: 0.28, name: 'celik' }),
    sicak: P({ color: 0x8a7562, metalness: 1, roughness: 0.5, roughnessMap: firca, name: 'sicak' }),
    bronz: P({ color: 0xa4835a, metalness: 1, roughness: 0.38, name: 'bronz' }),
    kompozit: S({ color: 0x272a2f, metalness: 0.0, roughness: 0.82, name: 'kompozit' }),
    ucKapak: S({ color: 0xc3c7cc, metalness: 0.1, roughness: 0.5, name: 'uc-kapak' }),
    erozyon: P({ color: 0xd6d8da, metalness: 1, roughness: 0.2, name: 'erozyon' }),
    hidrolik: P({ color: 0xd9dde2, metalness: 1, roughness: 0.12, name: 'hidrolik' }),
    ic: S({ color: 0x24272b, metalness: 0.0, roughness: 0.92, side: THREE.BackSide, name: 'ic-kaplama' }),
    doseme: S({ color: 0x2a2d31, metalness: 0.0, roughness: 0.88, name: 'doseme' }),
    koltuk: S({ color: 0x5c5046, metalness: 0.0, roughness: 0.62, name: 'koltuk' }),
    kemer: S({ color: 0x5b5f66, metalness: 0.0, roughness: 0.8, name: 'kemer' }),
    panel: S({ color: 0x141619, metalness: 0.15, roughness: 0.6, name: 'panel' }),
    pfd: S({ color: 0x000000, emissive: 0xffffff, emissiveMap: pfd, emissiveIntensity: 0.9, roughness: 0.18, name: 'ekran-pfd' }),
    mfd: S({ color: 0x000000, emissive: 0xffffff, emissiveMap: mfd, emissiveIntensity: 0.9, roughness: 0.18, name: 'ekran-mfd' }),
    elek: S({ color: 0x5a6068, metalness: 0.85, roughness: 0.5, alphaMap: elek, alphaTest: 0.5, transparent: false, side: THREE.DoubleSide, name: 'elek' }),
    kirmizi: S({ color: 0x3a0806, emissive: 0xff2a18, emissiveIntensity: 1.4, roughness: 0.2, name: 'isik-kirmizi' }),
    yesil: S({ color: 0x06300f, emissive: 0x22ff66, emissiveIntensity: 1.2, roughness: 0.2, name: 'isik-yesil' }),
    beyaz: S({ color: 0x404040, emissive: 0xfff4e0, emissiveIntensity: 1.0, roughness: 0.2, name: 'isik-beyaz' }),
    lens: P({ color: 0xdfe6ee, metalness: 0, roughness: 0.05, transmission: 0, transparent: true, opacity: 0.6, clearcoat: 1, name: 'lens' }),
    kablo: S({ color: 0x1b1c1e, metalness: 0.0, roughness: 0.7, name: 'kablo' }),
    yakit: P({ color: 0x9c8f73, metalness: 1, roughness: 0.4, name: 'yakit-hatti' }),
  };
  M.dispose = () => { for (const t of [firca, boyaPuruz, elek, pfd, mfd]) t.dispose(); for (const m of Object.values(M)) m?.dispose?.(); };
  return M;
}
