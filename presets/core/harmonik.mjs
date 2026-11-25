/* harmonik.mjs — Legendre polinomları ve küresel harmonikler (saf, three'siz, DOM'suz; Node'da sınanır).

   Neden ayrı çekirdek: gravity_field gibi sahneler katsayıları RASTGELE (Kaula) seçince her derece
   bütün m'lerin rastgele karışımı olur ve görüntü simetrisiz bir lekeye döner. Tek bir P_l ya da Y_lm
   ise kesin simetriktir: P_l(−x) = (−1)^l P_l(x), Y_lm boylamda cos mφ / sin mφ ile 2m düğüm meridyeni,
   enlemde l − |m| düğüm paraleli taşır. Bu modül o kesin nesneleri verir; sahneler yalnız çizer.

   TANIMLAR (kaynak: Abramowitz & Stegun §8 ve §22; DLMF §14.7, §14.30 — bellekten, formüller
   scripts/validate-harmonik.mjs'te kapalı biçimlere karşı sınanır):
   • P_l(x): Bonnet özyinelemesi (l+1)P_{l+1} = (2l+1) x P_l − l P_{l−1}, P_0 = 1, P_1 = x.
   • P_l^m(x) (bağlı Legendre, Condon–Shortley fazı (−1)^m DAHİL, DLMF 14.7.10 ile aynı):
       P_m^m = (−1)^m (2m−1)!! (1−x²)^{m/2};  P_{m+1}^m = x (2m+1) P_m^m;
       (l−m) P_l^m = x (2l−1) P_{l−1}^m − (l+m−1) P_{l−2}^m.
   • Ortonormal karmaşık Y_l^m(θ,φ) = N_lm P_l^m(cos θ) e^{imφ},  N_lm = √((2l+1)/(4π) · (l−m)!/(l+m)!).
   • GERÇEK küresel harmonik (fizik/kimya geleneği, Condon–Shortley fazı geri alınmış):
       m > 0 : √2 N_lm P_l^m(cos θ) cos mφ · (−1)^m
       m = 0 : N_l0 P_l(cos θ)
       m < 0 : √2 N_l|m| P_l^|m|(cos θ) sin |m|φ · (−1)^m
     ∫ Y_lm Y_l'm' dΩ = δδ (birim kürede ortonormal).
   • Jeodezi (4π) normalizasyonu: P̄_lm = √((2 − δ_m0)(2l+1)(l−m)!/(l+m)!) · |P_l^m|  (CS fazsız) ⇒
       (1/4π) ∫ (P̄_lm cos mφ)² dΩ = 1.  core/gravity-model'in legendreNormalized'ı ile aynı (sınanır).
   • Toplama teoremi: Σ_m Y_lm(a) Y_lm(b) = (2l+1)/(4π) P_l(cos γ) — gerçek tabanda da geçerli.
   • Üretici fonksiyon: 1/√(1 − 2xt + t²) = Σ P_l(x) t^l  (|t| < 1) — çok kutuplu açılım.

   θ: kutup uzaklığı (colatitude, 0 = kuzey kutbu), φ: boylam. Enlem kullanan çağıran cos θ = sin(enlem) verir. */

const PI4 = 4 * Math.PI;

/* ── faktöriyel oranı (l−m)!/(l+m)! — taşmasız ── */
export function faktoriyelOrani(l, m) {
  let r = 1; for (let k = l - m + 1; k <= l + m; k++) r /= k; return r;
}

/** P_0..P_L(x) dizisi (Bonnet). */
export function legendreDizi(L, x) {
  const P = new Float64Array(L + 1); P[0] = 1; if (L >= 1) P[1] = x;
  for (let l = 1; l < L; l++) P[l + 1] = ((2 * l + 1) * x * P[l] - l * P[l - 1]) / (l + 1);
  return P;
}
/** Tek P_l(x). */
export function legendreP(l, x) { return legendreDizi(l, x)[l]; }

/** P_l'(x) — (1−x²)P_l' = l (P_{l−1} − x P_l); uçlarda P_l'(±1) = (±1)^{l+1} l(l+1)/2. */
export function legendreTurev(l, x) {
  if (l === 0) return 0;
  if (Math.abs(1 - x * x) < 1e-14) return (x > 0 ? 1 : (l % 2 ? 1 : -1)) * l * (l + 1) / 2;
  const P = legendreDizi(l, x); return l * (P[l - 1] - x * P[l]) / (1 - x * x);
}

/** P_l'nin TAM SAYI kesirli katsayıları: P_l(x) = Σ_k (pay_k / payda) x^k. Rodrigues/açık biçim:
    P_l(x) = 2^{−l} Σ_{j=0}^{⌊l/2⌋} (−1)^j C(l,j) C(2l−2j, l) x^{l−2j}. Döner { pay: number[l+1], payda }. */
export function legendreKatsayilari(l) {
  const C = (n, k) => { let r = 1; for (let i = 1; i <= k; i++) r = r * (n - k + i) / i; return Math.round(r); };
  const pay = new Array(l + 1).fill(0);
  for (let j = 0; j <= Math.floor(l / 2); j++) pay[l - 2 * j] = (j % 2 ? -1 : 1) * C(l, j) * C(2 * l - 2 * j, l);
  let payda = 2 ** l; const ebob = (a, b) => b ? ebob(b, a % b) : Math.abs(a);
  let g = payda; for (const p of pay) if (p) g = ebob(g, p); return { pay: pay.map(p => p / g), payda: payda / g };
}

/** P_l'nin l sıfırı ve Gauss–Legendre ağırlıkları (Newton, Chebyshev başlangıcı). Artan sırada. */
export function gaussLegendre(n) {
  const x = new Float64Array(n), w = new Float64Array(n);
  for (let i = 0; i < Math.ceil(n / 2); i++) {
    let z = Math.cos(Math.PI * (i + 0.75) / (n + 0.5)), dp = 0;
    for (let it = 0; it < 100; it++) {
      const P = legendreDizi(n, z); dp = n * (z * P[n] - P[n - 1]) / (z * z - 1);
      const dz = P[n] / dp; z -= dz; if (Math.abs(dz) < 1e-15) break;
    }
    const P = legendreDizi(n, z); dp = n * (z * P[n] - P[n - 1]) / (z * z - 1);
    x[i] = -z; x[n - 1 - i] = z; w[i] = w[n - 1 - i] = 2 / ((1 - z * z) * dp * dp);
  }
  return { x, w };
}
/** P_l'nin sıfırları (artan). */
export const legendreSifirlari = l => Array.from(gaussLegendre(l).x);

/** Bağlı Legendre P_l^m(x), m ≥ 0, Condon–Shortley fazı dahil. */
export function bagliLegendre(l, m, x) {
  if (m < 0 || m > l) return 0;
  const s = Math.sqrt(Math.max(0, (1 - x) * (1 + x)));
  let pmm = 1; for (let k = 1; k <= m; k++) pmm *= -(2 * k - 1) * s;
  if (l === m) return pmm;
  let p1 = x * (2 * m + 1) * pmm; if (l === m + 1) return p1;
  let p0 = pmm;
  for (let ll = m + 2; ll <= l; ll++) { const p2 = (x * (2 * ll - 1) * p1 - (ll + m - 1) * p0) / (ll - m); p0 = p1; p1 = p2; }
  return p1;
}

/** Ortonormal katsayı N_lm. */
export const normKatsayi = (l, m) => Math.sqrt((2 * l + 1) / PI4 * faktoriyelOrani(l, Math.abs(m)));

/** Gerçek ortonormal küresel harmonik Y_lm(θ, φ), −l ≤ m ≤ l. */
export function gercekY(l, m, theta, phi) {
  const am = Math.abs(m), x = Math.cos(theta);
  const p = normKatsayi(l, am) * bagliLegendre(l, am, x) * (am % 2 ? -1 : 1);   // CS fazı geri alınır
  if (m === 0) return p;
  return Math.SQRT2 * p * (m > 0 ? Math.cos(am * phi) : Math.sin(am * phi));
}

/** Karmaşık Y_l^m (CS fazlı) → [re, im]. */
export function kompleksY(l, m, theta, phi) {
  const am = Math.abs(m); let v = normKatsayi(l, am) * bagliLegendre(l, am, Math.cos(theta));
  if (m < 0) v *= am % 2 ? -1 : 1;                       // Y_l^{−m} = (−1)^m conj(Y_l^m)
  return [v * Math.cos(m * phi), v * Math.sin(m * phi)];
}

/** Jeodezi 4π-normalize P̄_lm(x) (CS fazsız) — gravity-model.mjs legendreNormalized ile aynı tanım. */
export const jeodeziP = (l, m, x) => Math.sqrt((m ? 2 : 1) * (2 * l + 1) * faktoriyelOrani(l, m)) * bagliLegendre(l, m, x) * (m % 2 ? -1 : 1);

/** Harmoniğin türü (jeodezi adlandırması). */
export function harmonikTuru(l, m) { return m === 0 ? 'zonal' : Math.abs(m) === l ? 'sektörel' : 'tesseral'; }

/** Düğüm yapısı: enlemde l−|m| düğüm paraleli (θ değerleri), boylamda |m| düğüm büyük çemberi (2|m| meridyen yarısı). */
export function dugumYapisi(l, m) {
  const am = Math.abs(m), n = l - am;
  /* P_l^m(cos θ)'nın (0, π) içindeki sıfırları: işaret değişimi taraması + ikiye bölme (çift kök yok). */
  const f = th => bagliLegendre(l, am, Math.cos(th));
  const paraleller = []; const N = 4000;
  /* kutuplar (θ = 0, π) m > 0'da her zaman sıfırdır ama düğüm PARALELİ değildir: tarama 1e−6 rad içeriden başlar */
  let a = 1e-6, fa = f(a);
  for (let i = 1; i <= N; i++) {
    const b = i === N ? Math.PI - 1e-6 : Math.PI * i / N, fb = f(b);
    if (fb === 0 && i < N) paraleller.push(b);
    else if (fa * fb < 0) { let lo = a, hi = b, flo = fa; for (let k = 0; k < 60; k++) { const mi = (lo + hi) / 2, fm = f(mi); if (flo * fm <= 0) hi = mi; else { lo = mi; flo = fm; } } paraleller.push((lo + hi) / 2); }
    a = b; fa = fb;
  }
  /* boylam düğümleri: cos mφ = 0 ⇒ φ = (k + ½)π/m ; sin mφ = 0 ⇒ φ = kπ/m  (0 ≤ φ < 2π, 2|m| tane). */
  const meridyenler = [];
  for (let k = 0; k < 2 * am; k++) meridyenler.push(m > 0 ? (k + 0.5) * Math.PI / am : k * Math.PI / am);
  return { paraleller, meridyenler, beklenenParalel: n };
}

/** Küre ızgarası örneği: değer(θ, φ) → Float32Array (nTheta × nPhi), satır = θ. Uç kutup satırları dahil. */
export function kureIzgarasi(deger, nTheta = 91, nPhi = 181) {
  const v = new Float32Array(nTheta * nPhi); let min = Infinity, max = -Infinity;
  for (let i = 0; i < nTheta; i++) { const th = Math.PI * i / (nTheta - 1);
    for (let j = 0; j < nPhi; j++) { const ph = 2 * Math.PI * j / (nPhi - 1), k = i * nPhi + j; v[k] = deger(th, ph); if (v[k] < min) min = v[k]; if (v[k] > max) max = v[k]; } }
  return { v, nTheta, nPhi, min, max };
}

/** Bir küre fonksiyonunun gerçek-Y açılımı (L dereceye kadar) — Gauss–Legendre (θ) × eşit aralık (φ) karesel.
    Döner katsayılar a[l][l+m] ve spektrum. Kesin: L ≤ nGL − 1 ve nPhi > 2L için polinom bant genişliğinde tam. */
export function harmonikAcilim(f, L, { nGL = L + 2, nPhi = 2 * L + 4 } = {}) {
  const { x, w } = gaussLegendre(nGL); const a = [];
  for (let l = 0; l <= L; l++) a.push(new Float64Array(2 * l + 1));
  for (let i = 0; i < nGL; i++) { const th = Math.acos(x[i]);
    for (let j = 0; j < nPhi; j++) { const ph = 2 * Math.PI * j / nPhi, fv = f(th, ph) * w[i] * 2 * Math.PI / nPhi;
      for (let l = 0; l <= L; l++) for (let m = -l; m <= l; m++) a[l][l + m] += fv * gercekY(l, m, th, ph); } }
  const guc = a.map(r => r.reduce((s, c) => s + c * c, 0));
  return { a, L, guc };
}
/** Açılımdan sentez: Σ_{l ≤ Lk} a_lm Y_lm(θ, φ). */
export function harmonikSentez(acilim, theta, phi, Lk = acilim.L) {
  let s = 0; for (let l = 0; l <= Lk; l++) for (let m = -l; m <= l; m++) { const c = acilim.a[l][l + m]; if (c) s += c * gercekY(l, m, theta, phi); } return s;
}

/** [−1, 1] üstünde Legendre serisi: c_l = (2l+1)/2 ∫ f P_l dx (Gauss–Legendre, n düğüm). Kısmi toplam fonksiyonu döner. */
export function legendreSerisi(f, L, n = 400) {
  const { x, w } = gaussLegendre(n), c = new Float64Array(L + 1);
  for (let i = 0; i < n; i++) { const P = legendreDizi(L, x[i]), fv = f(x[i]) * w[i]; for (let l = 0; l <= L; l++) c[l] += fv * P[l]; }
  for (let l = 0; l <= L; l++) c[l] *= (2 * l + 1) / 2;
  const toplam = (xx, Lk = L) => { const P = legendreDizi(Lk, xx); let s = 0; for (let l = 0; l <= Lk; l++) s += c[l] * P[l]; return s; };
  return { c, toplam };
}

/** Çok kutuplu açılım: kaynak noktası z ekseninde r' uzaklıkta, alan noktası (r, θ). 1/|r − r'| ≈ Σ_{l ≤ L} r<^l / r>^{l+1} P_l(cos θ). */
export function cokKutupluAcilim(r, theta, rk, L) {
  const P = legendreDizi(L, Math.cos(theta)); const kucuk = Math.min(r, rk), buyuk = Math.max(r, rk);
  let s = 0, q = 1 / buyuk; for (let l = 0; l <= L; l++) { s += q * P[l]; q *= kucuk / buyuk; } return s;
}
export const kesinTersUzaklik = (r, theta, rk) => 1 / Math.sqrt(r * r + rk * rk - 2 * r * rk * Math.cos(theta));
