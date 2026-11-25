/* HACİM AĞI — 3B parça ağları: 2B ağ üreticileri, kalınlıkla çekme (HEX8), uyumlu TET4 bölme,
 * sınır yüzleri, kenarlar, hacim ve kalite ölçüleri. three'siz, DOM'suz (Node'da sınanır).
 *
 *   2B   : halkaAg (delik + dış sınır fonksiyonu), kulakAg (pim delikli yuvarlak baş + gövde),
 *          lKesitAg (iç köşesi yuvarlatılmış L, Coons yaması), izgaraMaske (I kesiti gibi
 *          dikdörtgenler birleşimi), agBirlestir (çok blok, ortak düğümler tek)
 *   3B   : cekim(ag2, { kalinlik, katman, eksen }) → { xyz, hex }; tetBol(hacim) → { xyz, tet }
 *   yüz  : yuzler(hacim, tip, secili?) — seçili elemanlar kümesinin dış yüzleri (dışa bakan sıra);
 *          kenarlar(yuzler)
 *   ölçü : hacimToplam, olcekliJakobiyen (HEX8), tetBicim (TET4, düzgün dörtyüzlüde 1)
 *
 * Doğrulama: scripts/validate-fem.mjs "3B ağ" bölümü (su geçirmezlik, pozitif hacim, uyumlu bölme,
 * HEX8 = TET4 hacmi, analitik hacim). */

/* ── 2B ── */

/** Çok blok → tek ağ: aynı yerdeki düğümler (tol içinde) birleşir. */
export function agBirlestir(parcalar, tol = 1e-9) {
  const xy = [], el = [], harita = new Map();
  const anahtar = (x, y) => `${Math.round(x / tol)},${Math.round(y / tol)}`;
  const parcaNo = [];
  for (const p of parcalar) {
    const yeni = new Int32Array(p.xy.length / 2);
    for (let n = 0; n < yeni.length; n++) {
      const x = p.xy[2 * n], y = p.xy[2 * n + 1];
      /* komşu hücreler de denenir: yuvarlama sınırına düşen eş düğümler kaçmasın */
      let bulunan = -1;
      for (const dx of [0, -1, 1]) for (const dy of [0, -1, 1]) {
        if (bulunan >= 0) break;
        const k = `${Math.round(x / tol) + dx},${Math.round(y / tol) + dy}`;
        if (harita.has(k)) { const m = harita.get(k); if (Math.hypot(xy[2 * m] - x, xy[2 * m + 1] - y) <= tol) bulunan = m; }
      }
      if (bulunan < 0) { bulunan = xy.length / 2; xy.push(x, y); harita.set(anahtar(x, y), bulunan); }
      yeni[n] = bulunan;
    }
    parcaNo.push(yeni);
    for (const v of p.el) el.push(yeni[v]);
  }
  return { xy: Float64Array.from(xy), el: Int32Array.from(el), parcaNo };
}

/** Kare çevresinde nt eşit istasyon, (L, 0)'dan saat yönü tersine; köşeler istasyona düşer (nt % 8 = 0). */
export const kareCevre = L => (j, nt) => {
  const s = (8 * L * j / nt) % (8 * L);
  if (s <= L) return [L, s];
  if (s <= 3 * L) return [2 * L - s, L];
  if (s <= 5 * L) return [-L, 4 * L - s];
  if (s <= 7 * L) return [s - 6 * L, -L];
  return [L, s - 8 * L];
};

/**
 * Delikli halka: delik yarıçapı a, dış sınır dis(j, nt) → [x, y]; düğüm (i radyal, j açısal, periyodik).
 * Radyal düğümler deliğe doğru üstel sıklaşır. Dönen { xy, el, id, delik, dis }.
 */
export function halkaAg({ a, nr, nt, dis, sikilik = 1.6 }) {
  const id = (i, j) => ((j % nt) + nt) % nt * (nr + 1) + i;
  const xy = new Float64Array(2 * nt * (nr + 1)), el = [];
  for (let j = 0; j < nt; j++) {
    const [ox, oy] = dis(j, nt), th = Math.atan2(oy, ox);
    for (let i = 0; i <= nr; i++) {
      const t = (Math.exp(sikilik * i / nr) - 1) / (Math.exp(sikilik) - 1);
      xy[2 * id(i, j)] = a * Math.cos(th) + t * (ox - a * Math.cos(th));
      xy[2 * id(i, j) + 1] = a * Math.sin(th) + t * (oy - a * Math.sin(th));
    }
  }
  for (let j = 0; j < nt; j++) for (let i = 0; i < nr; i++) el.push(id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1));
  return { xy, el: Int32Array.from(el), id, delik: Array.from({ length: nt }, (_, j) => id(0, j)), dis: Array.from({ length: nt }, (_, j) => id(nr, j)) };
}

/** Dikdörtgen blok [x0,x1]×[y0,y1], nx × ny hücre (düğüm: i·(ny+1)+j). */
export function blokAg(x0, x1, y0, y1, nx, ny) {
  const xy = new Float64Array(2 * (nx + 1) * (ny + 1)), el = [];
  const id = (i, j) => i * (ny + 1) + j;
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= ny; j++) { xy[2 * id(i, j)] = x0 + (x1 - x0) * i / nx; xy[2 * id(i, j) + 1] = y0 + (y1 - y0) * j / ny; }
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) el.push(id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1));
  return { xy, el: Int32Array.from(el), id };
}

/**
 * Mafsal kulağı (lug): pim deliği merkezi (0, 0), yarıçap a; baş dış yarıçapı Ro (üst yarı daire,
 * alt yarı kare köşeli); gövde x ∈ [−Ro, Ro], y ∈ [−Ro − Ls, −Ro]. nt % 8 = 0.
 * Dönen { xy, el, delikUst (θ: 0 → π sıralı), taban (y = −Ro − Ls) }.
 */
export function kulakAg({ a, Ro, Ls, nr = 10, nt = 48, ng = 12, sikilik = 1.4 }) {
  const kare = kareCevre(Ro);
  const dis = (j, n) => {
    const [x, y] = kare(j, n);
    if (y < 0) return [x, y];
    const th = Math.atan2(y, x);
    return [Ro * Math.cos(th), Ro * Math.sin(th)];
  };
  const bas = halkaAg({ a, nr, nt, dis, sikilik });
  const nx = nt / 4;
  const govde = blokAg(-Ro, Ro, -Ro - Ls, -Ro, nx, ng);
  const B = agBirlestir([bas, govde], Ro * 1e-7);
  const delikUst = Array.from({ length: nt / 2 + 1 }, (_, j) => B.parcaNo[0][bas.id(0, j)]);
  const taban = Array.from({ length: nx + 1 }, (_, i) => B.parcaNo[1][govde.id(i, 0)]);
  return { xy: B.xy, el: B.el, delikUst, taban, a, Ro, Ls };
}

/** Kademeli bölüm: n aralık, [0, 1] içinde; ardışık aralık oranı sabit, son aralık / ilk aralık = sik
 *  (sik < 1: sona doğru sıklaşır). sik = 1 düzgün. */
export function kademe(n, sik = 1) {
  if (n < 2 || Math.abs(sik - 1) < 1e-12) return Array.from({ length: n + 1 }, (_, i) => i / n);
  const q = sik ** (1 / (n - 1)), h = Array.from({ length: n }, (_, i) => q ** i), top = h.reduce((a, b) => a + b, 0);
  const t = [0]; for (const v of h) t.push(t.at(-1) + v / top); t[n] = 1;
  return t;
}
/** Dikdörtgen blok, düğüm konumları parametre dizilerinden (kademeli): xs, ys ∈ [0, 1] (düğüm: i·(ny+1)+j) */
export function blokAgK(x0, x1, y0, y1, xs, ys) {
  const nx = xs.length - 1, ny = ys.length - 1, xy = new Float64Array(2 * (nx + 1) * (ny + 1)), el = [];
  const id = (i, j) => i * (ny + 1) + j;
  for (let i = 0; i <= nx; i++) for (let j = 0; j <= ny; j++) { xy[2 * id(i, j)] = x0 + (x1 - x0) * xs[i]; xy[2 * id(i, j) + 1] = y0 + (y1 - y0) * ys[j]; }
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) el.push(id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1));
  return { xy, el: Int32Array.from(el), id };
}

/** Coons yaması: dört kenarın düğüm dizileri (alt/üst K+1, sol/sağ M+1 düğüm; köşeler ortak). */
function coons(alt, ust, sol, sag) {
  const K = alt.length - 1, M = sol.length - 1, xy = [], el = [];
  const id = (k, m) => k * (M + 1) + m;
  for (let k = 0; k <= K; k++) for (let m = 0; m <= M; m++) {
    const s = k / K, t = m / M;
    for (let c = 0; c < 2; c++) {
      xy.push((1 - t) * alt[k][c] + t * ust[k][c] + (1 - s) * sol[m][c] + s * sag[m][c]
        - ((1 - s) * (1 - t) * alt[0][c] + s * (1 - t) * alt[K][c] + (1 - s) * t * ust[0][c] + s * t * ust[K][c]));
    }
  }
  for (let k = 0; k < K; k++) for (let m = 0; m < M; m++) el.push(id(k, m), id(k + 1, m), id(k + 1, m + 1), id(k, m + 1));
  return { xy: Float64Array.from(xy), el: Int32Array.from(el), id };
}

/**
 * L kesiti: duvar x = 0; dikey kol x ∈ [0, tv], y ∈ [0, H]; yatay kol y ∈ [0, th], x ∈ [0, Lh];
 * iç köşe (tv, th) rf yarıçapıyla yuvarlatılmış. Köşe bölgesi, dış köşeden yayın ortasına çekilen
 * köşegenle İKİ Coons yamasına bölünür: her yamanın tek eğri kenarı olur (kenarın ortasında
 * geometrik köşe kalmaz → eleman çarpılmaz). Kollar dikdörtgen bloklar. nArc çift olmalı.
 * sik: kalınlık yönünde (nT) kademelenme — yuvarlatmaya doğru sıklaşır (son / ilk aralık; 1 düzgün). Yuvarlatmadaki
 * gerilme yığılması dik yönde dik eğimli: düzgün 4 bölme tepe gerilmeyi %15–25 düşük verir (validate-fem ağ çalışması).
 * Dönen { xy, el, duvar (x = 0), uc (x = Lh, alttan üste) }.
 */
export function lKesitAg({ tv, th, H, Lh, rf, nT = 4, nArc = 8, nv = 14, nh = 14, sik = 1 }) {
  const dogru = (p, q, n) => Array.from({ length: n + 1 }, (_, i) => [p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n]);
  const kT = kademe(nT, sik), dogruK = (p, q) => kT.map(s => [p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s]);   // sona (yuvarlatmaya) doğru sık
  /* yay: f = π → 3π/2 ⇒ D = (tv, th+rf) → C = (tv+rf, th); M yayın ortası (225°) */
  const nA = nArc / 2, yayN = (f0, f1) => Array.from({ length: nA + 1 }, (_, i) => { const f = f0 + (f1 - f0) * i / nA; return [tv + rf + rf * Math.cos(f), th + rf + rf * Math.sin(f)]; });
  const O = [0, 0], B = [tv + rf, 0], C = [tv + rf, th], D = [tv, th + rf], E = [0, th + rf], M = yayN(1.25 * Math.PI, 1.25 * Math.PI)[0];
  const capraz = dogruK(O, M);
  const kose1 = coons(dogru(O, B, nA), yayN(1.25 * Math.PI, 1.5 * Math.PI), capraz, dogruK(B, C));   // O B C M
  const kose2 = coons(capraz, dogruK(E, D), dogru(O, E, nA), yayN(1.25 * Math.PI, Math.PI));       // O M D E
  const dikey = blokAgK(0, tv, th + rf, H, kT, kademe(nv));
  const yatay = blokAgK(tv + rf, Lh, 0, th, kademe(nh), kT);
  const G = agBirlestir([kose1, kose2, dikey, yatay], H * 1e-7);
  const duvar = [], uc = [];
  for (let n = 0; n < G.xy.length / 2; n++) { if (Math.abs(G.xy[2 * n]) < H * 1e-9) duvar.push(n); if (Math.abs(G.xy[2 * n] - Lh) < H * 1e-9) uc.push(n); }
  uc.sort((p, q) => G.xy[2 * p + 1] - G.xy[2 * q + 1]);
  return { xy: G.xy, el: G.el, duvar, uc, tv, th, H, Lh, rf };
}

/**
 * Aynalama: ağ y = 0 (eksen 'y') ya da x = 0 (eksen 'x') çizgisine göre yansıtılır ve aslıyla birleşir.
 * Yansıyan elemanların düğüm sırası ters çevrilir (saat yönü tersi korunur). İzlenen düğüm listeleri
 * (ör. duvar) iki yarıdan birlikte döner.
 */
export function aynala(ag2, eksen = 'y', izle = {}) {
  const c = eksen === 'y' ? 1 : 0, nd = ag2.xy.length / 2;
  const xy2 = Float64Array.from(ag2.xy);
  for (let n = 0; n < nd; n++) xy2[2 * n + c] = -xy2[2 * n + c];
  const el2 = new Int32Array(ag2.el.length);
  for (let e = 0; e < ag2.el.length / 4; e++) { const q = ag2.el.subarray(4 * e, 4 * e + 4); el2.set([q[0], q[3], q[2], q[1]], 4 * e); }
  const olcek = Math.max(...ag2.xy.map(Math.abs)) || 1;
  const B = agBirlestir([{ xy: ag2.xy, el: ag2.el }, { xy: xy2, el: el2 }], olcek * 1e-7);
  const izlenen = {};
  for (const [ad, liste] of Object.entries(izle)) izlenen[ad] = [...new Set([...liste.map(n => B.parcaNo[0][n]), ...liste.map(n => B.parcaNo[1][n])])];
  return { xy: B.xy, el: B.el, ...izlenen };
}

/**
 * Omuzlu (kademeli) çubuk, düzlemde: geniş kısım x ∈ [−L1, 0], genişlik W; dar kısım x ∈ [0, L2],
 * genişlik d; omuz iç köşesi r yarıçapıyla yuvarlatılmış. Üst yarı, geometrisi aynı olan L kesitidir
 * (geniş kısım "dikey kol", dar kısım "yatay kol", omuz yuvarlatması iç köşe) — köşegenle bölünmüş
 * Coons yamaları burada da eleman kalitesini korur; alt yarı aynalanır.
 * Dönen { xy, el, sabitUc (x = −L1), yukUc (x = L2, y'ye göre sıralı), eksen (y = 0) }.
 */
export function omuzluCubukAg({ W, d, r, L1, L2, nT = 4, nArc = 8, nv = 2, nh = 16, nx = 10, sik = 1 }) {
  /* L kesiti yalnız omza yakın c = max(2r, d/2) şeritte: köşegen yamaları ancak iki "kol" benzer kalınlıktayken
     iyi eleman verir (ölçülen en düşük ölçekli Jakobiyen: geniş kısmın tamamı 0,33 · c = 2r 0,53 · c = d/2 0,71) */
  const c = Math.max(2 * r, d / 2), nA = nArc / 2;
  const ust = lKesitAg({ tv: c, th: d / 2, H: W / 2, Lh: c + L2, rf: r, nT, nArc, nv, nh, sik });
  for (let n = 0; n < ust.xy.length / 2; n++) ust.xy[2 * n] -= c;
  /* geniş kısmın kalanı: L kesitinin duvar kenarıyla aynı düğümler (alt nA, üst nv bölme) */
  const alt = blokAg(-L1, -c, 0, d / 2 + r, nx, nA), ust2 = blokAg(-L1, -c, d / 2 + r, W / 2, nx, nv);
  const yari = agBirlestir([ust, alt, ust2], W * 1e-7);
  const A = aynala(yari, 'y');
  const sabitUc = [], yukUc = [], eksenDugum = [];
  for (let n = 0; n < A.xy.length / 2; n++) {
    const x = A.xy[2 * n], y = A.xy[2 * n + 1];
    if (Math.abs(x + L1) < W * 1e-9) sabitUc.push(n);
    if (Math.abs(x - L2) < W * 1e-9) yukUc.push(n);
    if (Math.abs(y) < W * 1e-9) eksenDugum.push(n);
  }
  yukUc.sort((p, q) => A.xy[2 * p + 1] - A.xy[2 * q + 1]);
  return { xy: A.xy, el: A.el, sabitUc, yukUc, eksen: eksenDugum, W, d, r, L1, L2 };
}

/** Maskeli ızgara: xs × ys düğüm çizgileri, merkezi icinde(x, y) olan hücreler; kullanılmayan düğüm atılır. */
export function izgaraMaske(xs, ys, icinde) {
  const ny = ys.length, kul = new Int32Array(xs.length * ny).fill(-1), xy = [], el = [];
  const al = (i, j) => { const k = i * ny + j; if (kul[k] < 0) { kul[k] = xy.length / 2; xy.push(xs[i], ys[j]); } return kul[k]; };
  for (let i = 0; i + 1 < xs.length; i++) for (let j = 0; j + 1 < ny; j++) {
    if (!icinde((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)) continue;
    el.push(al(i, j), al(i + 1, j), al(i + 1, j + 1), al(i, j + 1));
  }
  return { xy: Float64Array.from(xy), el: Int32Array.from(el) };
}

/** [a, b] aralığını n eşit parçaya bölen noktalar (uçlar dahil). */
export const aralik = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n);

/* ── 3B ── */

/**
 * 2B ağı kalınlıkla çek: katman sayısı kadar HEX8. eksen 'z': (x, y) düzlemi, z ∈ [−k/2, k/2];
 * eksen 'x': 2B (u, v) → (y, z), çekim x ∈ [0, k] (kiriş boyu). Sağ el sırası korunur (hacim > 0).
 * Düğüm = katman·nd2 + n2. HEX8 sırası: alt yüz (saat yönü tersi, çekim yönünden bakınca) + üst yüz.
 */
export function cekim(ag2, { kalinlik, katman, eksen = 'z' }) {
  const nd2 = ag2.xy.length / 2, ne2 = ag2.el.length / 4;
  const xyz = new Float64Array(3 * nd2 * (katman + 1));
  for (let k = 0; k <= katman; k++) for (let n = 0; n < nd2; n++) {
    const u = ag2.xy[2 * n], v = ag2.xy[2 * n + 1], w = eksen === 'z' ? -kalinlik / 2 + kalinlik * k / katman : kalinlik * k / katman;
    const i = 3 * (k * nd2 + n);
    if (eksen === 'z') { xyz[i] = u; xyz[i + 1] = v; xyz[i + 2] = w; } else { xyz[i] = w; xyz[i + 1] = u; xyz[i + 2] = v; }
  }
  const hex = new Int32Array(8 * ne2 * katman);
  let h = 0;
  for (let k = 0; k < katman; k++) for (let e = 0; e < ne2; e++) {
    for (let q = 0; q < 4; q++) hex[h + q] = k * nd2 + ag2.el[4 * e + q];
    for (let q = 0; q < 4; q++) hex[h + 4 + q] = (k + 1) * nd2 + ag2.el[4 * e + q];
    h += 8;
  }
  return { xyz, hex, nd2, katman, el2: ne2 };
}

const fark = (P, a, b) => [P[3 * b] - P[3 * a], P[3 * b + 1] - P[3 * a + 1], P[3 * b + 2] - P[3 * a + 2]];
const capraz = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
const nokta = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
export const tetHacim = (P, a, b, c, d) => nokta(fark(P, a, b), capraz(fark(P, a, c), fark(P, a, d))) / 6;

/**
 * Çekilmiş HEX8 ağını TET4'e böl: her dörtgen 2 üçgen (köşegen dörtgenin içinde: komşuyu etkilemez),
 * her üçgen × katman bir prizma, prizma 3 dörtyüzlü. Yan yüz köşegeni yüzün EN KÜÇÜK numaralı
 * düğümünden çıkar → komşu prizmalar aynı köşegeni seçer (uyumlu; Dompierre ve ark. 1999).
 */
export function tetBol(h) {
  const { xyz, hex, nd2 } = h, tet = [];
  for (let e = 0; e < hex.length / 8; e++) {
    const alt = [hex[8 * e], hex[8 * e + 1], hex[8 * e + 2], hex[8 * e + 3]];
    for (const uc of [[alt[0], alt[1], alt[2]], [alt[0], alt[2], alt[3]]]) {
      const [a, b, c] = uc.sort((p, q) => p - q), u = v => v + nd2;
      for (let [p, q, r, s] of [[a, b, c, u(c)], [a, b, u(b), u(c)], [a, u(a), u(b), u(c)]]) {
        if (tetHacim(xyz, p, q, r, s) < 0) [q, r] = [r, q];
        tet.push(p, q, r, s);
      }
    }
  }
  return { xyz, tet: Int32Array.from(tet) };
}

/* yüz tanımları (eleman içi yerel düğüm, dışa bakan sıra) */
const HEX_YUZ = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]];
const TET_YUZ = [[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]];

/**
 * Seçili elemanların dış yüzleri (her biri eleman sırasıyla dışa bakar) + hangi elemana ait.
 * tip 'hex' | 'tet'; secili(e) yoksa hepsi. İki seçili elemanın paylaştığı yüz iç yüzdür, çizilmez.
 */
export function yuzler(hacim, tip, secili = null) {
  const elm = tip === 'hex' ? hacim.hex : hacim.tet, epn = tip === 'hex' ? 8 : 4, Y = tip === 'hex' ? HEX_YUZ : TET_YUZ;
  const sayac = new Map(), liste = [];
  for (let e = 0; e < elm.length / epn; e++) {
    if (secili && !secili(e)) continue;
    for (const y of Y) {
      const d = y.map(i => elm[epn * e + i]), k = [...d].sort((p, q) => p - q).join(',');
      sayac.set(k, (sayac.get(k) ?? 0) + 1);
      liste.push({ d, k, e });
    }
  }
  return liste.filter(y => sayac.get(y.k) === 1).map(({ d, e }) => ({ d, e }));
}

/** Yüz listesinin tekil kenarları [[a, b], …]. */
export function kenarlar(yuzListesi) {
  const g = new Set(), out = [];
  for (const { d } of yuzListesi) for (let i = 0; i < d.length; i++) {
    const a = d[i], b = d[(i + 1) % d.length], k = a < b ? `${a},${b}` : `${b},${a}`;
    if (!g.has(k)) { g.add(k); out.push([a, b]); }
  }
  return out;
}

/** HEX8 hacmi: düzlemsel yüzlü (çekilmiş) elemanda 6 dörtyüzlü toplamı kesindir. */
export function hexHacim(P, h) {
  const [a, b, c, d, e, f, g, k] = h;
  return tetHacim(P, a, b, c, g) + tetHacim(P, a, c, d, g) + tetHacim(P, a, d, k, g) + tetHacim(P, a, k, e, g) + tetHacim(P, a, e, f, g) + tetHacim(P, a, f, b, g);
}
export function hacimToplam(hacim, tip) {
  let V = 0;
  if (tip === 'hex') for (let e = 0; e < hacim.hex.length / 8; e++) V += hexHacim(hacim.xyz, hacim.hex.subarray(8 * e, 8 * e + 8));
  else for (let e = 0; e < hacim.tet.length / 4; e++) V += tetHacim(hacim.xyz, ...hacim.tet.subarray(4 * e, 4 * e + 4));
  return V;
}

/** HEX8 ölçekli Jakobiyen: köşelerde det(e1, e2, e3) / (|e1||e2||e3|) en küçüğü (1 = dik açılı). */
const HEX_KOSE = [[0, 1, 3, 4], [1, 2, 0, 5], [2, 3, 1, 6], [3, 0, 2, 7], [4, 7, 5, 0], [5, 4, 6, 1], [6, 5, 7, 2], [7, 6, 4, 3]];
export function olcekliJakobiyen(P, h) {
  let enK = Infinity;
  for (const [o, a, b, c] of HEX_KOSE) {
    const e1 = fark(P, h[o], h[a]), e2 = fark(P, h[o], h[b]), e3 = fark(P, h[o], h[c]);
    const v = nokta(e1, capraz(e2, e3)) / (Math.hypot(...e1) * Math.hypot(...e2) * Math.hypot(...e3));
    enK = Math.min(enK, v);
  }
  return enK;
}

/** TET4 biçim ölçüsü 6√2·V / l_rms³ (düzgün dörtyüzlüde 1, yassılaştıkça 0). */
export function tetBicim(P, a, b, c, d) {
  const L = [[a, b], [a, c], [a, d], [b, c], [b, d], [c, d]].map(([p, q]) => nokta(fark(P, p, q), fark(P, p, q)));
  const lrms = Math.sqrt(L.reduce((s, v) => s + v, 0) / 6);
  return 6 * Math.SQRT2 * tetHacim(P, a, b, c, d) / lrms ** 3;
}
