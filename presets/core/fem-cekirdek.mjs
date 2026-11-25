/* FEM ÇEKİRDEĞİ — sunum kalıpları için küçük, doğrulanmış doğrusal sonlu eleman çözücüsü.
 *
 * three'siz, DOM'suz; Node'da ve tarayıcıda aynı sonucu verir. Birimler SI (m, N, Pa, kg).
 *
 *   düzlem gerilme : delikliLevhaCeyrek / dikdortgenAg → duzlemCoz(...) → { u, sigma, vonMises }
 *                    eleman: Q4 + Wilson–Taylor uyumsuz kipleri (QM6) — eğilmede kilitlenmez,
 *                    yama testini (sabit gerinim) her dörtgen biçiminde geçer
 *   kafes          : kafesCoz({ dugumler, cubuklar, mesnetler, yukler, EA }) → eksenel kuvvet (+ çekme)
 *   kiriş          : kirisCoz({ x, EI, mesnetler, noktaYuk, yayili }) → sehim, V(x), M(x)
 *   modal          : kirisModal({ x, EI, rhoA, mesnetler, kip }) → frekanslar, biçimler
 *
 * Çözüm: bantlı simetrik Cholesky (yapılandırılmış ağlarda bant dar; kesin, deterministik).
 * Doğrulama: scripts/validate-fem.mjs — yama testi, Kirsch (σθθ = 3S), konsol PL³/3EI,
 * kafes denge + kesit yöntemi, kiriş 5wL⁴/384EI ve wL²/8, modal βL kökleri. */

/* ── malzeme: adı tanımı taşıyan değerler (S235: nominal akma 235 MPa, EN 10025) ── */
export const MALZEME = Object.freeze({
  S235: { ad: 'Yapı çeliği S235', E: 210e9, nu: 0.3, akma: 235e6, rho: 7850, not: 'E, ν ve ρ tipik çelik değerleri; akma dayanımı sınıf adından (EN 10025, t ≤ 16 mm)' },
});

/* ── bantlı simetrik matris (üst üçgen + bant) ── */
export class BantMatris {
  constructor(n, bw) { this.n = n; this.bw = bw; this.w = bw + 1; this.a = new Float64Array(n * (bw + 1)); }
  ekle(i, j, v) { if (j < i) [i, j] = [j, i]; this.a[i * this.w + (j - i)] += v; }
  al(i, j) { if (j < i) [i, j] = [j, i]; return j - i > this.bw ? 0 : this.a[i * this.w + (j - i)]; }
  koy(i, j, v) { if (j < i) [i, j] = [j, i]; this.a[i * this.w + (j - i)] = v; }
  /** yerinde Cholesky (A = UᵀU); pozitif tanımlı değilse hata. ilerle(oran): isteğe bağlı, ~%2 adımla */
  cholesky(ilerle = null) {
    /* sağa bakan güncelleme: k. satır bölünür, alttaki satırlar ondan çıkarılır — iç döngü bitişik bellek */
    const { n, bw, w, a } = this, adim = Math.max(1, Math.floor(n / 50));
    for (let k = 0; k < n; k++) {
      if (ilerle && k % adim === 0) ilerle(k / n);
      const kb = k * w, d = a[kb];
      if (!(d > 0)) throw new Error(`fem: rijitlik pozitif tanımlı değil (serbestlik ${k}) — mesnet eksik olabilir`);
      const s = Math.sqrt(d), son = Math.min(bw, n - 1 - k);
      a[kb] = s;
      for (let j = 1; j <= son; j++) a[kb + j] /= s;
      for (let i = 1; i <= son; i++) {
        const f = a[kb + i];
        if (f === 0) continue;
        const ib = (k + i) * w - i;
        for (let j = i; j <= son; j++) a[ib + j] -= f * a[kb + j];
      }
    }
    return this;
  }
  /** Cholesky sonrası çözüm: UᵀU x = f */
  coz(f) {
    const { n, bw, w, a } = this, x = Float64Array.from(f);
    for (let i = 0; i < n; i++) {
      let s = x[i];
      for (let k = Math.max(0, i - bw); k < i; k++) s -= a[k * w + (i - k)] * x[k];
      x[i] = s / a[i * w];
    }
    for (let i = n - 1; i >= 0; i--) {
      let s = x[i];
      for (let j = i + 1; j <= Math.min(n - 1, i + bw); j++) s -= a[i * w + (j - i)] * x[j];
      x[i] = s / a[i * w];
    }
    return x;
  }
}

/** Bant genişliği: eleman bağlantılarından (serbestlik indisleri farkının en büyüğü). */
function bantGenisligi(elemanlar, dpn, epn) {
  let bw = 0;
  for (let e = 0; e < elemanlar.length / epn; e++) {
    let lo = Infinity, hi = -Infinity;
    for (let k = 0; k < epn; k++) { const d = elemanlar[e * epn + k]; lo = Math.min(lo, d); hi = Math.max(hi, d); }
    bw = Math.max(bw, (hi - lo + 1) * dpn - 1);
  }
  return bw;
}

/**
 * Ters Cuthill–McKee: düğümleri bant genişliği küçülecek biçimde yeniden numaralar.
 * Dönen yeni[eski]. Halka ağında (numara başa sarar) bant tam matrise döner; RCM bunu önler.
 * Bağlı olmayan parçalar ayrı ayrı numaralanır.
 */
export function rcmNumara(nd, el, epn) {
  const kom = Array.from({ length: nd }, () => new Set());
  for (let e = 0; e < el.length / epn; e++) for (let a = 0; a < epn; a++) for (let b = 0; b < epn; b++) if (a !== b) kom[el[e * epn + a]].add(el[e * epn + b]);
  const derece = kom.map(k => k.size), sira = [], gorulen = new Uint8Array(nd);
  const dugumler = Array.from({ length: nd }, (_, i) => i).sort((a, b) => derece[a] - derece[b]);
  for (const bas of dugumler) {
    if (gorulen[bas]) continue;
    /* çevresel başlangıç: BFS'in en uzak düzeyindeki en düşük dereceli düğüm (bir yineleme) */
    let kok = bas;
    for (let tur = 0; tur < 2; tur++) {
      const duzey = new Map([[kok, 0]]), q = [kok];
      for (let i = 0; i < q.length; i++) for (const m of kom[q[i]]) if (!duzey.has(m)) { duzey.set(m, duzey.get(q[i]) + 1); q.push(m); }
      const enUzak = Math.max(...duzey.values());
      kok = q.filter(n => duzey.get(n) === enUzak).sort((a, b) => derece[a] - derece[b])[0];
    }
    gorulen[kok] = 1; const q = [kok];
    for (let i = 0; i < q.length; i++) {
      const yeni = [...kom[q[i]]].filter(m => !gorulen[m]).sort((a, b) => derece[a] - derece[b]);
      for (const m of yeni) { gorulen[m] = 1; q.push(m); }
    }
    sira.push(...q);
  }
  const yeni = new Int32Array(nd);
  sira.reverse().forEach((eski, i) => { yeni[eski] = i; });
  return yeni;
}

/** Sınır koşulu: öngörülen serbestlikleri eleme yöntemiyle uygula (K ve f yerinde). */
function sinirUygula(K, f, sabit) {
  for (const [i, g] of sabit) {
    for (let j = Math.max(0, i - K.bw); j <= Math.min(K.n - 1, i + K.bw); j++) {
      if (j === i) continue;
      const kij = K.al(i, j);
      if (kij) { f[j] -= kij * g; K.koy(i, j, 0); }
    }
    K.koy(i, i, 1); f[i] = g;
  }
}

/* ══ 2B düzlem gerilme ══════════════════════════════════════════════════ */

/** Dikdörtgen ağ [0,Lx]×[0,Ly]; düğümler x dış, y iç döngüde (bant ≈ 2(ny+2)). */
export function dikdortgenAg(Lx, Ly, nx, ny) {
  const xy = new Float64Array((nx + 1) * (ny + 1) * 2), el = new Int32Array(nx * ny * 4);
  const id = (i, j) => i * (ny + 1) + j;
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= ny; j++) { xy[2 * id(i, j)] = Lx * i / nx; xy[2 * id(i, j) + 1] = Ly * j / ny; }
  let e = 0;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { el[e++] = id(i, j); el[e++] = id(i + 1, j); el[e++] = id(i + 1, j + 1); el[e++] = id(i, j + 1); }
  return { xy, el, nx, ny, id };
}

/**
 * Delikli levhanın çeyreği: x ≥ 0, y ≥ 0, delik yarıçapı a, kare yarı genişliği L.
 * Açısal istasyonlar dış kenarda eşit aralıklı (köşe 45°'ye düşer); radyal düğümler
 * deliğe doğru sıklaşır (gerilme yoğunlaşması orada). Varsayılan sıklık ln(L/a) + 0,4: eleman en-boy
 * oranını ~2'de tutar (L/a = 5 ve 10 için ölçüldü). Düğüm = j·(nr+1) + i; i radyal.
 */
export function delikliLevhaCeyrek(a, L, nr, nt, { sikilik = Math.log(L / a) + 0.4 } = {}) {
  if (nt % 2) nt++;
  const n = (nr + 1) * (nt + 1);
  const xy = new Float64Array(2 * n), el = new Int32Array(nr * nt * 4);
  const id = (i, j) => j * (nr + 1) + i;
  for (let j = 0; j <= nt; j++) {
    const s = 2 * L * j / nt;                              // dış kenarda yay uzunluğu
    const dis = s <= L ? [L, s] : [2 * L - s, L];
    const th = Math.atan2(dis[1], dis[0]);
    const ic = [a * Math.cos(th), a * Math.sin(th)];
    for (let i = 0; i <= nr; i++) {
      const t = (Math.exp(sikilik * i / nr) - 1) / (Math.exp(sikilik) - 1);
      xy[2 * id(i, j)] = ic[0] + t * (dis[0] - ic[0]);
      xy[2 * id(i, j) + 1] = ic[1] + t * (dis[1] - ic[1]);
    }
  }
  let e = 0;
  for (let j = 0; j < nt; j++) for (let i = 0; i < nr; i++) { el[e++] = id(i, j); el[e++] = id(i + 1, j); el[e++] = id(i + 1, j + 1); el[e++] = id(i, j + 1); }
  const kenar = {
    simetriY: Array.from({ length: nr + 1 }, (_, i) => id(i, 0)),        // y = 0 (θ = 0)
    simetriX: Array.from({ length: nr + 1 }, (_, i) => id(i, nt)),       // x = 0 (θ = 90°)
    disX: Array.from({ length: nt / 2 + 1 }, (_, j) => id(nr, j)),        // x = L
    disY: Array.from({ length: nt / 2 + 1 }, (_, j) => id(nr, nt / 2 + j)), // y = L
    delik: Array.from({ length: nt + 1 }, (_, j) => id(0, j)),
  };
  return { xy, el, nr, nt, a, L, id, kenar };
}

const G = 1 / Math.sqrt(3);
const GAUSS = [[-G, -G], [G, -G], [G, G], [-G, G]];
const KOSE = [[-1, -1], [1, -1], [1, 1], [-1, 1]];

function dMatrisi(E, nu) {
  const c = E / (1 - nu * nu);
  return [c, c * nu, 0, c * nu, c, 0, 0, 0, c * (1 - nu) / 2];
}

/** Q4 + uyumsuz kipler (QM6): yoğunlaştırılmış 8×8 rijitlik ve iç kip geri kazanım bilgisi. */
function qm6(xe, D, t) {
  const J = (xi, eta) => {
    const dN = [[-(1 - eta) / 4, (1 - eta) / 4, (1 + eta) / 4, -(1 + eta) / 4], [-(1 - xi) / 4, -(1 + xi) / 4, (1 + xi) / 4, (1 - xi) / 4]];
    let j11 = 0, j12 = 0, j21 = 0, j22 = 0;
    for (let k = 0; k < 4; k++) { j11 += dN[0][k] * xe[2 * k]; j12 += dN[0][k] * xe[2 * k + 1]; j21 += dN[1][k] * xe[2 * k]; j22 += dN[1][k] * xe[2 * k + 1]; }
    const det = j11 * j22 - j12 * j21;
    return { dN, det, inv: [j22 / det, -j12 / det, -j21 / det, j11 / det] };
  };
  const J0 = J(0, 0);
  if (!(J0.det > 0)) throw new Error('fem: eleman ters dönmüş (saat yönünde düğüm sırası)');
  const K = Array.from({ length: 12 }, () => new Float64Array(12));
  const Bg = [];
  for (const [xi, eta] of GAUSS) {
    const j = J(xi, eta);
    if (!(j.det > 0)) throw new Error('fem: eleman bozuk (negatif Jakobiyen)');
    const B = [new Float64Array(12), new Float64Array(12), new Float64Array(12)];
    for (let k = 0; k < 4; k++) {
      const dx = j.inv[0] * j.dN[0][k] + j.inv[1] * j.dN[1][k], dy = j.inv[2] * j.dN[0][k] + j.inv[3] * j.dN[1][k];
      B[0][2 * k] = dx; B[1][2 * k + 1] = dy; B[2][2 * k] = dy; B[2][2 * k + 1] = dx;
    }
    /* uyumsuz kipler P1 = 1 − ξ², P2 = 1 − η²: türevleri merkez Jakobiyeniyle, det J0/det J ölçeğiyle (Taylor) */
    const olc = J0.det / j.det;
    const dP = [[-2 * xi, 0], [0, -2 * eta]];
    for (let m = 0; m < 2; m++) {
      const dx = (J0.inv[0] * dP[m][0] + J0.inv[1] * dP[m][1]) * olc, dy = (J0.inv[2] * dP[m][0] + J0.inv[3] * dP[m][1]) * olc;
      const c = 8 + 2 * m;
      B[0][c] = dx; B[1][c + 1] = dy; B[2][c] = dy; B[2][c + 1] = dx;
    }
    const w = j.det * t;
    for (let a = 0; a < 12; a++) {
      const DBa = [D[0] * B[0][a] + D[1] * B[1][a] + D[2] * B[2][a], D[3] * B[0][a] + D[4] * B[1][a] + D[5] * B[2][a], D[6] * B[0][a] + D[7] * B[1][a] + D[8] * B[2][a]];
      for (let b = 0; b < 12; b++) K[a][b] += (B[0][b] * DBa[0] + B[1][b] * DBa[1] + B[2][b] * DBa[2]) * w;
    }
    Bg.push(B);
  }
  /* yoğunlaştırma: Kc = Kcc − Kci Kii⁻¹ Kic */
  const Kii = [0, 1, 2, 3].map(r => [0, 1, 2, 3].map(c => K[8 + r][8 + c]));
  const Ki = ters4(Kii);
  const KiiInvKic = [0, 1, 2, 3].map(r => Array.from({ length: 8 }, (_, c) => Ki[r][0] * K[8][c] + Ki[r][1] * K[9][c] + Ki[r][2] * K[10][c] + Ki[r][3] * K[11][c]));
  const Kc = Array.from({ length: 8 }, (_, r) => Float64Array.from({ length: 8 }, (_, c) => K[r][c] - (K[r][8] * KiiInvKic[0][c] + K[r][9] * KiiInvKic[1][c] + K[r][10] * KiiInvKic[2][c] + K[r][11] * KiiInvKic[3][c])));
  return { Kc, KiiInvKic, Bg };
}

function ters4(A) {
  const n = 4, M = A.map((r, i) => [...r, ...Array.from({ length: n }, (_, j) => (i === j ? 1 : 0))]);
  for (let c = 0; c < n; c++) {
    let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
    [M[c], M[p]] = [M[p], M[c]];
    const d = M[c][c];
    for (let k = 0; k < 2 * n; k++) M[c][k] /= d;
    for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c]; for (let k = 0; k < 2 * n; k++) M[r][k] -= f * M[c][k]; }
  }
  return M.map(r => r.slice(n));
}

/**
 * Düzlem gerilme çözümü.
 *   ag      : { xy, el }  (el: dörtgen, saat yönü TERSİ)
 *   malzeme : { E, nu }, t: kalınlık
 *   sabit   : [[düğüm, eksen(0=x,1=y), değer], …]
 *   kenarYuk: [{ dugumler: [kenar boyunca sıralı], t: (x, y) => [tx, ty] (Pa) }, …]
 *   noktaYuk: [[düğüm, Fx, Fy], …]
 *   numara  : true → ağdaki numara ile ters Cuthill–McKee'den bandı dar olan; false → ağdaki numara
 * Dönen: { u, sigma: düğüm başına [σx, σy, τxy] (ortalanmış), vonMises, elemanVM, enBuyukU,
 *          icKuvvet (K·u, düğüm sırasında), disYuk — tepki = icKuvvet − disYuk (sabit serbestlikte) }
 */
export function duzlemCoz(ag, { malzeme, t = 1, sabit = [], kenarYuk = [], noktaYuk = [], numara = true }) {
  const { xy, el } = ag;
  const nd = xy.length / 2, ne = el.length / 4, ndof = 2 * nd;
  const D = dMatrisi(malzeme.E, malzeme.nu);
  /* RCM profil için en iyiler, bant için değil: iki numaradan bandı dar olan seçilir */
  const dogal = Int32Array.from({ length: nd }, (_, i) => i), rcm = numara ? rcmNumara(nd, el, 4) : dogal;
  const P = bantGenisligi(el.map(n => rcm[n]), 2, 4) < bantGenisligi(el, 2, 4) ? rcm : dogal;
  const K = new BantMatris(ndof, bantGenisligi(el.map(n => P[n]), 2, 4));
  const f = new Float64Array(ndof);
  const elBilgi = new Array(ne);
  for (let e = 0; e < ne; e++) {
    const dn = [el[4 * e], el[4 * e + 1], el[4 * e + 2], el[4 * e + 3]];
    const xe = dn.flatMap(n => [xy[2 * n], xy[2 * n + 1]]);
    const q = qm6(xe, D, t);
    elBilgi[e] = q;
    const dof = dn.flatMap(n => [2 * P[n], 2 * P[n] + 1]);
    for (let a = 0; a < 8; a++) for (let b = a; b < 8; b++) {
      const i = dof[a], j = dof[b];
      if (i === j) K.ekle(i, j, q.Kc[a][b]); else K.ekle(Math.min(i, j), Math.max(i, j), q.Kc[a][b]);
    }
  }
  /* tutarlı kenar yükü: her kenar parçasında iki noktalı Gauss */
  for (const ky of kenarYuk) {
    const d = ky.dugumler;
    for (let k = 0; k + 1 < d.length; k++) {
      const A = d[k], B = d[k + 1];
      const ax = xy[2 * A], ay = xy[2 * A + 1], bx = xy[2 * B], by = xy[2 * B + 1], len = Math.hypot(bx - ax, by - ay);
      for (const s of [-G, G]) {
        const NA = (1 - s) / 2, NB = (1 + s) / 2;
        const [tx, ty] = ky.t(NA * ax + NB * bx, NA * ay + NB * by);
        const w = len / 2 * t;
        f[2 * P[A]] += NA * tx * w; f[2 * P[A] + 1] += NA * ty * w; f[2 * P[B]] += NB * tx * w; f[2 * P[B] + 1] += NB * ty * w;
      }
    }
  }
  for (const [n, fx, fy] of noktaYuk) { f[2 * P[n]] += fx; f[2 * P[n] + 1] += fy; }
  const disYuk = new Float64Array(ndof);
  for (let n = 0; n < nd; n++) { disYuk[2 * n] = f[2 * P[n]]; disYuk[2 * n + 1] = f[2 * P[n] + 1]; }
  sinirUygula(K, f, sabit.map(([n, eks, g]) => [2 * P[n] + eks, g]));
  const x = K.cholesky().coz(f);
  const u = new Float64Array(ndof);
  for (let n = 0; n < nd; n++) { u[2 * n] = x[2 * P[n]]; u[2 * n + 1] = x[2 * P[n] + 1]; }
  const icKuvvet = new Float64Array(ndof);

  /* gerilme: Gauss noktalarında (iç kipler geri kazanılarak), köşelere dışkestirim, düğümde ortalama */
  const sig = new Float64Array(3 * nd), say = new Float64Array(nd), elemanVM = new Float64Array(ne);
  for (let e = 0; e < ne; e++) {
    const dn = [el[4 * e], el[4 * e + 1], el[4 * e + 2], el[4 * e + 3]];
    const ue = dn.flatMap(n => [u[2 * n], u[2 * n + 1]]);
    const { KiiInvKic, Bg, Kc } = elBilgi[e];
    for (let a = 0; a < 8; a++) { let v = 0; for (let b = 0; b < 8; b++) v += Kc[a][b] * ue[b]; icKuvvet[2 * dn[a >> 1] + (a & 1)] += v; }
    const alfa = KiiInvKic.map(r => -r.reduce((s, v, c) => s + v * ue[c], 0));
    const tam = [...ue, ...alfa];
    const sg = Bg.map(B => {
      const eps = [0, 1, 2].map(r => B[r].reduce((s, v, c) => s + v * tam[c], 0));
      return [D[0] * eps[0] + D[1] * eps[1], D[3] * eps[0] + D[4] * eps[1], D[8] * eps[2]];
    });
    let vmOrt = 0;
    for (const s of sg) vmOrt += vonMises(s) / 4;
    elemanVM[e] = vmOrt;
    for (let k = 0; k < 4; k++) {
      const [xi, eta] = KOSE[k].map(v => v * Math.sqrt(3));
      for (let c = 0; c < 3; c++) {
        let v = 0;
        for (let g = 0; g < 4; g++) v += (1 + xi * KOSE[g][0]) * (1 + eta * KOSE[g][1]) / 4 * sg[g][c];
        sig[3 * dn[k] + c] += v;
      }
      say[dn[k]]++;
    }
  }
  const sigma = new Array(nd), vm = new Float64Array(nd);
  let enBuyukU = 0;
  for (let n = 0; n < nd; n++) {
    sigma[n] = [sig[3 * n] / say[n], sig[3 * n + 1] / say[n], sig[3 * n + 2] / say[n]];
    vm[n] = vonMises(sigma[n]);
    enBuyukU = Math.max(enBuyukU, Math.hypot(u[2 * n], u[2 * n + 1]));
  }
  return { u, sigma, vonMises: vm, elemanVM, enBuyukU, serbestlik: ndof, bant: K.bw, icKuvvet, disYuk };
}

/** Düzlem gerilmede von Mises: √(σx² − σxσy + σy² + 3τxy²). */
export const vonMises = ([sx, sy, txy]) => Math.sqrt(sx * sx - sx * sy + sy * sy + 3 * txy * txy);

/** Kirsch (1898): sonsuz levhada a yarıçaplı delik, x yönünde uzak gerilme S → [σx, σy, τxy]. */
export function kirsch(x, y, a, S) {
  const r = Math.hypot(x, y), th = Math.atan2(y, x), q = (a * a) / (r * r), c2 = Math.cos(2 * th), s2 = Math.sin(2 * th);
  const srr = S / 2 * (1 - q) + S / 2 * (1 - 4 * q + 3 * q * q) * c2;
  const stt = S / 2 * (1 + q) - S / 2 * (1 + 3 * q * q) * c2;
  const srt = -S / 2 * (1 + 2 * q - 3 * q * q) * s2;
  const c = Math.cos(th), s = Math.sin(th);
  return [srr * c * c + stt * s * s - 2 * srt * s * c, srr * s * s + stt * c * c + 2 * srt * s * c, (srr - stt) * s * c + srt * (c * c - s * s)];
}

/**
 * Delikli levha çeyrek modeli. kip 'cekme': x = L kenarında düzgün S (gerçek sonlu levha);
 * kip 'kirsch': dış kenarlarda Kirsch gerilmeleri (sonsuz levhanın penceresi — kod doğrulaması).
 * Simetri: x = 0'da ux = 0, y = 0'da uy = 0.
 */
export function delikliLevhaCoz({ a, L, nr, nt, S, malzeme, t = 1, kip = 'cekme', sikilik }) {
  const ag = delikliLevhaCeyrek(a, L, nr, nt, { sikilik });
  const sabit = [...ag.kenar.simetriX.map(n => [n, 0, 0]), ...ag.kenar.simetriY.map(n => [n, 1, 0])];
  const kenarYuk = kip === 'kirsch'
    ? [{ dugumler: ag.kenar.disX, t: (x, y) => { const s = kirsch(x, y, a, S); return [s[0], s[2]]; } },
       { dugumler: ag.kenar.disY, t: (x, y) => { const s = kirsch(x, y, a, S); return [s[2], s[1]]; } }]
    : [{ dugumler: ag.kenar.disX, t: () => [S, 0] }];
  const c = duzlemCoz(ag, { malzeme, t, sabit, kenarYuk });
  const tepe = ag.id(0, ag.nt);                                 // (0, a): deliğin tepesi, σx en büyük
  return { ag, ...c, tepe, sigmaTepe: c.sigma[tepe][0], Kt: c.sigma[tepe][0] / S };
}

/**
 * Delikli ŞERİT (deney numunesi düzeni): genişlik W, toplam boy 2·Lx (Lx ≥ 1,5 W önerilir: yük ucu deliği
 * etkilemesin), delik yarıçapı a; ¼ model. Delik çevresi delikliLevhaCeyrek(a, W/2) karesi, kalan boy dikdörtgen
 * blok; blok x = W/2 kenarındaki düğümleri karenin dış kenar düğümleriyle ortak. Uçta düzgün çekme S, kenarlar
 * y = W/2 serbest. Dönen Kt brüt (σmax / S) ve net (σmax / σnet, σnet = S·W/(W − 2a)).
 * Kare levha (delikliLevhaCoz) büyük delikte Kt'yi yapay büyütür: yük ucu deliğe yakındır.
 */
export function delikliSeritCoz({ a, W, Lx = 1.5 * W, n = 48, S, malzeme, t = 1 }) {
  const c = W / 2, q = delikliLevhaCeyrek(a, c, n, n), ny = n / 2;
  const nx = Math.max(4, Math.round(ny * (Lx - c) / c));
  const nq = q.xy.length / 2, nd = nq + nx * (ny + 1);
  const xy = new Float64Array(2 * nd); xy.set(q.xy);
  /* blok düğümü (i = 1..nx, j = 0..ny); i = 0 karenin disX kenarı */
  const bid = (i, j) => (i === 0 ? q.kenar.disX[j] : nq + (i - 1) * (ny + 1) + j);
  for (let i = 1; i <= nx; i++) for (let j = 0; j <= ny; j++) { xy[2 * bid(i, j)] = c + (Lx - c) * i / nx; xy[2 * bid(i, j) + 1] = c * j / ny; }
  const el = new Int32Array(q.el.length + 4 * nx * ny); el.set(q.el);
  let e = q.el.length;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { el[e++] = bid(i, j); el[e++] = bid(i + 1, j); el[e++] = bid(i + 1, j + 1); el[e++] = bid(i, j + 1); }
  const ag = { xy, el };
  const simY = [...q.kenar.simetriY, ...Array.from({ length: nx }, (_, i) => bid(i + 1, 0))];
  const uc = Array.from({ length: ny + 1 }, (_, j) => bid(nx, j));
  const r = duzlemCoz(ag, { malzeme, t, sabit: [...q.kenar.simetriX.map(k => [k, 0, 0]), ...simY.map(k => [k, 1, 0])], kenarYuk: [{ dugumler: uc, t: () => [S, 0] }] });
  const tepe = q.id(0, q.nt), sMax = r.sigma[tepe][0];
  return { ag, ...r, tepe, sigmaTepe: sMax, KtBrut: sMax / S, KtNet: sMax / S * (1 - 2 * a / W) };
}
/** Heywood yaklaşımı (net kesite göre, sonlu genişlikte şerit): Kt,net ≈ 2 + (1 − d/W)³ */
export const heywoodKt = dW => 2 + (1 - dW) ** 3;

/** Eleman kalitesi: en-boy oranı (en uzun kenar / en kısa kenar). */
export function enBoyOrani(xy, el, e) {
  const d = [0, 1, 2, 3].map(k => { const a = el[4 * e + k], b = el[4 * e + (k + 1) % 4]; return Math.hypot(xy[2 * b] - xy[2 * a], xy[2 * b + 1] - xy[2 * a + 1]); });
  return Math.max(...d) / Math.min(...d);
}

/* ══ 2B kafes ══════════════════════════════════════════════════════════ */

/**
 * dugumler: [[x, y]], cubuklar: [[i, j]], mesnetler: [[düğüm, ux sabit?, uy sabit?]],
 * yukler: [[düğüm, Fx, Fy]], EA (N). Dönen: u, N (eksenel, + çekme), tepkiler [[düğüm, Rx, Ry]].
 */
export function kafesCoz({ dugumler, cubuklar, mesnetler, yukler, EA }) {
  const nd = dugumler.length, ndof = 2 * nd;
  const K = new BantMatris(ndof, bantGenisligi(Int32Array.from(cubuklar.flat()), 2, 2));
  const Kd = Array.from({ length: ndof }, () => new Float64Array(ndof));   // tepki için tam kopya (küçük)
  const f = new Float64Array(ndof);
  const geo = cubuklar.map(([i, j]) => {
    const dx = dugumler[j][0] - dugumler[i][0], dy = dugumler[j][1] - dugumler[i][1], L = Math.hypot(dx, dy);
    return { i, j, L, c: dx / L, s: dy / L };
  });
  for (const { i, j, L, c, s } of geo) {
    const k = EA / L;
    const dof = [2 * i, 2 * i + 1, 2 * j, 2 * j + 1];
    const km = [[c * c, c * s, -c * c, -c * s], [c * s, s * s, -c * s, -s * s], [-c * c, -c * s, c * c, c * s], [-c * s, -s * s, c * s, s * s]];
    for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) {
      Kd[dof[a]][dof[b]] += k * km[a][b];
      if (dof[b] >= dof[a]) K.ekle(dof[a], dof[b], k * km[a][b]);
    }
  }
  for (const [n, fx, fy] of yukler) { f[2 * n] += fx; f[2 * n + 1] += fy; }
  const sabit = mesnetler.flatMap(([n, sx, sy]) => [...(sx ? [[2 * n, 0]] : []), ...(sy ? [[2 * n + 1, 0]] : [])]);
  const F0 = Float64Array.from(f);
  sinirUygula(K, f, sabit);
  const u = K.cholesky().coz(f);
  const N = geo.map(({ i, j, L, c, s }) => EA / L * (c * (u[2 * j] - u[2 * i]) + s * (u[2 * j + 1] - u[2 * i + 1])));
  const tepki = mesnetler.map(([n]) => [n, ...[0, 1].map(e => Kd[2 * n + e].reduce((t, v, k) => t + v * u[k], 0) - F0[2 * n + e])]);
  return { u, N, tepkiler: tepki, geo };
}

/* ══ Euler–Bernoulli kiriş ═════════════════════════════════════════════ */

function kirisK(EI, L) {
  const k = EI / L ** 3;
  return [[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L], [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]].map(r => r.map(v => v * k));
}
function kirisM(rhoA, L) {
  const k = rhoA * L / 420;
  return [[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L], [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]].map(r => r.map(v => v * k));
}
const DESTEK = { mafsal: [1, 0], kayar: [1, 0], ankastre: [1, 1] };   // [v sabit, θ sabit]

/**
 * x: düğüm konumları (artan), EI, mesnetler: [[düğüm, 'mafsal'|'kayar'|'ankastre']],
 * noktaYuk: [[düğüm, P (N, + yukarı), C (N·m, + saat yönü tersi)]], yayili: w (N/m, + aşağı) — her elemanda aynı ya da dizi.
 * Dönen: v, θ düğümlerde; ornekle(n, { uclar }) → [{x, v, V, M}] (V + : sol yüzde yukarı, M + : sarkma);
 *        tepkiler [[düğüm, R, C]].
 */
export function kirisCoz({ x, EI, mesnetler, noktaYuk = [], yayili = 0 }) {
  const nd = x.length, ne = nd - 1, ndof = 2 * nd;
  const wEl = Array.isArray(yayili) ? yayili : Array(ne).fill(yayili);
  const Kd = Array.from({ length: ndof }, () => new Float64Array(ndof));
  const f = new Float64Array(ndof);
  for (let e = 0; e < ne; e++) {
    const L = x[e + 1] - x[e], ke = kirisK(EI, L), q = -wEl[e];
    const fe = [q * L / 2, q * L * L / 12, q * L / 2, -q * L * L / 12];
    for (let a = 0; a < 4; a++) { f[2 * e + a] += fe[a]; for (let b = 0; b < 4; b++) Kd[2 * e + a][2 * e + b] += ke[a][b]; }
  }
  for (const [n, P, C = 0] of noktaYuk) { f[2 * n] += P; f[2 * n + 1] += C; }
  const F0 = Float64Array.from(f);
  const K = new BantMatris(ndof, 3);
  for (let i = 0; i < ndof; i++) for (let j = i; j <= Math.min(ndof - 1, i + 3); j++) K.koy(i, j, Kd[i][j]);
  const sabit = mesnetler.flatMap(([n, tur]) => DESTEK[tur].flatMap((s, k) => (s ? [[2 * n + k, 0]] : [])));
  sinirUygula(K, f, sabit);
  const d = K.cholesky().coz(f);
  const tepkiler = mesnetler.map(([n]) => [n, ...[0, 1].map(k => Kd[2 * n + k].reduce((t, v, j) => t + v * d[j], 0) - F0[2 * n + k])]);
  /* eleman uç kuvvetleri: fₑ = kₑ dₑ − f_eşdeğer */
  const uc = Array.from({ length: ne }, (_, e) => {
    const L = x[e + 1] - x[e], ke = kirisK(EI, L), q = -wEl[e];
    const de = [d[2 * e], d[2 * e + 1], d[2 * e + 2], d[2 * e + 3]];
    const feq = [q * L / 2, q * L * L / 12, q * L / 2, -q * L * L / 12];
    return ke.map((r, a) => r.reduce((t, v, b) => t + v * de[b], 0) - feq[a]);
  });
  /* uclar: her elemanın iki ucu da yazılır — tekil yükte V sıçraması diyagramda dikey görünür (x yinelenir) */
  function ornekle(n = 20, { uclar = false } = {}) {
    const out = [];
    for (let e = 0; e < ne; e++) {
      const L = x[e + 1] - x[e], q = -wEl[e], [F1, C1] = uc[e];
      const v1 = d[2 * e], t1 = d[2 * e + 1], v2 = d[2 * e + 2], t2 = d[2 * e + 3];
      for (let k = 0; k <= n; k++) {
        if (e > 0 && k === 0 && !uclar) continue;
        const s = k / n, xi = s * L;
        const H = [1 - 3 * s * s + 2 * s ** 3, L * (s - 2 * s * s + s ** 3), 3 * s * s - 2 * s ** 3, L * (-s * s + s ** 3)];
        /* Hermite + yayılı yükün ankastre-ankastre özel çözümü (q x²(L−x)²/24EI): eleman içinde kesin */
        const v = H[0] * v1 + H[1] * t1 + H[2] * v2 + H[3] * t2 + q * xi * xi * (L - xi) ** 2 / (24 * EI);
        out.push({ x: x[e] + xi, v, V: F1 + q * xi, M: F1 * xi + q * xi * xi / 2 - C1 });
      }
    }
    return out;
  }
  return { d, v: Array.from({ length: nd }, (_, i) => d[2 * i]), theta: Array.from({ length: nd }, (_, i) => d[2 * i + 1]), tepkiler, ornekle };
}

/** Simetrik yoğun matrisin özdeğerleri (Jacobi dönmeleri) → { deger, vektor (sütunlar) }. */
export function jacobiOzdeger(A0, { tol = 1e-12, enCok = 100 } = {}) {
  const n = A0.length, A = A0.map(r => Float64Array.from(r)), V = Array.from({ length: n }, (_, i) => Float64Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)));
  for (let tur = 0; tur < enCok; tur++) {
    let dis = 0;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) dis += A[p][q] ** 2;
    if (dis < tol * tol) break;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
      if (Math.abs(A[p][q]) < 1e-300) continue;
      const th = (A[q][q] - A[p][p]) / (2 * A[p][q]);
      const t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
      for (let k = 0; k < n; k++) { const akp = A[k][p], akq = A[k][q]; A[k][p] = c * akp - s * akq; A[k][q] = s * akp + c * akq; }
      for (let k = 0; k < n; k++) { const apk = A[p][k], aqk = A[q][k]; A[p][k] = c * apk - s * aqk; A[q][k] = s * apk + c * aqk; }
      for (let k = 0; k < n; k++) { const vkp = V[k][p], vkq = V[k][q]; V[k][p] = c * vkp - s * vkq; V[k][q] = s * vkp + c * vkq; }
    }
  }
  const sira = Array.from({ length: n }, (_, i) => i).sort((i, j) => A[i][i] - A[j][j]);
  return { deger: sira.map(i => A[i][i]), vektor: sira.map(i => V.map(r => r[i])) };
}

/**
 * Kiriş serbest titreşimi: K φ = ω² M φ (tutarlı kütle). M = LLᵀ ile standart biçime indirgenir.
 * Dönen: [{ f (Hz), omega, bicim: [{x, v}] (en büyük |v| = 1) }] — ilk `kip` tanesi.
 */
export function kirisModal({ x, EI, rhoA, mesnetler, kip = 3 }) {
  const nd = x.length, ndof = 2 * nd;
  const K = Array.from({ length: ndof }, () => new Float64Array(ndof)), M = Array.from({ length: ndof }, () => new Float64Array(ndof));
  for (let e = 0; e < nd - 1; e++) {
    const L = x[e + 1] - x[e], ke = kirisK(EI, L), me = kirisM(rhoA, L);
    for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) { K[2 * e + a][2 * e + b] += ke[a][b]; M[2 * e + a][2 * e + b] += me[a][b]; }
  }
  return genelOzdeger(K, M, sabitKume(mesnetler, ndof), kip).map(({ lam, phi }) => ({
    omega: Math.sqrt(lam), f: Math.sqrt(lam) / (2 * Math.PI), bicim: bicimNormla(x, phi),
  }));
}

/** Mesnet listesinden sabit serbestlik kümesi (kiriş: düğüm başına v, θ). 'serbest' hiçbirini tutmaz. */
const sabitKume = (mesnetler, ndof) => new Set(mesnetler.flatMap(([n, tur]) => (DESTEK[tur] ?? [0, 0]).flatMap((s, k) => (s ? [2 * n + k] : []))));
/** Biçimi en büyük |v| = 1 olacak, en büyük genlik pozitif olacak biçimde normlar. */
function bicimNormla(x, phi) {
  const v = x.map((_, i) => phi[2 * i]);
  const enB = Math.max(...v.map(Math.abs)) || 1;
  const isaret = v.reduce((a, b) => (Math.abs(b) > Math.abs(a) ? b : a), 0) < 0 ? -1 : 1;
  return x.map((xx, i) => ({ x: xx, v: isaret * v[i] / enB }));
}

/**
 * Genelleştirilmiş simetrik özdeğer: A φ = λ B φ (B pozitif tanımlı, sabit serbestlikler atılır).
 * B = L Lᵀ ile standart biçime (C = L⁻¹ A L⁻ᵀ) indirgenir, Jacobi ile çözülür. Dönen ilk `kip` çift, artan λ.
 */
export function genelOzdeger(A, B, sabit, kip) {
  const ndof = A.length, serbest = Array.from({ length: ndof }, (_, i) => i).filter(i => !sabit.has(i)), m = serbest.length;
  const Ar = serbest.map(i => serbest.map(j => A[i][j])), Br = serbest.map(i => serbest.map(j => B[i][j]));
  const Lm = Array.from({ length: m }, () => new Float64Array(m));
  for (let i = 0; i < m; i++) for (let j = 0; j <= i; j++) {
    let s = Br[i][j];
    for (let k = 0; k < j; k++) s -= Lm[i][k] * Lm[j][k];
    if (i === j && !(s > 0)) throw new Error('fem: özdeğer — sağ taraf matrisi pozitif tanımlı değil');
    Lm[i][j] = i === j ? Math.sqrt(s) : s / Lm[j][j];
  }
  const ileri = (b) => { const y = new Float64Array(m); for (let i = 0; i < m; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= Lm[i][k] * y[k]; y[i] = s / Lm[i][i]; } return y; };
  const geri = (b) => { const y = new Float64Array(m); for (let i = m - 1; i >= 0; i--) { let s = b[i]; for (let k = i + 1; k < m; k++) s -= Lm[k][i] * y[k]; y[i] = s / Lm[i][i]; } return y; };
  /* C = L⁻¹ A L⁻ᵀ: satırlara L⁻¹, sonra devriğine yine L⁻¹ */
  const X = Ar.map(r => ileri(r));
  const ALt = Array.from({ length: m }, (_, i) => X.map(r => r[i]));
  const C = ALt.map(r => Array.from(ileri(r)));
  for (let i = 0; i < m; i++) for (let j = i + 1; j < m; j++) { const v = (C[i][j] + C[j][i]) / 2; C[i][j] = C[j][i] = v; }
  const { deger, vektor } = jacobiOzdeger(C);
  return deger.slice(0, kip).map((lam, k) => {
    const phiR = geri(vektor[k]), phi = new Float64Array(ndof);
    serbest.forEach((dof, i) => { phi[dof] = phiR[i]; });
    return { lam, phi };
  });
}

/**
 * Kolon burkulması (Euler–Bernoulli, doğrusal kararlılık): K φ = P K_G φ, K_G birim basınç için tutarlı
 * geometrik rijitlik (1/30L)[36 3L −36 3L; 3L 4L² −3L −L²; …]. mesnetler: [[düğüm, 'ankastre'|'mafsal'|'serbest']].
 * Dönen: [{ P (N), bicim: [{x, v}] }] — ilk `kip` tanesi.
 */
export function kirisBurkulma({ x, EI, mesnetler, kip = 2 }) {
  const nd = x.length, ndof = 2 * nd;
  const K = Array.from({ length: ndof }, () => new Float64Array(ndof)), KG = Array.from({ length: ndof }, () => new Float64Array(ndof));
  for (let e = 0; e < nd - 1; e++) {
    const L = x[e + 1] - x[e], ke = kirisK(EI, L), c = 1 / (30 * L);
    const kg = [[36, 3 * L, -36, 3 * L], [3 * L, 4 * L * L, -3 * L, -L * L], [-36, -3 * L, 36, -3 * L], [3 * L, -L * L, -3 * L, 4 * L * L]];
    for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) { K[2 * e + a][2 * e + b] += ke[a][b]; KG[2 * e + a][2 * e + b] += c * kg[a][b]; }
  }
  return genelOzdeger(K, KG, sabitKume(mesnetler, ndof), kip).map(({ lam, phi }) => ({ P: lam, bicim: bicimNormla(x, phi) }));
}

/* ══ 2B çerçeve (eksenel + eğilme) ═════════════════════════════════════ */

/**
 * dugumler: [[x, y]]; elemanlar: [[i, j, EA, EI, q?]] (q: yerel dik yayılı yük, N/m, + yerel y);
 * mesnetler: [[düğüm, ux, uy, θ]] (1 = tutulu); yukler: [[düğüm, Fx, Fy, M]].
 * Dönen: u (düğüm başına ux, uy, θ), uc (eleman başına yerel uç kuvvetleri [N1, V1, M1, N2, V2, M2]),
 *        moment(e, ξ) eleman boyunca iç moment (ξ ∈ [0, L], yerel y'ye göre sarkma +), tepkiler [[düğüm, Rx, Ry, M]].
 */
export function cerceveCoz({ dugumler, elemanlar, mesnetler, yukler = [] }) {
  const nd = dugumler.length, ndof = 3 * nd;
  const K = Array.from({ length: ndof }, () => new Float64Array(ndof)), F = new Float64Array(ndof);
  const geo = elemanlar.map(([i, j, EA, EI, q = 0]) => {
    const dx = dugumler[j][0] - dugumler[i][0], dy = dugumler[j][1] - dugumler[i][1], L = Math.hypot(dx, dy), c = dx / L, s = dy / L;
    const a = EA / L, b = EI / L ** 3;
    const kl = [
      [a, 0, 0, -a, 0, 0],
      [0, 12 * b, 6 * L * b, 0, -12 * b, 6 * L * b],
      [0, 6 * L * b, 4 * L * L * b, 0, -6 * L * b, 2 * L * L * b],
      [-a, 0, 0, a, 0, 0],
      [0, -12 * b, -6 * L * b, 0, 12 * b, -6 * L * b],
      [0, 6 * L * b, 2 * L * L * b, 0, -6 * L * b, 4 * L * L * b],
    ];
    const T = [[c, s, 0, 0, 0, 0], [-s, c, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0], [0, 0, 0, c, s, 0], [0, 0, 0, -s, c, 0], [0, 0, 0, 0, 0, 1]];
    const fSabit = [0, q * L / 2, q * L * L / 12, 0, q * L / 2, -q * L * L / 12];   // yerel eşdeğer düğüm yükü
    return { i, j, L, c, s, kl, T, fSabit, q };
  });
  const carp = (A, B) => A.map(r => B[0].map((_, k) => r.reduce((t, v, m) => t + v * B[m][k], 0)));
  const devrik = A => A[0].map((_, k) => A.map(r => r[k]));
  for (const e of geo) {
    const kg = carp(devrik(e.T), carp(e.kl, e.T)), dof = [3 * e.i, 3 * e.i + 1, 3 * e.i + 2, 3 * e.j, 3 * e.j + 1, 3 * e.j + 2];
    const fg = devrik(e.T).map(r => r.reduce((t, v, m) => t + v * e.fSabit[m], 0));
    for (let a = 0; a < 6; a++) { F[dof[a]] += fg[a]; for (let b = 0; b < 6; b++) K[dof[a]][dof[b]] += kg[a][b]; }
  }
  for (const [n, fx, fy, M = 0] of yukler) { F[3 * n] += fx; F[3 * n + 1] += fy; F[3 * n + 2] += M; }
  const F0 = Float64Array.from(F), bw = Math.max(5, ...geo.map(e => 3 * Math.abs(e.j - e.i) + 2));
  const KB = new BantMatris(ndof, bw);
  for (let i = 0; i < ndof; i++) for (let j = i; j <= Math.min(ndof - 1, i + bw); j++) KB.koy(i, j, K[i][j]);
  const sabit = mesnetler.flatMap(([n, ...t]) => t.flatMap((v, k) => (v ? [[3 * n + k, 0]] : [])));
  sinirUygula(KB, F, sabit);
  const u = KB.cholesky().coz(F);
  const uc = geo.map(e => {
    const dg = [3 * e.i, 3 * e.i + 1, 3 * e.i + 2, 3 * e.j, 3 * e.j + 1, 3 * e.j + 2].map(k => u[k]);
    const dl = e.T.map(r => r.reduce((t, v, m) => t + v * dg[m], 0));
    return e.kl.map((r, a) => r.reduce((t, v, b) => t + v * dl[b], 0) - e.fSabit[a]);
  });
  const moment = (k, xi) => { const [, V1, M1] = uc[k]; return V1 * xi + geo[k].q * xi * xi / 2 - M1; };
  const tepkiler = mesnetler.map(([n]) => [n, ...[0, 1, 2].map(k => K[3 * n + k].reduce((t, v, m) => t + v * u[m], 0) - F0[3 * n + k])]);
  return { u, uc, moment, tepkiler, geo };
}

/** cos βL · cosh βL + 1 = 0 köklerini ikiye bölmeyle bul (konsol titreşimi). */
export function konsolBetaL(n = 3) {
  const f = b => Math.cos(b) * Math.cosh(b) + 1;
  const kok = [];
  for (let k = 0; kok.length < n; k++) {
    let lo = (k + 0.5) * Math.PI - Math.PI / 2 + 1e-9, hi = (k + 0.5) * Math.PI + Math.PI / 2;
    if (k === 0) { lo = 1; hi = 3; }
    if (f(lo) * f(hi) > 0) continue;
    for (let i = 0; i < 200; i++) { const m = (lo + hi) / 2; (f(lo) * f(m) <= 0) ? (hi = m) : (lo = m); }
    const r = (lo + hi) / 2;
    if (!kok.some(q => Math.abs(q - r) < 1e-6)) kok.push(r);
  }
  return kok;
}
