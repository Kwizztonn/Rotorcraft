/* ml-hesap.mjs — ML sayfalarının ortak sayısal çekirdeği (DOM yok, saat yok, Math.random yok).

   Sayfalar gösterdiklerini gerçekten hesaplar: spektral evrişim FFT ile, PCA özdeğer
   ayrışımıyla, otokodlayıcı geri yayılım + Adam ile. Burada olan her şey node'da da
   koşar; scripts/validate-ml-cekirdek.mjs her işlevi kapalı biçimli bir sonuca karşı
   sınar.

   Dizi düzeni: matrisler satır öncelikli Float64Array, boyutu ayrı taşınır
   ({ v, r, c }). Küçük boyutlar için yazıldı (n ≤ ~4096), GPU yok. */

/* ───────────── tohumlu rastgelelik ───────────── */

/** mulberry32 — aynı tohum, aynı dizi. [0,1) döner. */
export function tohumlu(seed = 1) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Box–Muller ile standart normal üreteci (tohumlu). */
export function normalUretec(seed = 1) {
  const r = tohumlu(seed);
  let yedek = null;
  return () => {
    if (yedek !== null) { const y = yedek; yedek = null; return y; }
    let u = 0, v = 0;
    while (u <= 1e-12) u = r();
    v = r();
    const m = Math.sqrt(-2 * Math.log(u));
    yedek = m * Math.sin(2 * Math.PI * v);
    return m * Math.cos(2 * Math.PI * v);
  };
}

/* ───────────── matris ───────────── */

export const matris = (r, c, v = null) => ({ r, c, v: v ? Float64Array.from(v) : new Float64Array(r * c) });

export function carp(A, B) {
  if (A.c !== B.r) throw new Error(`boyut: ${A.r}×${A.c} · ${B.r}×${B.c}`);
  const C = matris(A.r, B.c);
  for (let i = 0; i < A.r; i++) {
    for (let k = 0; k < A.c; k++) {
      const a = A.v[i * A.c + k];
      if (a === 0) continue;
      const bo = k * B.c, co = i * C.c;
      for (let j = 0; j < B.c; j++) C.v[co + j] += a * B.v[bo + j];
    }
  }
  return C;
}

export function devrik(A) {
  const T = matris(A.c, A.r);
  for (let i = 0; i < A.r; i++) for (let j = 0; j < A.c; j++) T.v[j * A.r + i] = A.v[i * A.c + j];
  return T;
}

/* ───────────── FFT ───────────── */

/** Yerinde radix-2 karmaşık FFT. n 2'nin kuvveti. ters=true → normalize edilmiş ters dönüşüm. */
export function fft(re, im, ters = false) {
  const n = re.length;
  if (n & (n - 1)) throw new Error('fft: n 2nin kuvveti olmalı');
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const a = (ters ? 2 : -2) * Math.PI / len;
    const wr = Math.cos(a), wi = Math.sin(a);
    for (let i = 0; i < n; i += len) {
      let cr = 1, ci = 0;
      for (let k = 0; k < len / 2; k++) {
        const ur = re[i + k], ui = im[i + k];
        const xr = re[i + k + len / 2], xi = im[i + k + len / 2];
        const vr = xr * cr - xi * ci, vi = xr * ci + xi * cr;
        re[i + k] = ur + vr; im[i + k] = ui + vi;
        re[i + k + len / 2] = ur - vr; im[i + k + len / 2] = ui - vi;
        const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
  if (ters) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
}

/** Gerçek sinyalin spektrumu: { re, im } (uzunluk n). */
export function spektrum(x) {
  const re = Float64Array.from(x), im = new Float64Array(x.length);
  fft(re, im);
  return { re, im };
}

/** Frekans indeksi k (0..n-1) → işaretli dalga sayısı (−n/2..n/2−1). */
export const dalgaSayisi = (k, n) => (k <= n / 2 ? k : k - n);

/**
 * FNO spektral evrişimi (1B): û_k ← R_k · û_k, |k| ≤ modlar; geri kalan modlar sıfırlanır.
 * R: { re, im } uzunluğu modlar+1 (k = 0..modlar; negatif k eşlenik simetriyle).
 * Dönen: gerçek uzay çıktısı (Float64Array) ve kullanılan spektrum (çizim için).
 */
export function spektralEvrisim(x, R, modlar) {
  const n = x.length;
  const { re, im } = spektrum(x);
  const ore = new Float64Array(n), oim = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    const s = dalgaSayisi(k, n), m = Math.abs(s);
    if (m > modlar) continue;
    let rr = R.re[m], ri = R.im[m];
    if (s < 0) ri = -ri; // eşlenik: gerçek çıktı
    ore[k] = re[k] * rr - im[k] * ri;
    oim[k] = re[k] * ri + im[k] * rr;
  }
  const girdiSpektrum = { re: Float64Array.from(re), im: Float64Array.from(im) };
  const cikisSpektrum = { re: Float64Array.from(ore), im: Float64Array.from(oim) };
  fft(ore, oim, true);
  return { y: ore, girdiSpektrum, cikisSpektrum };
}

/** 2B FFT (satır sonra sütun), nx, ny 2'nin kuvveti. Yerinde. */
export function fft2(re, im, nx, ny, ters = false) {
  const rr = new Float64Array(nx), ri = new Float64Array(nx);
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) { rr[i] = re[j * nx + i]; ri[i] = im[j * nx + i]; }
    fft(rr, ri, ters);
    for (let i = 0; i < nx; i++) { re[j * nx + i] = rr[i]; im[j * nx + i] = ri[i]; }
  }
  const cr = new Float64Array(ny), ci = new Float64Array(ny);
  for (let i = 0; i < nx; i++) {
    for (let j = 0; j < ny; j++) { cr[j] = re[j * nx + i]; ci[j] = im[j * nx + i]; }
    fft(cr, ci, ters);
    for (let j = 0; j < ny; j++) { re[j * nx + i] = cr[j]; im[j * nx + i] = ci[j]; }
  }
}

/* ───────────── simetrik özdeğer (Jacobi) ve PCA ───────────── */

/**
 * Simetrik n×n matrisin tüm özdeğer/özvektörleri (döngüsel Jacobi).
 * Dönen: { degerler (azalan), vektorler: n×n, sütun i = i. özvektör }.
 */
export function simetrikOzayrisim(S, { tolerans = 1e-12, enCokTur = 100 } = {}) {
  const n = S.r;
  const A = Float64Array.from(S.v);
  const V = new Float64Array(n * n);
  for (let i = 0; i < n; i++) V[i * n + i] = 1;
  for (let tur = 0; tur < enCokTur; tur++) {
    let kosegenDisi = 0;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) kosegenDisi += A[p * n + q] ** 2;
    if (kosegenDisi < tolerans) break;
    for (let p = 0; p < n; p++) {
      for (let q = p + 1; q < n; q++) {
        const apq = A[p * n + q];
        if (Math.abs(apq) < 1e-300) continue;
        const app = A[p * n + p], aqq = A[q * n + q];
        const teta = (aqq - app) / (2 * apq);
        const t = Math.sign(teta || 1) / (Math.abs(teta) + Math.sqrt(teta * teta + 1));
        const c = 1 / Math.sqrt(t * t + 1), s = t * c;
        for (let k = 0; k < n; k++) {
          const akp = A[k * n + p], akq = A[k * n + q];
          A[k * n + p] = c * akp - s * akq;
          A[k * n + q] = s * akp + c * akq;
        }
        for (let k = 0; k < n; k++) {
          const apk = A[p * n + k], aqk = A[q * n + k];
          A[p * n + k] = c * apk - s * aqk;
          A[q * n + k] = s * apk + c * aqk;
        }
        for (let k = 0; k < n; k++) {
          const vkp = V[k * n + p], vkq = V[k * n + q];
          V[k * n + p] = c * vkp - s * vkq;
          V[k * n + q] = s * vkp + c * vkq;
        }
      }
    }
  }
  const sira = [...Array(n).keys()].sort((a, b) => A[b * n + b] - A[a * n + a]);
  const degerler = Float64Array.from(sira.map((i) => A[i * n + i]));
  const vektorler = matris(n, n);
  sira.forEach((src, dst) => {
    // işaret sabitleme: en büyük mutlak bileşen pozitif (deterministik çizim)
    let enb = 0;
    for (let k = 0; k < n; k++) if (Math.abs(V[k * n + src]) > Math.abs(V[enb * n + src])) enb = k;
    const isaret = V[enb * n + src] < 0 ? -1 : 1;
    for (let k = 0; k < n; k++) vektorler.v[k * n + dst] = isaret * V[k * n + src];
  });
  return { degerler, vektorler };
}

/**
 * PCA. X: m örnek × d öznitelik. k bileşen.
 * Dönen: ortalama (d), bilesenler (k×d, satır = bileşen), varyans (k), oran (k),
 *        izdusum(x) → k katsayı, geriKur(z) → d.
 */
export function pca(X, k = 2) {
  const { r: m, c: d } = X;
  const ort = new Float64Array(d);
  for (let i = 0; i < m; i++) for (let j = 0; j < d; j++) ort[j] += X.v[i * d + j] / m;
  const C = matris(d, d);
  for (let i = 0; i < m; i++) {
    for (let a = 0; a < d; a++) {
      const xa = X.v[i * d + a] - ort[a];
      for (let b = a; b < d; b++) C.v[a * d + b] += xa * (X.v[i * d + b] - ort[b]);
    }
  }
  for (let a = 0; a < d; a++) for (let b = a; b < d; b++) { C.v[a * d + b] /= (m - 1); C.v[b * d + a] = C.v[a * d + b]; }
  const { degerler, vektorler } = simetrikOzayrisim(C);
  const toplam = degerler.reduce((s, x) => s + Math.max(0, x), 0) || 1;
  const bilesenler = matris(k, d);
  for (let i = 0; i < k; i++) for (let j = 0; j < d; j++) bilesenler.v[i * d + j] = vektorler.v[j * d + i];
  const varyans = Float64Array.from(degerler.slice(0, k));
  const oran = Float64Array.from(varyans, (x) => Math.max(0, x) / toplam);
  const tumOran = Float64Array.from(degerler, (x) => Math.max(0, x) / toplam);
  const izdusum = (x) => {
    const z = new Float64Array(k);
    for (let i = 0; i < k; i++) { let s = 0; for (let j = 0; j < d; j++) s += (x[j] - ort[j]) * bilesenler.v[i * d + j]; z[i] = s; }
    return z;
  };
  const geriKur = (z, kac = k) => {
    const x = Float64Array.from(ort);
    for (let i = 0; i < Math.min(kac, k); i++) for (let j = 0; j < d; j++) x[j] += z[i] * bilesenler.v[i * d + j];
    return x;
  };
  return { ortalama: ort, bilesenler, varyans, oran, tumOran, tumDegerler: degerler, izdusum, geriKur };
}

/* ───────────── küçük MLP: ileri, geri, Adam ───────────── */

export const AKTIVASYON = {
  dogrusal: { f: (x) => x, d: () => 1 },
  tanh: { f: Math.tanh, d: (x, y) => 1 - y * y },
  relu: { f: (x) => (x > 0 ? x : 0), d: (x) => (x > 0 ? 1 : 0) },
  gelu: {
    f: (x) => 0.5 * x * (1 + Math.tanh(0.7978845608 * (x + 0.044715 * x * x * x))),
    d: (x) => {
      const u = 0.7978845608 * (x + 0.044715 * x * x * x), t = Math.tanh(u);
      return 0.5 * (1 + t) + 0.5 * x * (1 - t * t) * 0.7978845608 * (1 + 3 * 0.044715 * x * x);
    },
  },
  sin: { f: Math.sin, d: (x) => Math.cos(x) },
};

/**
 * Tam bağlı ağ. katmanlar: [girdi, gizli..., cikti]; aktivasyonlar: her geçiş için ad
 * (son katman genellikle 'dogrusal'). Xavier/He başlatma, tohumlu.
 */
export function mlpKur(katmanlar, aktivasyonlar, seed = 7) {
  const nrm = normalUretec(seed);
  const W = [], b = [];
  for (let l = 0; l < katmanlar.length - 1; l++) {
    const nIn = katmanlar[l], nOut = katmanlar[l + 1];
    const akt = aktivasyonlar[l] || 'dogrusal';
    const olcek = akt === 'relu' || akt === 'gelu' ? Math.sqrt(2 / nIn) : Math.sqrt(1 / nIn);
    W.push(Float64Array.from({ length: nIn * nOut }, () => nrm() * olcek));
    b.push(new Float64Array(nOut));
  }
  return { katmanlar: [...katmanlar], aktivasyonlar: [...aktivasyonlar], W, b };
}

/** İleri geçiş; tum=true ise her katmanın ön/son aktivasyonlarını döner. */
export function mlpIleri(ag, x, tum = false) {
  let a = Float64Array.from(x);
  const onler = [], sonlar = [a];
  for (let l = 0; l < ag.W.length; l++) {
    const nIn = ag.katmanlar[l], nOut = ag.katmanlar[l + 1];
    const z = new Float64Array(nOut);
    const Wl = ag.W[l];
    for (let o = 0; o < nOut; o++) {
      let s = ag.b[l][o];
      for (let i = 0; i < nIn; i++) s += Wl[o * nIn + i] * a[i];
      z[o] = s;
    }
    const f = AKTIVASYON[ag.aktivasyonlar[l] || 'dogrusal'].f;
    const y = Float64Array.from(z, f);
    onler.push(z); sonlar.push(y); a = y;
  }
  return tum ? { y: a, onler, sonlar } : a;
}

/** Adam iyileyicisi durumu. */
export function adamKur(ag, { oran = 1e-3, b1 = 0.9, b2 = 0.999, eps = 1e-8 } = {}) {
  const sifirla = (arr) => arr.map((t) => new Float64Array(t.length));
  return { oran, b1, b2, eps, t: 0, mW: sifirla(ag.W), vW: sifirla(ag.W), mb: sifirla(ag.b), vb: sifirla(ag.b) };
}

/**
 * Bir mini-yığın üzerinde ortalama kare hata ile bir Adam adımı.
 * X: girdi dizileri, Y: hedef dizileri. Dönen: yığın MSE (adım öncesi).
 */
export function mlpAdim(ag, adam, X, Y) {
  const L = ag.W.length;
  const gW = ag.W.map((w) => new Float64Array(w.length));
  const gb = ag.b.map((v) => new Float64Array(v.length));
  let kayip = 0;
  for (let n = 0; n < X.length; n++) {
    const { y, onler, sonlar } = mlpIleri(ag, X[n], true);
    let delta = new Float64Array(y.length);
    for (let o = 0; o < y.length; o++) {
      const e = y[o] - Y[n][o];
      kayip += e * e;
      delta[o] = (2 * e) / (y.length * X.length);
    }
    for (let l = L - 1; l >= 0; l--) {
      const nIn = ag.katmanlar[l], nOut = ag.katmanlar[l + 1];
      const akt = AKTIVASYON[ag.aktivasyonlar[l] || 'dogrusal'];
      const z = onler[l], yl = sonlar[l + 1], a = sonlar[l];
      for (let o = 0; o < nOut; o++) delta[o] *= akt.d(z[o], yl[o]);
      const Wl = ag.W[l];
      const onceki = new Float64Array(nIn);
      for (let o = 0; o < nOut; o++) {
        const d = delta[o];
        gb[l][o] += d;
        const ofs = o * nIn;
        for (let i = 0; i < nIn; i++) { gW[l][ofs + i] += d * a[i]; onceki[i] += Wl[ofs + i] * d; }
      }
      delta = onceki;
    }
  }
  adam.t++;
  const { oran, b1, b2, eps } = adam;
  const d1 = 1 - b1 ** adam.t, d2 = 1 - b2 ** adam.t;
  const guncelle = (p, g, m, v) => {
    for (let i = 0; i < p.length; i++) {
      m[i] = b1 * m[i] + (1 - b1) * g[i];
      v[i] = b2 * v[i] + (1 - b2) * g[i] * g[i];
      p[i] -= (oran * (m[i] / d1)) / (Math.sqrt(v[i] / d2) + eps);
    }
  };
  for (let l = 0; l < L; l++) { guncelle(ag.W[l], gW[l], adam.mW[l], adam.vW[l]); guncelle(ag.b[l], gb[l], adam.mb[l], adam.vb[l]); }
  return kayip / (X.length * Y[0].length);
}

/** Ağı düz JSON'a çevirir / geri yükler (ön-eğitilmiş ağırlıklar dosyada taşınır). */
export const mlpJson = (ag) => ({ katmanlar: ag.katmanlar, aktivasyonlar: ag.aktivasyonlar, W: ag.W.map((w) => Array.from(w, (x) => +x.toPrecision(7))), b: ag.b.map((v) => Array.from(v, (x) => +x.toPrecision(7))) });
export const mlpYukle = (j) => ({ katmanlar: j.katmanlar, aktivasyonlar: j.aktivasyonlar, W: j.W.map((w) => Float64Array.from(w)), b: j.b.map((v) => Float64Array.from(v)) });

/** Bir ağın tek bir katman çıktısına kadar ileri geçişi (otokodlayıcı kodu için). */
export function mlpKatmanaKadar(ag, x, sonKatman) {
  const { sonlar } = mlpIleri(ag, x, true);
  return sonlar[sonKatman];
}

/* ───────────── istatistik ───────────── */

export function ortalamaKareHata(a, b) {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += (a[i] - b[i]) ** 2;
  return s / a.length;
}

export function goreliL2(tahmin, gercek) {
  let n = 0, d = 0;
  for (let i = 0; i < gercek.length; i++) { n += (tahmin[i] - gercek[i]) ** 2; d += gercek[i] ** 2; }
  return Math.sqrt(n / (d || 1));
}

export function aralik(dizi) {
  let lo = Infinity, hi = -Infinity;
  for (const x of dizi) { if (x < lo) lo = x; if (x > hi) hi = x; }
  return [lo, hi];
}
