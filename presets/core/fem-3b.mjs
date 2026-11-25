/* FEM 3B — doğrusal elastik katı çözücü ve gerilme tensörü araçları (three'siz, DOM'suz).
 *
 *   eleman : HEX8 + Wilson–Taylor uyumsuz kipleri (9 iç serbestlik, statik yoğuşturma) — QM6'nın
 *            3B karşılığı: eğilmede kilitlenmez; uyumsuz kip türevleri eleman merkezindeki
 *            Jakobiyenle değerlendirilir (Taylor değişikliği) → çarpık ağda da yama testini geçer
 *   çözüm  : 3×3 bloklu seyrek matris, SSOR önkoşullu eşlenik gradyan (göreli artık 1e-10)
 *   yük    : yüz çekmesi (dörtgen yüzde 2×2 Gauss, tutarlı düğüm kuvveti), düğüm kuvveti
 *   gerilme: 8 Gauss noktasında tam tensör [σxx, σyy, σzz, τxy, τyz, τzx] (iç kipler geri kazanılarak),
 *            köşelere dışkestirim, düğümde ortalama
 *   tensör : asal gerilmeler ve yönleri (3×3 Jacobi), von Mises, Tresca, en büyük kayma, döndürme,
 *            bir düzlemdeki çekme vektörü (σn, τn) — Mohr dairesi noktası
 *
 * Birimler SI. Doğrulama: scripts/validate-fem.mjs "3B katı" bölümü (yama testi, konsol sehimi ve
 * eğilme gerilmesi, Lamé kalın silindir, delikli levha Kt, denge). */

import { BantMatris, rcmNumara } from './fem-cekirdek.mjs';

/* ── malzeme matrisi (izotrop), Voigt sırası xx yy zz xy yz zx (mühendislik kayma gerinimi) ── */
export function D3(E, nu) {
  const c = E / ((1 + nu) * (1 - 2 * nu)), a = c * (1 - nu), b = c * nu, g = E / (2 * (1 + nu));
  return [[a, b, b, 0, 0, 0], [b, a, b, 0, 0, 0], [b, b, a, 0, 0, 0], [0, 0, 0, g, 0, 0], [0, 0, 0, 0, g, 0], [0, 0, 0, 0, 0, g]];
}

const G = 1 / Math.sqrt(3);
const KOSE = [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]];
const GAUSS = KOSE.map(k => k.map(v => v * G));

/** 3×3: determinant ve ters */
function det3(J) { return J[0] * (J[4] * J[8] - J[5] * J[7]) - J[1] * (J[3] * J[8] - J[5] * J[6]) + J[2] * (J[3] * J[7] - J[4] * J[6]); }
function ters3(J) {
  const d = det3(J);
  return [(J[4] * J[8] - J[5] * J[7]) / d, (J[2] * J[7] - J[1] * J[8]) / d, (J[1] * J[5] - J[2] * J[4]) / d,
    (J[5] * J[6] - J[3] * J[8]) / d, (J[0] * J[8] - J[2] * J[6]) / d, (J[2] * J[3] - J[0] * J[5]) / d,
    (J[3] * J[7] - J[4] * J[6]) / d, (J[1] * J[6] - J[0] * J[7]) / d, (J[0] * J[4] - J[1] * J[3]) / d];
}
/** genel kare matris tersi (Gauss–Jordan, kısmi pivot) — 9×9 iç blok için */
function tersN(A0) {
  const n = A0.length, A = A0.map((r, i) => [...r, ...Array.from({ length: n }, (_, j) => (i === j ? 1 : 0))]);
  for (let c = 0; c < n; c++) {
    let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    [A[c], A[p]] = [A[p], A[c]];
    const v = A[c][c]; for (let j = 0; j < 2 * n; j++) A[c][j] /= v;
    for (let r = 0; r < n; r++) if (r !== c) { const f = A[r][c]; if (f) for (let j = 0; j < 2 * n; j++) A[r][j] -= f * A[c][j]; }
  }
  return A.map(r => r.slice(n));
}

/** dN/dξ (8 düğüm × 3) bir (ξ, η, ζ) noktasında */
function dNdXi(xi, eta, zeta) {
  return KOSE.map(([a, b, c]) => [a * (1 + b * eta) * (1 + c * zeta) / 8, b * (1 + a * xi) * (1 + c * zeta) / 8, c * (1 + a * xi) * (1 + b * eta) / 8]);
}
/** J (satır: ∂x/∂ξ, ∂y/∂ξ, ∂z/∂ξ …) düz dizi olarak: J[3i + j] = ∂x_j / ∂ξ_i */
function jakobiyen(xe, dN) {
  const J = new Array(9).fill(0);
  for (let a = 0; a < 8; a++) for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) J[3 * i + j] += dN[a][i] * xe[3 * a + j];
  return J;
}
/** fiziksel türev: g = J⁻¹ · (dN/dξ) */
const fizik = (Ji, d) => [Ji[0] * d[0] + Ji[1] * d[1] + Ji[2] * d[2], Ji[3] * d[0] + Ji[4] * d[1] + Ji[5] * d[2], Ji[6] * d[0] + Ji[7] * d[1] + Ji[8] * d[2]];

/** B satırları: bir düğümün/kipin fiziksel türevinden 6×3 blok */
function bBlok(B, sutun, [gx, gy, gz]) {
  B[0][sutun] = gx; B[1][sutun + 1] = gy; B[2][sutun + 2] = gz;
  B[3][sutun] = gy; B[3][sutun + 1] = gx;
  B[4][sutun + 1] = gz; B[4][sutun + 2] = gy;
  B[5][sutun] = gz; B[5][sutun + 2] = gx;
}

/**
 * HEX8 + uyumsuz kipler, izotrop malzeme (λ, μ). xe: 24 koordinat.
 * Dönen: Kc (24×24 yoğuşmuş, düz Float64Array, satır a: Kc[24a + b]), KiiInvKic (9×24 düz),
 * grad (8 Gauss × 11 fonksiyon × 3: 8 düğüm + 3 uyumsuz kip, fiziksel türev), V (hacim).
 * Blok formülü (B matrisi kurulmadan): K_ab(i,j) = λ g_a,i g_b,j + μ g_a,j g_b,i + μ δ_ij (g_a·g_b).
 */
export function hex8i(xe, lam, mu) {
  const J0i = ters3(jakobiyen(xe, dNdXi(0, 0, 0))), d0 = det3(jakobiyen(xe, dNdXi(0, 0, 0)));
  const K = new Float64Array(33 * 33), grad = new Float64Array(8 * 33), detJ = new Float64Array(8);
  let V = 0;
  const g = new Float64Array(33);
  for (let q = 0; q < 8; q++) {
    const [xi, eta, zeta] = GAUSS[q];
    const dN = dNdXi(xi, eta, zeta), J = jakobiyen(xe, dN), dJ = det3(J), Ji = ters3(J);
    if (!(dJ > 0)) throw new Error('fem-3b: eleman ters dönmüş (det J ≤ 0)');
    for (let a = 0; a < 8; a++) { const v = fizik(Ji, dN[a]); g[3 * a] = v[0]; g[3 * a + 1] = v[1]; g[3 * a + 2] = v[2]; }
    /* uyumsuz kipler 1−ξ², 1−η², 1−ζ²: türevleri merkez Jakobiyeniyle, det oranıyla ölçekli (Taylor) */
    const dP = [[-2 * xi, 0, 0], [0, -2 * eta, 0], [0, 0, -2 * zeta]];
    for (let m = 0; m < 3; m++) { const v = fizik(J0i, dP[m]); const o = 3 * (8 + m); g[o] = v[0] * d0 / dJ; g[o + 1] = v[1] * d0 / dJ; g[o + 2] = v[2] * d0 / dJ; }
    grad.set(g, 33 * q);
    V += dJ; detJ[q] = dJ;
    const lw = lam * dJ, mw = mu * dJ;
    for (let a = 0; a < 11; a++) {
      const ax = g[3 * a], ay = g[3 * a + 1], az = g[3 * a + 2];
      for (let b = 0; b < 11; b++) {
        const bx = g[3 * b], by = g[3 * b + 1], bz = g[3 * b + 2], ab = mw * (ax * bx + ay * by + az * bz);
        const r0 = 99 * a + 3 * b;           // satır 3a, sütun 3b (33 genişlik)
        K[r0] += lw * ax * bx + mw * ax * bx + ab; K[r0 + 1] += lw * ax * by + mw * ay * bx; K[r0 + 2] += lw * ax * bz + mw * az * bx;
        K[r0 + 33] += lw * ay * bx + mw * ax * by; K[r0 + 34] += lw * ay * by + mw * ay * by + ab; K[r0 + 35] += lw * ay * bz + mw * az * by;
        K[r0 + 66] += lw * az * bx + mw * ax * bz; K[r0 + 67] += lw * az * by + mw * ay * bz; K[r0 + 68] += lw * az * bz + mw * az * bz + ab;
      }
    }
  }
  const Kii = Array.from({ length: 9 }, (_, i) => Array.from(K.subarray(33 * (24 + i) + 24, 33 * (24 + i) + 33)));
  const KiiInv = tersN(Kii);
  const KiiInvKic = new Float64Array(9 * 24);
  for (let r = 0; r < 9; r++) for (let k = 0; k < 9; k++) { const f = KiiInv[r][k]; if (!f) continue; const o = 33 * (24 + k); for (let c = 0; c < 24; c++) KiiInvKic[24 * r + c] += f * K[o + c]; }
  const Kc = new Float64Array(576);
  for (let i = 0; i < 24; i++) {
    for (let c = 0; c < 24; c++) Kc[24 * i + c] = K[33 * i + c];
    for (let k = 0; k < 9; k++) { const f = K[33 * i + 24 + k]; if (!f) continue; for (let c = 0; c < 24; c++) Kc[24 * i + c] -= f * KiiInvKic[24 * k + c]; }
  }
  return { Kc, KiiInvKic, grad, V, detJ };
}
/** Lamé sabitleri */
export const lame = (E, nu) => ({ lam: E * nu / ((1 + nu) * (1 - 2 * nu)), mu: E / (2 * (1 + nu)) });

/* ── sınır yüzleri: dış dörtgen yüzler + merkez + dışa normal + alan ── */
const HEX_YUZ = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]];
export function sinirYuzleri(h) {
  const { xyz, hex } = h, sayac = new Map(), liste = [];
  for (let e = 0; e < hex.length / 8; e++) for (const y of HEX_YUZ) {
    const d = y.map(i => hex[8 * e + i]), k = [...d].sort((p, q) => p - q).join(',');
    sayac.set(k, (sayac.get(k) ?? 0) + 1); liste.push({ d, k, e });
  }
  return liste.filter(y => sayac.get(y.k) === 1).map(({ d, e }) => {
    const P = i => [xyz[3 * d[i]], xyz[3 * d[i] + 1], xyz[3 * d[i] + 2]];
    const [a, b, c, q] = [0, 1, 2, 3].map(P), m = [0, 1, 2].map(j => (a[j] + b[j] + c[j] + q[j]) / 4);
    const u = [0, 1, 2].map(j => c[j] - a[j]), v = [0, 1, 2].map(j => q[j] - b[j]);
    const nn = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], L = Math.hypot(...nn);
    return { d, e, m, n: nn.map(x => x / L), A: L / 2 };
  });
}

/** Yüz çekmesi → tutarlı düğüm kuvvetleri: t(x, y, z, n) → [tx, ty, tz] (Pa), 2×2 Gauss, iki doğrusal. */
export function yuzYuku(xyz, yuzListesi, t) {
  const f = new Map();
  for (const { d, n } of yuzListesi) {
    const X = d.map(i => [xyz[3 * i], xyz[3 * i + 1], xyz[3 * i + 2]]);
    for (const [s, r] of [[-G, -G], [G, -G], [G, G], [-G, G]]) {
      const N = [(1 - s) * (1 - r) / 4, (1 + s) * (1 - r) / 4, (1 + s) * (1 + r) / 4, (1 - s) * (1 + r) / 4];
      const dS = [-(1 - r) / 4, (1 - r) / 4, (1 + r) / 4, -(1 + r) / 4], dR = [-(1 - s) / 4, -(1 + s) / 4, (1 + s) / 4, (1 - s) / 4];
      const p = [0, 1, 2].map(j => N.reduce((a, Ni, k) => a + Ni * X[k][j], 0));
      const e1 = [0, 1, 2].map(j => dS.reduce((a, v, k) => a + v * X[k][j], 0)), e2 = [0, 1, 2].map(j => dR.reduce((a, v, k) => a + v * X[k][j], 0));
      const jac = Math.hypot(e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]);
      const tv = t(p[0], p[1], p[2], n);
      for (let k = 0; k < 4; k++) {
        const o = f.get(d[k]) ?? [0, 0, 0];
        for (let j = 0; j < 3; j++) o[j] += N[k] * tv[j] * jac;
        f.set(d[k], o);
      }
    }
  }
  return f;
}

/**
 * Kaba uzay (iki düzeyli önkoşul için): düğümler kutu ızgarasıyla ~hedef kümeye ayrılır; her küme
 * 6 rijit cisim kipi taşır (3 öteleme, 3 dönme — dönme kümenin boyuyla ölçekli). Ac = ΦᵀAΦ yoğun
 * Cholesky; doğrusal bağımlı kip (tek sıra düğümlü küme, tümü sabit küme) köşegen düşüşüyle atılır.
 * uygula(t, z): z += Φ Ac⁻¹ Φᵀ t.
 */
function kabaUzay(xyz, nd, sabitDof, satir, sutun, A, hedef) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let n = 0; n < nd; n++) for (let j = 0; j < 3; j++) { const v = xyz[3 * n + j]; if (v < lo[j]) lo[j] = v; if (v > hi[j]) hi[j] = v; }
  const L = [0, 1, 2].map(j => Math.max(hi[j] - lo[j], 1e-12));
  const bolum = h => L.map(l => Math.max(1, Math.round(l / h)));
  /* kutu kenarı h: bölme sayısı çarpımı hedefe en yakın olacak şekilde (log ölçekte ikiye bölme) */
  let a = Math.min(...L) / 64, b = Math.max(...L);
  for (let k = 0; k < 60; k++) { const h = Math.sqrt(a * b), c = bolum(h); if (c[0] * c[1] * c[2] > hedef) a = h; else b = h; }
  const [nx, ny, nz] = bolum(b);
  const kutu = new Map(), kume = new Int32Array(nd);
  for (let n = 0; n < nd; n++) {
    const i = Math.min(nx - 1, Math.floor((xyz[3 * n] - lo[0]) / L[0] * nx)), j = Math.min(ny - 1, Math.floor((xyz[3 * n + 1] - lo[1]) / L[1] * ny)), k = Math.min(nz - 1, Math.floor((xyz[3 * n + 2] - lo[2]) / L[2] * nz));
    const anahtar = i + nx * (j + ny * k);
    if (!kutu.has(anahtar)) kutu.set(anahtar, kutu.size);
    kume[n] = kutu.get(anahtar);
  }
  const na = kutu.size, m = 6 * na;
  const mrk = new Float64Array(3 * na), adet = new Float64Array(na), boy = new Float64Array(na);
  for (let n = 0; n < nd; n++) { const c = kume[n]; adet[c]++; for (let j = 0; j < 3; j++) mrk[3 * c + j] += xyz[3 * n + j]; }
  for (let c = 0; c < na; c++) for (let j = 0; j < 3; j++) mrk[3 * c + j] /= adet[c];
  for (let n = 0; n < nd; n++) { const c = kume[n]; boy[c] = Math.max(boy[c], Math.hypot(xyz[3 * n] - mrk[3 * c], xyz[3 * n + 1] - mrk[3 * c + 1], xyz[3 * n + 2] - mrk[3 * c + 2])); }
  /* Φ: düğüm başına 3×6 (satır r = eksen, sütun p = kip); sabit serbestliğin satırı sıfır */
  const Phi = new Float64Array(18 * nd);
  for (let n = 0; n < nd; n++) {
    const c = kume[n], l = boy[c] || 1, dx = (xyz[3 * n] - mrk[3 * c]) / l, dy = (xyz[3 * n + 1] - mrk[3 * c + 1]) / l, dz = (xyz[3 * n + 2] - mrk[3 * c + 2]) / l;
    const satirlar = [[1, 0, 0, 0, dz, -dy], [0, 1, 0, -dz, 0, dx], [0, 0, 1, dy, -dx, 0]];
    for (let r = 0; r < 3; r++) if (!sabitDof[3 * n + r]) for (let p = 0; p < 6; p++) Phi[18 * n + 6 * r + p] = satirlar[r][p];
  }
  /* Ac = ΦᵀAΦ: her blok için Φ_iᵀ A_ij Φ_j */
  const Ac = new Float64Array(m * m), T = new Float64Array(18);
  for (let i = 0; i < nd; i++) {
    const ci = 6 * kume[i], pi = 18 * i;
    for (let k = satir[i]; k < satir[i + 1]; k++) {
      const j = sutun[k], cj = 6 * kume[j], pj = 18 * j, bk = 9 * k;
      for (let r = 0; r < 3; r++) for (let q = 0; q < 6; q++) T[6 * r + q] = A[bk + 3 * r] * Phi[pj + q] + A[bk + 3 * r + 1] * Phi[pj + 6 + q] + A[bk + 3 * r + 2] * Phi[pj + 12 + q];
      for (let p = 0; p < 6; p++) {
        const f0 = Phi[pi + p], f1 = Phi[pi + 6 + p], f2 = Phi[pi + 12 + p];
        if (!f0 && !f1 && !f2) continue;
        const o = (ci + p) * m + cj;
        for (let q = 0; q < 6; q++) Ac[o + q] += f0 * T[q] + f1 * T[6 + q] + f2 * T[12 + q];
      }
    }
  }
  /* yoğun Cholesky (alt üçgen, satır sırasıyla); düşen pivot → kip atılır */
  const atil = new Uint8Array(m), kos0 = new Float64Array(m);
  for (let k = 0; k < m; k++) kos0[k] = Ac[k * m + k];
  const olcek = Math.max(...kos0);
  for (let i = 0; i < m; i++) {
    for (let j = 0; j <= i; j++) {
      if (atil[j]) { Ac[i * m + j] = 0; continue; }
      let s = Ac[i * m + j];
      for (let k = 0; k < j; k++) s -= Ac[i * m + k] * Ac[j * m + k];
      if (i === j) {
        if (!(s > 1e-10 * Math.max(kos0[i], 1e-300)) || kos0[i] < 1e-14 * olcek) { atil[i] = 1; Ac[i * m + i] = 1; for (let k = 0; k < i; k++) Ac[i * m + k] = 0; }
        else Ac[i * m + i] = Math.sqrt(s);
      } else Ac[i * m + j] = s / Ac[j * m + j];
    }
  }
  const y = new Float64Array(m);
  function uygula(t, z) {
    y.fill(0);
    for (let n = 0; n < nd; n++) { const c = 6 * kume[n], o = 18 * n, t0 = t[3 * n], t1 = t[3 * n + 1], t2 = t[3 * n + 2]; for (let p = 0; p < 6; p++) y[c + p] += Phi[o + p] * t0 + Phi[o + 6 + p] * t1 + Phi[o + 12 + p] * t2; }
    for (let i = 0; i < m; i++) { if (atil[i]) { y[i] = 0; continue; } let s = y[i]; for (let k = 0; k < i; k++) s -= Ac[i * m + k] * y[k]; y[i] = s / Ac[i * m + i]; }
    for (let i = m - 1; i >= 0; i--) { if (atil[i]) { y[i] = 0; continue; } let s = y[i]; for (let k = i + 1; k < m; k++) s -= Ac[k * m + i] * y[k]; y[i] = s / Ac[i * m + i]; }
    for (let n = 0; n < nd; n++) { const c = 6 * kume[n], o = 18 * n; for (let r = 0; r < 3; r++) { let s = 0; for (let p = 0; p < 6; p++) s += Phi[o + 6 * r + p] * y[c + p]; z[3 * n + r] += s; } }
  }
  return { kume: na, kip: m - atil.reduce((s, v) => s + v, 0), uygula };
}

/* Bantlı Cholesky hızı (çarp-topla/s; JS'te 15–24 bin serbestlikte 0,49–0,57 G ölçüldü) ve bellek sınırı.
   PCG yakınsama hızından kalan süresini kestirir; bu, bantlı çözümün kestirilen süresini aşarsa geçer
   (narin parçalar: konsol I-kirişte 769 yineleme 6,0 s ↔ bantlı 3,0 s). */
const BANT_HIZ = 0.45e9, BANT_BELLEK = 2.5e8;

/** Bantlı doğrudan çözüm: düğüm numaralaması P (eski → yeni), serbestlik 3·P[n] + eksen; bant genişliği b. */
function bantCoz(xyz, hex, lam, mu, f, sabitDof, P, b, ilerle = null) {
  const nd = xyz.length / 3, ne = hex.length / 8, ndof = 3 * nd;
  const K = new BantMatris(ndof, b), w = b + 1, g = new Int32Array(24);
  for (let e = 0; e < ne; e++) {
    const dn = Array.from(hex.subarray(8 * e, 8 * e + 8)), xe = dn.flatMap(n => [xyz[3 * n], xyz[3 * n + 1], xyz[3 * n + 2]]);
    const { Kc } = hex8i(xe, lam, mu);
    for (let a = 0; a < 8; a++) for (let r = 0; r < 3; r++) g[3 * a + r] = 3 * P[dn[a]] + r;
    for (let i = 0; i < 24; i++) { const gi = g[i]; for (let j = 0; j < 24; j++) { const gj = g[j]; if (gj >= gi) K.a[gi * w + gj - gi] += Kc[24 * i + j]; } }
  }
  const fp = new Float64Array(ndof);
  for (let n = 0; n < nd; n++) for (let r = 0; r < 3; r++) {
    const q = 3 * P[n] + r; fp[q] = f[3 * n + r];
    if (sabitDof[3 * n + r]) { for (let j = Math.max(0, q - b); j <= Math.min(ndof - 1, q + b); j++) K.koy(q, j, 0); K.koy(q, q, 1); }
  }
  const x = K.cholesky(ilerle).coz(fp), u = new Float64Array(ndof);
  for (let n = 0; n < nd; n++) for (let r = 0; r < 3; r++) u[3 * n + r] = x[3 * P[n] + r];
  return u;
}

/**
 * Çekilmiş (katmanlı) ağ için düğüm numaralaması: taban dörtgen ağında RCM, sonra iki aday —
 * katman öncelikli (k·nd2 + r) ya da düğüm öncelikli (r·(katman+1) + k); doğal numara da aday (küçük
 * ızgarada RCM doğal sırayı geçemeyebilir); bandı en dar olan döner.
 * Uzun kirişte (çok katman, küçük kesit) katman öncelikli, ince levhada düğüm öncelikli kazanır.
 */
export function cekimSirasi(h) {
  const { hex, nd2, katman, el2 } = h, K1 = katman + 1, nd = nd2 * K1;
  const el = new Int32Array(4 * el2);
  for (let e = 0; e < el2; e++) for (let q = 0; q < 4; q++) el[4 * e + q] = hex[8 * e + q];
  const r2 = rcmNumara(nd2, el, 4);
  const aday = [n => n, n => Math.floor(n / nd2) * nd2 + r2[n % nd2], n => r2[n % nd2] * K1 + Math.floor(n / nd2)].map(fn => Int32Array.from({ length: nd }, (_, n) => fn(n)));
  const bant = P => { let m = 0; for (let e = 0; e < hex.length / 8; e++) { let lo = Infinity, hi = -Infinity; for (let a = 0; a < 8; a++) { const v = P[hex[8 * e + a]]; if (v < lo) lo = v; if (v > hi) hi = v; } m = Math.max(m, hi - lo); } return m; };
  return aday.reduce((en, P) => (bant(P) < bant(en) ? P : en));
}

/**
 * Katı çözüm. h: { xyz, hex }, malzeme { E, nu }, sabit: [[düğüm, eksen(0|1|2)]] (sıfır yer değiştirme),
 * yuk: Map(düğüm → [Fx, Fy, Fz]) ya da [[düğüm, Fx, Fy, Fz]].
 * Matris 3×3 bloklu seyrek (BSR) toplanır; mesnet serbestlikleri satır/sütun sıfırlanıp köşegen 1
 * yapılır (matris simetrik pozitif tanımlı kalır). Çözüm: simetrik blok Gauss–Seidel (SSOR, ω = 1)
 * önkoşullu eşlenik gradyan, göreli artık < tol. Bantlı Cholesky 10 bin serbestlikte 6,4 s sürüyordu
 * (3B'de RCM bandı ~800): seyrek yapı bellekte ~81 değer/satır tutar.
 * Dönen: u, sigma (6·nd), vm, elemanVM, elemanSig, icKuvvet (K·u, tepki için), f, serbestlik, yineleme, artik,
 * elemanHata (ZZ hata enerjisi, J), elemanEnerji (J), hataGoreli (‖e‖ / √(‖e‖² + ‖u‖²)), enerji (½∫σ:ε), isYuk (½ fᵀu),
 * gaussSigma (eleman × 8 Gauss × 6).
 */
export function katiCoz(h, { malzeme, sabit = [], yuk = [], tol = 1e-10, enCok = 20000, kumeSay = 120, sira = null, cozucu = globalThis.__COZ ?? 'oto', ilerleme = null }) {
  const { xyz, hex } = h, nd = xyz.length / 3, ne = hex.length / 8, ndof = 3 * nd;
  const { lam, mu } = lame(malzeme.E, malzeme.nu);
  const f = new Float64Array(ndof);
  for (const r of (yuk instanceof Map ? [...yuk].map(([n, v]) => [n, ...v]) : yuk)) for (let j = 0; j < 3; j++) f[3 * r[0] + j] += r[1 + j];
  const sabitDof = new Uint8Array(ndof);
  for (const [n, eks] of sabit) sabitDof[3 * n + eks] = 1;
  for (let i = 0; i < ndof; i++) if (sabitDof[i]) f[i] = 0;
  /* çözücü seçimi: numaralama verilmişse bant genişliği ve Cholesky maliyeti (≈ n·b²/2 çarp-topla) */
  let bantG = Infinity;
  if (sira) { bantG = 0; for (let e = 0; e < ne; e++) { let lo = Infinity, hi = -Infinity; for (let a = 0; a < 8; a++) { const v = sira[hex[8 * e + a]]; if (v < lo) lo = v; if (v > hi) hi = v; } bantG = Math.max(bantG, 3 * (hi - lo) + 2); } }
  const bantMaliyet = ndof * bantG * bantG / 2;
  const bantOlur = Number.isFinite(bantG) && 8 * ndof * (bantG + 1) < BANT_BELLEK;
  const bantSure = bantMaliyet / BANT_HIZ * 1e3 + ne * 0.1;   // ms (eleman başına ~0,1 ms toplama)
  let bantla = cozucu === 'bant' && bantOlur, gecis = false;
  let u = new Float64Array(ndof), it = 0, artik = 0, kabaBilgi = null;
  /* ilerleme(oran 0–1, aşama): toplama %15'e, çözüm %90'a (PCG: artığın log ölçeği; bant: Cholesky satırı), gerilme %100'e */
  let sonOran = 0;
  const bildir = (o, asama) => { sonOran = Math.max(sonOran, o); ilerleme?.(sonOran, asama); };
  if (bantla) u = bantCoz(xyz, hex, lam, mu, f, sabitDof, sira, bantG, o => bildir(0.15 + 0.75 * o, 'bant'));
  else {
  /* düğüm komşulukları → BSR yapısı (satır başına sıralı sütun blokları, köşegen dahil) */
  const komsu = Array.from({ length: nd }, () => new Set());
  for (let e = 0; e < ne; e++) for (let a = 0; a < 8; a++) { const i = hex[8 * e + a]; for (let b = 0; b < 8; b++) komsu[i].add(hex[8 * e + b]); }
  const satir = new Int32Array(nd + 1);
  for (let i = 0; i < nd; i++) satir[i + 1] = satir[i] + komsu[i].size;
  const sutun = new Int32Array(satir[nd]);
  for (let i = 0; i < nd; i++) { const s = [...komsu[i]].sort((p, q) => p - q); sutun.set(s, satir[i]); }
  const blokNo = (i, j) => { let lo = satir[i], hi = satir[i + 1] - 1; while (lo <= hi) { const m = (lo + hi) >> 1, v = sutun[m]; if (v === j) return m; if (v < j) lo = m + 1; else hi = m - 1; } return -1; };
  const A = new Float64Array(9 * satir[nd]);
  for (let e = 0; e < ne; e++) {
    const dn = Array.from(hex.subarray(8 * e, 8 * e + 8)), xe = dn.flatMap(n => [xyz[3 * n], xyz[3 * n + 1], xyz[3 * n + 2]]);
    const { Kc } = hex8i(xe, lam, mu);
    for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) {
      const k = 9 * blokNo(dn[a], dn[b]);
      for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) A[k + 3 * r + c] += Kc[24 * (3 * a + r) + 3 * b + c];
    }
  }
  for (let i = 0; i < nd; i++) for (let k = satir[i]; k < satir[i + 1]; k++) {
    const j = sutun[k];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) if (sabitDof[3 * i + r] || sabitDof[3 * j + c]) A[9 * k + 3 * r + c] = (i === j && r === c) ? 1 : 0;
  }
  /* köşegen blok tersleri */
  const Dinv = new Float64Array(9 * nd), kos = new Int32Array(nd);
  for (let i = 0; i < nd; i++) { const k = blokNo(i, i); kos[i] = k; Dinv.set(ters3(Array.from(A.subarray(9 * k, 9 * k + 9))), 9 * i); }
  const carp = (x, y) => {
    for (let i = 0; i < nd; i++) {
      let y0 = 0, y1 = 0, y2 = 0;
      for (let k = satir[i]; k < satir[i + 1]; k++) { const j = 3 * sutun[k], b = 9 * k, x0 = x[j], x1 = x[j + 1], x2 = x[j + 2];
        y0 += A[b] * x0 + A[b + 1] * x1 + A[b + 2] * x2; y1 += A[b + 3] * x0 + A[b + 4] * x1 + A[b + 5] * x2; y2 += A[b + 6] * x0 + A[b + 7] * x1 + A[b + 8] * x2; }
      y[3 * i] = y0; y[3 * i + 1] = y1; y[3 * i + 2] = y2;
    }
  };
  /* SSOR (ω = 1): ileri blok GS (D + L) y = r, sonra geri (D + U) z = D y */
  const onkosul = (r, z) => {
    for (let i = 0; i < nd; i++) {
      let s0 = r[3 * i], s1 = r[3 * i + 1], s2 = r[3 * i + 2];
      for (let k = satir[i]; k < satir[i + 1]; k++) { const j = sutun[k]; if (j >= i) break; const b = 9 * k, z0 = z[3 * j], z1 = z[3 * j + 1], z2 = z[3 * j + 2];
        s0 -= A[b] * z0 + A[b + 1] * z1 + A[b + 2] * z2; s1 -= A[b + 3] * z0 + A[b + 4] * z1 + A[b + 5] * z2; s2 -= A[b + 6] * z0 + A[b + 7] * z1 + A[b + 8] * z2; }
      const d = 9 * i;
      z[3 * i] = Dinv[d] * s0 + Dinv[d + 1] * s1 + Dinv[d + 2] * s2; z[3 * i + 1] = Dinv[d + 3] * s0 + Dinv[d + 4] * s1 + Dinv[d + 5] * s2; z[3 * i + 2] = Dinv[d + 6] * s0 + Dinv[d + 7] * s1 + Dinv[d + 8] * s2;
    }
    for (let i = nd - 1; i >= 0; i--) {
      let s0 = 0, s1 = 0, s2 = 0;
      for (let k = satir[i + 1] - 1; k >= satir[i]; k--) { const j = sutun[k]; if (j <= i) break; const b = 9 * k, z0 = z[3 * j], z1 = z[3 * j + 1], z2 = z[3 * j + 2];
        s0 += A[b] * z0 + A[b + 1] * z1 + A[b + 2] * z2; s1 += A[b + 3] * z0 + A[b + 4] * z1 + A[b + 5] * z2; s2 += A[b + 6] * z0 + A[b + 7] * z1 + A[b + 8] * z2; }
      const d = 9 * i;
      z[3 * i] -= Dinv[d] * s0 + Dinv[d + 1] * s1 + Dinv[d + 2] * s2; z[3 * i + 1] -= Dinv[d + 3] * s0 + Dinv[d + 4] * s1 + Dinv[d + 5] * s2; z[3 * i + 2] -= Dinv[d + 6] * s0 + Dinv[d + 7] * s1 + Dinv[d + 8] * s2;
    }
  };
  /* iki düzeyli simetrik önkoşul: ileri blok GS → kaba düzeltme → geri blok GS (her adım kalan artığa) */
  const kaba = kumeSay > 0 ? kabaUzay(xyz, nd, sabitDof, satir, sutun, A, kumeSay) : null;
  const gsIleri = (b, x) => {
    for (let i = 0; i < nd; i++) {
      let s0 = b[3 * i], s1 = b[3 * i + 1], s2 = b[3 * i + 2];
      for (let k = satir[i]; k < satir[i + 1]; k++) { const j = sutun[k]; if (j >= i) break; const q = 9 * k, x0 = x[3 * j], x1 = x[3 * j + 1], x2 = x[3 * j + 2];
        s0 -= A[q] * x0 + A[q + 1] * x1 + A[q + 2] * x2; s1 -= A[q + 3] * x0 + A[q + 4] * x1 + A[q + 5] * x2; s2 -= A[q + 6] * x0 + A[q + 7] * x1 + A[q + 8] * x2; }
      const d = 9 * i;
      x[3 * i] = Dinv[d] * s0 + Dinv[d + 1] * s1 + Dinv[d + 2] * s2; x[3 * i + 1] = Dinv[d + 3] * s0 + Dinv[d + 4] * s1 + Dinv[d + 5] * s2; x[3 * i + 2] = Dinv[d + 6] * s0 + Dinv[d + 7] * s1 + Dinv[d + 8] * s2;
    }
  };
  const gsGeri = (b, x) => {
    for (let i = nd - 1; i >= 0; i--) {
      let s0 = b[3 * i], s1 = b[3 * i + 1], s2 = b[3 * i + 2];
      for (let k = satir[i + 1] - 1; k >= satir[i]; k--) { const j = sutun[k]; if (j <= i) break; const q = 9 * k, x0 = x[3 * j], x1 = x[3 * j + 1], x2 = x[3 * j + 2];
        s0 -= A[q] * x0 + A[q + 1] * x1 + A[q + 2] * x2; s1 -= A[q + 3] * x0 + A[q + 4] * x1 + A[q + 5] * x2; s2 -= A[q + 6] * x0 + A[q + 7] * x1 + A[q + 8] * x2; }
      const d = 9 * i;
      x[3 * i] = Dinv[d] * s0 + Dinv[d + 1] * s1 + Dinv[d + 2] * s2; x[3 * i + 1] = Dinv[d + 3] * s0 + Dinv[d + 4] * s1 + Dinv[d + 5] * s2; x[3 * i + 2] = Dinv[d + 6] * s0 + Dinv[d + 7] * s1 + Dinv[d + 8] * s2;
    }
  };
  const tK = new Float64Array(ndof), AzK = new Float64Array(ndof), yK = new Float64Array(ndof);
  const ikiDuzey = (r, z) => {
    gsIleri(r, z);
    carp(z, AzK); for (let i = 0; i < ndof; i++) tK[i] = r[i] - AzK[i];
    kaba.uygula(tK, z);
    carp(z, AzK); for (let i = 0; i < ndof; i++) tK[i] = r[i] - AzK[i];
    gsGeri(tK, yK); for (let i = 0; i < ndof; i++) z[i] += yK[i];
  };
  const onk = kaba ? ikiDuzey : onkosul;
  const r = Float64Array.from(f), z = new Float64Array(ndof), p = new Float64Array(ndof), Ap = new Float64Array(ndof);
  const nokta = (a, b) => { let s = 0; for (let i = 0; i < ndof; i++) s += a[i] * b[i]; return s; };
  const fn = Math.sqrt(nokta(f, f)) || 1;
  onk(r, z); p.set(z);
  bildir(0.15, 'pcg');
  let rz = nokta(r, z); artik = 1;
  const t0 = typeof performance !== 'undefined' ? performance.now() : 0, gecmis = [];
  for (; it < enCok; it++) {
    carp(p, Ap);
    const al = rz / nokta(p, Ap);
    for (let i = 0; i < ndof; i++) { u[i] += al * p[i]; r[i] -= al * Ap[i]; }
    artik = Math.sqrt(nokta(r, r)) / fn;
    if (artik < tol) { it++; break; }
    /* geçiş kararı: son 40 yinelemenin yakınsama hızıyla kalan süre (CG artığı ilk adımlarda büyüyüp
       sonra düşebilir; baştan ölçülen hız yanıltır — boru konsolda 30. yinelemede yanlış geçiş yaptı) */
    if (it % 20 === 0) gecmis.push(artik);
    if (it % 10 === 0) bildir(0.15 + 0.75 * Math.min(1, Math.max(0, Math.log(artik) / Math.log(tol))), 'pcg');
    if (cozucu === 'oto' && bantOlur && t0 && it >= 60 && it % 20 === 0) {
      const oran = Math.log(artik / gecmis[gecmis.length - 3]) / 40, adim = (performance.now() - t0) / (it + 1);
      const kalan = oran < 0 ? Math.log(tol / artik) / oran : Infinity;
      if (kalan * adim > 1.25 * bantSure) { gecis = true; break; }
    }
    onk(r, z);
    const rz1 = nokta(r, z), be = rz1 / rz; rz = rz1;
    for (let i = 0; i < ndof; i++) p[i] = z[i] + be * p[i];
  }
  if (!gecis && !(artik < tol)) throw new Error(`fem-3b: eşlenik gradyan yakınsamadı (${it} yineleme, göreli artık ${artik.toExponential(2)})`);
  if (kaba) kabaBilgi = { kume: kaba.kume, kip: kaba.kip };
  }
  if (gecis) { const bas = sonOran; u = bantCoz(xyz, hex, lam, mu, f, sabitDof, sira, bantG, o => bildir(bas + (0.9 - bas) * o, 'bant')); bantla = true; }
  bildir(0.9, 'gerilme');

  /* gerilme: Gauss noktalarında tam tensör, köşelere dışkestirim (√3 ölçekli), düğümde ortalama */
  const sig = new Float64Array(6 * nd), say = new Float64Array(nd), elemanVM = new Float64Array(ne), elemanSig = new Float64Array(6 * ne);
  const icKuvvet = new Float64Array(ndof), gSig = new Float64Array(48 * ne), gW = new Float64Array(8 * ne);
  const kose = KOSE.map(k => k.map(v => v * Math.sqrt(3)));
  for (let e = 0; e < ne; e++) {
    const dn = Array.from(hex.subarray(8 * e, 8 * e + 8)), xe = dn.flatMap(n => [xyz[3 * n], xyz[3 * n + 1], xyz[3 * n + 2]]);
    const ue = dn.flatMap(n => [u[3 * n], u[3 * n + 1], u[3 * n + 2]]);
    const { Kc, KiiInvKic, grad, detJ } = hex8i(xe, lam, mu);
    gW.set(detJ, 8 * e);
    for (let a = 0; a < 24; a++) { let v = 0; for (let b = 0; b < 24; b++) v += Kc[24 * a + b] * ue[b]; icKuvvet[3 * dn[a / 3 | 0] + a % 3] += v; }
    const tam = new Float64Array(33); tam.set(ue);
    for (let r = 0; r < 9; r++) { let s = 0; for (let c = 0; c < 24; c++) s -= KiiInvKic[24 * r + c] * ue[c]; tam[24 + r] = s; }
    /* ε_ij = ½ Σ (g_i u_j + g_j u_i), σ = λ tr ε I + 2μ ε */
    const sg = [];
    for (let q = 0; q < 8; q++) {
      const H = [0, 0, 0, 0, 0, 0, 0, 0, 0];                 // H[3i + j] = ∂u_j/∂x_i
      for (let f2 = 0; f2 < 11; f2++) { const o = 33 * q + 3 * f2; for (let i = 0; i < 3; i++) { const gi = grad[o + i]; if (!gi) continue; for (let j = 0; j < 3; j++) H[3 * i + j] += gi * tam[3 * f2 + j]; } }
      const tr = H[0] + H[4] + H[8];
      sg.push([lam * tr + 2 * mu * H[0], lam * tr + 2 * mu * H[4], lam * tr + 2 * mu * H[8], mu * (H[1] + H[3]), mu * (H[5] + H[7]), mu * (H[2] + H[6])]);
    }
    sg.forEach((g, q) => gSig.set(g, 48 * e + 6 * q));
    let vmOrt = 0;
    for (const s of sg) { vmOrt += vonMises3(s) / 8; for (let c = 0; c < 6; c++) elemanSig[6 * e + c] += s[c] / 8; }
    elemanVM[e] = vmOrt;
    for (let k = 0; k < 8; k++) {
      const [xi, eta, zeta] = kose[k];
      for (let c = 0; c < 6; c++) {
        let v = 0;
        for (let g = 0; g < 8; g++) v += (1 + xi * KOSE[g][0]) * (1 + eta * KOSE[g][1]) * (1 + zeta * KOSE[g][2]) / 8 * sg[g][c];
        sig[6 * dn[k] + c] += v;
      }
      say[dn[k]]++;
    }
  }
  const vm = new Float64Array(nd);
  for (let n = 0; n < nd; n++) { for (let c = 0; c < 6; c++) sig[6 * n + c] /= say[n]; vm[n] = vonMises3(sig.subarray(6 * n, 6 * n + 6)); }
  /* Zienkiewicz–Zhu hata tahmini (ANSYS "Structural Error" karşılığı): düğümde ortalanmış (pürüzsüz)
     gerilme σ* Gauss noktasına şekil işlevleriyle taşınır; e² = ∫ (σ* − σh)ᵀ C (σ* − σh) dV, C = D⁻¹.
     Aynı döngüde şekil değiştirme enerjisi U = ½ ∫ σhᵀ C σh dV (iç kipler dahil = ½ uᵀKu = ½ fᵀu). */
  const { E, nu } = malzeme, G = E / (2 * (1 + nu));
  const enerjiYog = (a0, a1, a2, a3, a4, a5) => (a0 * a0 + a1 * a1 + a2 * a2 - 2 * nu * (a0 * a1 + a1 * a2 + a2 * a0)) / E + (a3 * a3 + a4 * a4 + a5 * a5) / G;
  const NG = GAUSS.map(([gx, gy, gz]) => KOSE.map(([a, b, c]) => (1 + a * gx) * (1 + b * gy) * (1 + c * gz) / 8));
  const elemanHata = new Float64Array(ne), elemanEnerji = new Float64Array(ne);
  let hata2 = 0, enerji2 = 0;
  for (let e = 0; e < ne; e++) {
    let he = 0, ue2 = 0;
    for (let q = 0; q < 8; q++) {
      const o = 48 * e + 6 * q, w = gW[8 * e + q], Nq = NG[q], ds = [0, 0, 0, 0, 0, 0];
      for (let a = 0; a < 8; a++) { const n = hex[8 * e + a]; for (let c = 0; c < 6; c++) ds[c] += Nq[a] * sig[6 * n + c]; }
      for (let c = 0; c < 6; c++) ds[c] -= gSig[o + c];
      he += w * enerjiYog(...ds);
      ue2 += w * enerjiYog(gSig[o], gSig[o + 1], gSig[o + 2], gSig[o + 3], gSig[o + 4], gSig[o + 5]);
    }
    elemanHata[e] = he; elemanEnerji[e] = ue2 / 2; hata2 += he; enerji2 += ue2;
  }
  let isYuk = 0; for (let i = 0; i < ndof; i++) isYuk += f[i] * u[i];
  if (bantla) {   // doğrudan çözümün artığı: serbest serbestliklerde ‖f − K·u‖ / ‖f‖
    let a = 0, b = 0; for (let i = 0; i < ndof; i++) if (!sabitDof[i]) { a += (f[i] - icKuvvet[i]) ** 2; b += f[i] ** 2; }
    artik = Math.sqrt(a / (b || 1));
  }
  return { u, sigma: sig, vm, elemanVM, elemanSig, icKuvvet, f, serbestlik: ndof, yineleme: it, artik,
    elemanHata, elemanEnerji, hataGoreli: Math.sqrt(hata2 / (hata2 + enerji2)), enerji: enerji2 / 2, isYuk: isYuk / 2, gaussSigma: gSig, kaba: kabaBilgi, cozucu: bantla ? (gecis ? 'pcg→bant' : 'bant') : 'pcg', bant: Number.isFinite(bantG) ? bantG : null };
}

/* ══ tensör araçları — s: [σxx, σyy, σzz, τxy, τyz, τzx] ══ */
export const vonMises3 = s => Math.sqrt(0.5 * ((s[0] - s[1]) ** 2 + (s[1] - s[2]) ** 2 + (s[2] - s[0]) ** 2) + 3 * (s[3] ** 2 + s[4] ** 2 + s[5] ** 2));
export const matris = s => [[s[0], s[3], s[5]], [s[3], s[1], s[4]], [s[5], s[4], s[2]]];
export const voigt = M => [M[0][0], M[1][1], M[2][2], M[0][1], M[1][2], M[2][0]];

/** 3×3 simetrik özdeğer (cyclic Jacobi): değerler büyükten küçüğe, yönler birim sütun vektörleri. */
export function asal(s) {
  const A = matris(s).map(r => [...r]), V = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (let it = 0; it < 50; it++) {
    const off = A[0][1] ** 2 + A[0][2] ** 2 + A[1][2] ** 2;
    if (off < 1e-30 * (A[0][0] ** 2 + A[1][1] ** 2 + A[2][2] ** 2 + 1e-300)) break;
    for (const [p, q] of [[0, 1], [0, 2], [1, 2]]) {
      if (Math.abs(A[p][q]) < 1e-300) continue;
      const th = (A[q][q] - A[p][p]) / (2 * A[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1));
      const c = 1 / Math.sqrt(t * t + 1), sn = t * c;
      for (let k = 0; k < 3; k++) { const akp = A[k][p], akq = A[k][q]; A[k][p] = c * akp - sn * akq; A[k][q] = sn * akp + c * akq; }
      for (let k = 0; k < 3; k++) { const apk = A[p][k], aqk = A[q][k]; A[p][k] = c * apk - sn * aqk; A[q][k] = sn * apk + c * aqk; }
      for (let k = 0; k < 3; k++) { const vkp = V[k][p], vkq = V[k][q]; V[k][p] = c * vkp - sn * vkq; V[k][q] = sn * vkp + c * vkq; }
    }
  }
  const sira = [0, 1, 2].sort((i, j) => A[j][j] - A[i][i]);
  const deger = sira.map(i => A[i][i]), yon = sira.map(i => [V[0][i], V[1][i], V[2][i]]);
  /* sağ el: üçüncü yön = birinci × ikinci (görselde eksen takımı aynalanmasın) */
  const [a, b] = yon; yon[2] = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  return { deger, yon };
}
/** en büyük kayma (Tresca/2) ve Tresca eşdeğeri */
export function kayma(s) { const { deger: [s1, , s3] } = asal(s); return { tauMax: (s1 - s3) / 2, tresca: s1 - s3 }; }
/** σ' = R σ Rᵀ (R satırları yeni eksenler) */
export function dondur(s, R) {
  const M = matris(s), O = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { let v = 0; for (let k = 0; k < 3; k++) for (let l = 0; l < 3; l++) v += R[i][k] * M[k][l] * R[j][l]; O[i][j] = v; }
  return voigt(O);
}
/** n normalli düzlemdeki çekme: t = σ n, normal bileşen σn, kayma büyüklüğü τn */
export function cekmeVektoru(s, n) {
  const M = matris(s), t = [0, 1, 2].map(i => M[i][0] * n[0] + M[i][1] * n[1] + M[i][2] * n[2]);
  const sn = t[0] * n[0] + t[1] * n[1] + t[2] * n[2];
  return { t, sn, tn: Math.sqrt(Math.max(0, t[0] ** 2 + t[1] ** 2 + t[2] ** 2 - sn * sn)) };
}
/** iki eksen takımı arasında küresel ara değer (R0 → R1, t ∈ [0, 1]); dönme matrisi satırları eksen */
export function eksenAra(R0, R1, t) {
  const q0 = matristenKuaterniyon(R0); let q1 = matristenKuaterniyon(R1);
  let d = q0.reduce((s, v, i) => s + v * q1[i], 0);
  if (d < 0) { q1 = q1.map(v => -v); d = -d; }
  let q;
  if (d > 0.9995) q = q0.map((v, i) => v + t * (q1[i] - v));
  else { const th = Math.acos(d), s = Math.sin(th); q = q0.map((v, i) => (Math.sin((1 - t) * th) * v + Math.sin(t * th) * q1[i]) / s); }
  const L = Math.hypot(...q); return kuaterniyondenMatris(q.map(v => v / L));
}
function matristenKuaterniyon(R) {
  const [[a, b, c], [d, e, f], [g, h, k]] = R, tr = a + e + k;
  if (tr > 0) { const s = 2 * Math.sqrt(tr + 1); return [s / 4, (h - f) / s, (c - g) / s, (d - b) / s]; }
  if (a > e && a > k) { const s = 2 * Math.sqrt(1 + a - e - k); return [(h - f) / s, s / 4, (b + d) / s, (c + g) / s]; }
  if (e > k) { const s = 2 * Math.sqrt(1 + e - a - k); return [(c - g) / s, (b + d) / s, s / 4, (f + h) / s]; }
  const s = 2 * Math.sqrt(1 + k - a - e); return [(d - b) / s, (c + g) / s, (f + h) / s, s / 4];
}
function kuaterniyondenMatris([w, x, y, z]) {
  return [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]];
}
