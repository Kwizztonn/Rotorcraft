/* FİLM KAMERASI — sinematik bilim filmleri için saf kamera matematiği (three yok, DOM yok; node'da sınanır).
 *
 * AYAP (131,6 sn, 51 sürüm) ve HELIOS-NET (58,8 sn, 11 sürüm) tanıtım filmlerinden süzüldü. İki filmde de kamera
 * t'nin SAF fonksiyonuydu: kare-doğru kayıt, geri sarma, uyarlamalı hareket bulanıklığı ve tüm-kare taraması bu
 * sayede mümkün oldu. Bu modül o filmlerde ölçülerek bulunan tuzakların çözümlerini tek yerde toplar.
 *
 *   pchip(xs, ys)                  Fritsch–Carlson monoton kübik: anahtarlardan geçer, C¹, aşma (overshoot) YOK —
 *                                  cinematic_stories/iz.mjs Catmull-Rom'u monotonluğu yalnız uçlarda korur
 *   pchipIz(anahtarlar)            [[t, deger|vektör], …] → f(t); vektörde bileşen başına pchip
 *   trapez(u, r)                   trapez hız profili: r oranında yumuşak giriş/çıkış, arada sabit hız (C¹)
 *   logAra(a, b, u)                logaritmik ara değer — ölçek geçişinde (m → AU) algısal olarak düzgün zoom
 *   kureselAra(a, b, f)            birim vektörler arası küresel ara değer (yön; bakış NOKTASI değil YÖNÜ)
 *   guvenliYukari(bakis, yukari, yedek, esikDerece)
 *                                  bakış ∥ yukarı olunca lookAt yuvarlanması belirsizleşir ("takla"); yukarıyı
 *                                  bakışa dik bileşene çeker, gerekirse yedek vektöre geçer
 *   yonelim(bakis, yukari)         ortonormal kamera tabanı { ileri, sag, yukari }
 *   donmeAcisi(A, B)               iki yönelim arası dönme açısı (rad)
 *   hareketDenetimi(durum, ayar)   kare kare ekran-pikseli dönme hızı (px/kare, H yüksekliğinde) + tepe,
 *                                  p95, eşik aşımları, kare arası en büyük hız değişimi
 *   tasinanYukari(bakisFn, yukari0, t0, t)
 *                                  paralel taşınan yukarı: yuvarlanmasız, deterministik (zenit/Güneş geçişlerinde)
 *   yanTutarliligi(sagA, sagB, yonler)
 *                                  iki görüntünün (ana kamera / resim-içinde-resim) sağ–sol eşlemesi aynı mı
 *
 * Vektörler [x, y, z] dizileridir. Doğrulama: node scripts/validate-film-kamera.mjs
 */

/* ---------- küçük vektör yardımcıları ---------- */
export const nokta = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const capraz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const uzunluk = a => Math.hypot(a[0], a[1], a[2]);
export const birim = a => { const L = uzunluk(a) || 1; return [a[0] / L, a[1] / L, a[2] / L]; };
const olcekle = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const topla = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sinirla = (v, a, b) => Math.max(a, Math.min(b, v));

/* ---------- Fritsch–Carlson monoton kübik (PCHIP) ----------
 * HELIOS-NET kamera.mjs'ten: anahtar değerleri arasında tekdüze olan parçalarda ara değer o aralığın dışına
 * ÇIKMAZ (kamera hedefi geçip geri dönmez). Uç teğetler: başta tek yanlı fark × 0,5, sonda 0 (duruştan bitiş). */
export function pchip(xs, ys, { sonHiz = 0, basHiz = null } = {}) {
  const n = xs.length;
  if (n < 2) return () => ys[0];
  for (let i = 1; i < n; i++) if (!(xs[i] > xs[i - 1])) throw new Error(`pchip: x artan olmalı (indeks ${i})`);
  const h = [], d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) { h.push(xs[i + 1] - xs[i]); d.push((ys[i + 1] - ys[i]) / h[i]); }
  for (let i = 1; i < n - 1; i++) {
    if (d[i - 1] * d[i] <= 0) m[i] = 0;
    else { const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]); }
  }
  m[0] = basHiz ?? d[0] * 0.5;
  m[n - 1] = sonHiz;
  return s => {
    if (s <= xs[0]) return ys[0];
    if (s >= xs[n - 1]) return ys[n - 1];
    let i = 0; while (s > xs[i + 1]) i++;
    const u = (s - xs[i]) / h[i], u2 = u * u, u3 = u2 * u;
    return ys[i] * (2 * u3 - 3 * u2 + 1) + h[i] * m[i] * (u3 - 2 * u2 + u) + ys[i + 1] * (-2 * u3 + 3 * u2) + h[i] * m[i + 1] * (u3 - u2);
  };
}

/** [[t, deger], …] ya da [{ t, v }, …]; deger sayı veya dizi. Bileşen başına pchip. */
export function pchipIz(anahtarlar, secenek) {
  const k = anahtarlar.map(a => (Array.isArray(a) ? { t: a[0], v: a[1] } : a)).sort((x, y) => x.t - y.t);
  const xs = k.map(a => a.t);
  if (!Array.isArray(k[0].v)) return pchip(xs, k.map(a => a.v), secenek);
  const f = k[0].v.map((_, d) => pchip(xs, k.map(a => a.v[d]), secenek));
  return t => f.map(g => g(t));
}

/* ---------- hız profilleri ---------- */
/** Trapez: r oranında ivmelenme/yavaşlama, arada sabit hız; u, çıktı ∈ [0,1], C¹. */
export function trapez(u, r = 0.25) {
  u = sinirla(u, 0, 1); r = sinirla(r, 1e-6, 0.5);
  const v = 1 / (1 - r);
  if (u < r) return v * u * u / (2 * r);
  if (u < 1 - r) return v * (u - r / 2);
  return 1 - v * (1 - u) * (1 - u) / (2 * r);
}
export const yumusak = x => x * x * (3 - 2 * x);
export const cokYumusak = x => x * x * x * (x * (x * 6 - 15) + 10);

/** Logaritmik ara değer: a, b > 0. Ölçek geçişinde (16 m → 3,7 AU) her saniye aynı ÇARPAN kadar yükselir. */
export function logAra(a, b, u) {
  if (!(a > 0 && b > 0)) throw new Error('logAra: a ve b pozitif olmalı');
  return a * Math.pow(b / a, u);
}

/* ---------- yönler ---------- */
/** Birim vektörler arası küresel ara değer (slerp). Zıt vektörlerde dik bir eksen seçer. */
export function kureselAra(a, b, f) {
  a = birim(a); b = birim(b);
  const c = sinirla(nokta(a, b), -1, 1), om = Math.acos(c);
  if (om < 1e-6) return a.slice();
  if (Math.PI - om < 1e-6) {                                  // zıt: a'ya dik herhangi bir eksen etrafında
    const ek = birim(Math.abs(a[0]) < 0.9 ? capraz(a, [1, 0, 0]) : capraz(a, [0, 1, 0]));
    const t = f * Math.PI;
    return topla(olcekle(a, Math.cos(t)), olcekle(capraz(ek, a), Math.sin(t)));
  }
  const s = Math.sin(om);
  return topla(olcekle(a, Math.sin((1 - f) * om) / s), olcekle(b, Math.sin(f * om) / s));
}

/** Ortonormal kamera tabanı (three.js Matrix4.lookAt ile aynı eksen kuralı: sag = ileri × yukari). */
export function yonelim(bakis, yukari) {
  const ileri = birim(bakis);
  let sag = capraz(ileri, yukari);
  if (uzunluk(sag) < 1e-9) sag = capraz(ileri, Math.abs(ileri[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]);
  sag = birim(sag);
  return { ileri, sag, yukari: capraz(sag, ileri) };
}

/** İki yönelim arası dönme açısı (rad): R = [sag, yukari, -ileri]; açı = acos((iz(Aᵀ B) − 1) / 2). */
export function donmeAcisi(A, B) {
  const izi = nokta(A.sag, B.sag) + nokta(A.yukari, B.yukari) + nokta(A.ileri, B.ileri);
  return Math.acos(sinirla((izi - 1) / 2, -1, 1));
}

/** Bakış ile yukarı arasındaki açı (derece) — 0'a yaklaştıkça yuvarlanma belirsizleşir. */
export function yukariAcisi(bakis, yukari) {
  return Math.acos(sinirla(Math.abs(nokta(birim(bakis), birim(yukari))), 0, 1)) * 180 / Math.PI;
}

/**
 * Güvenli yukarı vektörü: lookAt'in TANIMSIZ kalmasını önler (bakış ∥ yukarı → NaN ya da tek karede keyfi
 * dönüş). Açı esikDerece'den küçükse yukarı, yedek vektöre doğru yumuşakça karıştırılır (esik/2'de tamamen
 * yedek). Dönüş bakışa dik ve birim. SINIRI: bakış yukarının yanından GEÇİYORSA iki yandaki doğru durumlar
 * 180° farklıdır; bu fonksiyon o dönüşü eşik penceresine yayar ama kaldıramaz — öyle yollarda tasinanYukari
 * kullanın ya da yolu eşiğe hiç girmeyecek biçimde kurun (HELIOS-NET v10 "takla": büyüteç Güneş'e bakarken
 * yukarı = Güneş idi, tek karede 48,5°).
 */
export function guvenliYukari(bakis, yukari, yedek = [0, 1, 0], esikDerece = 12) {
  const b = birim(bakis);
  const dik = v => { const p = topla(v, olcekle(b, -nokta(v, b))); return uzunluk(p) > 1e-9 ? birim(p) : null; };
  const aci = yukariAcisi(b, yukari);
  if (aci >= esikDerece) { const u0 = dik(yukari); if (u0) return u0; }
  // karışım İZDÜŞÜMDEN ÖNCE: kutup yakınında yukarının dik bileşeni küçülür ve yön değiştirir; normalleştirip
  // karıştırmak o dönüşü taşır (ters testte ölçüldü: 1371 → 662 px/kare). Ham vektörleri karıştırınca küçük
  // bileşen kendiliğinden ağırlığını yitirir, yedek baskın olur.
  const k = yumusak(sinirla((esikDerece - aci) / (esikDerece / 2), 0, 1));
  const yed = dik(yedek) ? yedek : (Math.abs(b[0]) < 0.9 ? [1, 0, 0] : [0, 0, 1]);
  return dik(topla(olcekle(birim(yukari), 1 - k), olcekle(birim(yed), k))) ?? dik(yed);
}

/**
 * Taşınan yukarı (paralel taşıma): yukarı vektörü, bakış yolu boyunca her adımda yalnız bakışa dik kalacak
 * kadar döndürülür → kamera YUVARLANMAZ. Dünya-sabit bir yukarının bakışa yaklaştığı yollarda (zenit/nadir
 * geçişi, Güneş'e doğru bakış) tek çözüm budur: guvenliYukari yalnız belirsizliği giderir, iki yandaki doğru
 * durumlar arasındaki 180°'lik farkı yok edemez (validate-film-kamera ters test 5'te ölçülür).
 * Deterministik: t0'dan t'ye SABİT adımla tümlenir (aynı t → aynı sonuç). Maliyet O(|t − t0| / adim): film
 * kaydında kare başına bir kez çağrılır ya da tablo olarak önceden hesaplanır. Uzun yollarda ekran yukarısı
 * kayabilir (holonomi) → bölüm sonunda hedef yukarıya kureselAra ile kavuşturun.
 */
export function tasinanYukari(bakisFn, yukari0, t0, t, adim = 1 / 240) {
  const dikle = (v, b) => { const p = topla(v, olcekle(b, -nokta(v, b))); return uzunluk(p) > 1e-12 ? birim(p) : null; };
  let b = birim(bakisFn(t0));
  let u = dikle(yukari0, b) ?? dikle(Math.abs(b[0]) < 0.9 ? [1, 0, 0] : [0, 0, 1], b);
  const n = Math.max(1, Math.ceil(Math.abs(t - t0) / adim));
  for (let i = 1; i <= n; i++) { b = birim(bakisFn(t0 + (t - t0) * i / n)); u = dikle(u, b) ?? u; }
  return u;
}

/* ---------- denetimler ---------- */
/**
 * Hareket denetimi. durum(t) → { bakis:[x,y,z], yukari:[x,y,z], fov (derece, dikey), bolum? }.
 * Ekran-pikseli dönme hızı = kare arası dönme açısı / dikey görüş × H. AYAP: ≤ 70 px/kare (1080p) eşiği;
 * HELIOS-NET: yakın 82 tepe (gerekçeli UYARI), geri çekilme 49, sistem 0,7, Mars dalışı 29.
 */
export function hareketDenetimi(durum, { t0 = 0, t1, fps = 30, H = 1080, esik = 70 } = {}) {
  if (t1 == null) throw new Error('hareketDenetimi: t1 gerekli');
  const N = Math.round((t1 - t0) * fps), kareler = [];
  let onceki = null;
  for (let i = 0; i <= N; i++) {
    const t = t0 + i / fps, d = durum(t), Y = yonelim(d.bakis, d.yukari);
    if (onceki) kareler.push({ t, px: donmeAcisi(onceki, Y) / (d.fov * Math.PI / 180) * H, bolum: d.bolum, yukariAcisi: yukariAcisi(d.bakis, d.yukari) });
    onceki = Y;
  }
  const s = kareler.map(k => k.px).sort((a, b) => a - b);
  const tepe = kareler.reduce((m, k) => (k.px > m.px ? k : m), { px: 0, t: t0 });
  let degisim = 0, tDegisim = t0;
  for (let i = 1; i < kareler.length; i++) { const dd = Math.abs(kareler[i].px - kareler[i - 1].px); if (dd > degisim) { degisim = dd; tDegisim = kareler[i].t; } }
  const enDarYukari = kareler.reduce((m, k) => (k.yukariAcisi < m.yukariAcisi ? k : m), { yukariAcisi: 90, t: t0 });
  return {
    kare: kareler.length, tepe: tepe.px, tTepe: tepe.t,
    p95: s.length ? s[Math.floor(s.length * 0.95)] : 0, ortalama: s.length ? s.reduce((a, b) => a + b, 0) / s.length : 0,
    esikAsan: kareler.filter(k => k.px > esik).map(k => +k.t.toFixed(3)),
    enBuyukDegisim: degisim, tDegisim,
    enDarYukariAcisi: enDarYukari.yukariAcisi, tEnDarYukari: enDarYukari.t,
    kareler,
  };
}

/**
 * Yan tutarlılığı: iki kameranın sağ vektörü verilen dünya yönlerini AYNI yana mı koyuyor?
 * HELIOS-NET v11: alarmda büyüteç kutusu güneyden bakıyordu → ana görüntüye göre aynalı (Mars ana −0,85, kutu +0,87)
 * ve Dünya'ya bakan büyük anten Mars'a bakıyor sanıldı. yonler: { ad: [x,y,z] }.
 */
export function yanTutarliligi(sagA, sagB, yonler, oluEsik = 0.15) {
  const sonuc = {};
  let tutarli = true;
  for (const [ad, v] of Object.entries(yonler)) {
    const a = nokta(birim(sagA), birim(v)), b = nokta(birim(sagB), birim(v));
    const belirsiz = Math.abs(a) < oluEsik || Math.abs(b) < oluEsik;
    const ayni = belirsiz || Math.sign(a) === Math.sign(b);
    if (!ayni) tutarli = false;
    sonuc[ad] = { ana: +a.toFixed(3), ikincil: +b.toFixed(3), ayni, belirsiz };
  }
  return { tutarli, yonler: sonuc };
}
