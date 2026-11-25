/* TEKNİK RESİM ÇEKİRDEĞİ — ISO çizim öğeleri, saf SVG dizesi (DOM'suz, deterministik; scripts/validate-teknik-resim.mjs sınar).
 *
 *   Çizgi türleri (ISO 128-2): görünür kalın, ince (ölçü, tarama, kılavuz), gizli (kesik), eksen (ince zincir),
 *   kesit izi (uçları kalın zincir). Sınıflar teknik-resim.css'te; renk --tr-murekkep, kâğıt --tr-kagit.
 *
 *   olcu(a, b, d, metin)        doğrusal ölçü: uzatma çizgileri (cisimden 3 px boşluk, ölçü çizgisini 6 px aşar),
 *                               kapalı dolu oklar (15° yarı açı), metin ölçü çizgisinin üstünde ve ona paralel,
 *                               alttan ya da sağdan okunur; dar ölçüde oklar dışarıda
 *   capOlcu / yaricapOlcu       Ø ve R ölçüleri (merkezden geçen çizgi, omuzlu kılavuz)
 *   eksen, merkez               eksen çizgisi, daire merkez işareti (konturu 10 px aşar)
 *   taramaDesen, kesitIzi       ISO 128-50 genel tarama (45°), kesit düzlemi izi ve bakış okları (A–A)
 *   kirik                       uzun parça kısaltma kırığı (ince serbest el yerine düzgün zikzak)
 *   balon, yuzey, kaynak        poz balonu; ISO 1302 yüzey işareti (Ra); ISO 2553 köşe kaynağı (a ölçüsü)
 *   datum, tolerans             ISO 5459 referans üçgeni; ISO 1101 tolerans çerçevesi
 *   izdusum                     ISO 5456-2 izdüşüm sembolü (birinci açı: daireler sağda, koninin dar ucu solda)
 *   cerceve                     ISO 5457 pafta çerçevesi: dosyalama payı, bölge ızgarası (sayı yatay, harf dikey),
 *                               ortalama işaretleri, kesme köşeleri
 *   antet                       ISO 7200 düzeninde antet (alan adı küçük, değer büyük)
 *   olcekCubugu, revizyon       grafik ölçek; revizyon tablosu
 */

const r2 = v => Math.round(v * 100) / 100;
export const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const P = pts => pts.map(([x, y], i) => `${i ? 'L' : 'M'}${r2(x)} ${r2(y)}`).join('');
const cizgi = (x1, y1, x2, y2, sinif) => `<line x1="${r2(x1)}" y1="${r2(y1)}" x2="${r2(x2)}" y2="${r2(y2)}" class="${sinif}"/>`;
const metin = (x, y, t, sinif = 'tr-yazi', ek = '') => `<text x="${r2(x)}" y="${r2(y)}" class="${sinif}"${ek}>${esc(t)}</text>`;

export const OK = { boy: 13, yariAci: 15 };
/** kapalı dolu ok: ucu (x, y), yönü aci (rad, ucun baktığı yön) */
export function ok(x, y, aci, boy = OK.boy) {
  const a = OK.yariAci * Math.PI / 180, g = aci + Math.PI;
  return `<path class="tr-ok" d="${P([[x, y], [x + boy * Math.cos(g + a), y + boy * Math.sin(g + a)], [x + boy * Math.cos(g - a), y + boy * Math.sin(g - a)]])}Z"/>`;
}

/** okunur metin açısı: (−90°, 90°]; dikey ölçüler sağdan okunur (−90°) */
function okunurAci(u) {
  let a = Math.atan2(u[1], u[0]) * 180 / Math.PI;
  if (a > 90) a -= 180; else if (a <= -90) a += 180;
  if (Math.abs(a - 90) < 1e-6) a = -90;
  return a;
}

/**
 * Doğrulama için geometri de döner: olcuGeo(a, b, d) → { A, B (ölçü çizgisi uçları), u, n, disari, metinXY, aci }.
 * d: ölçü çizgisinin cisimden uzaklığı, normal n = (u_y, −u_x) yönünde (a→b yatay sağa ise n yukarı, y ekranda aşağı).
 */
export function olcuGeo(a, b, d) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy), u = [dx / L, dy / L], n = [u[1], -u[0]];
  const A = [a[0] + n[0] * d, a[1] + n[1] * d], B = [b[0] + n[0] * d, b[1] + n[1] * d];
  const aci = okunurAci(u), ar = aci * Math.PI / 180, yukari = [Math.sin(ar), -Math.cos(ar)];   // metnin "üstü" (ekranda)
  const M = [(A[0] + B[0]) / 2 + yukari[0] * 8, (A[1] + B[1]) / 2 + yukari[1] * 8];
  return { A, B, u, n, L, disari: L < 3 * OK.boy, metinXY: M, aci };
}
export function olcu(a, b, d, yazi, { sinif = '' } = {}) {
  const g = olcuGeo(a, b, d), s = Math.sign(d) || 1, { A, B, u, n } = g;
  const uz = p => cizgi(p[0] + n[0] * 3 * s, p[1] + n[1] * 3 * s, p[0] + n[0] * (d + 6 * s), p[1] + n[1] * (d + 6 * s), 'tr-ince');
  const yonA = Math.atan2(-u[1], -u[0]), yonB = Math.atan2(u[1], u[0]);
  let s2 = uz(a) + uz(b);
  if (g.disari) {
    s2 += cizgi(A[0] - u[0] * 30, A[1] - u[1] * 30, B[0] + u[0] * 30, B[1] + u[1] * 30, 'tr-ince') + ok(A[0], A[1], yonB) + ok(B[0], B[1], yonA);
  } else {
    s2 += cizgi(A[0], A[1], B[0], B[1], 'tr-ince') + ok(A[0], A[1], yonA) + ok(B[0], B[1], yonB);
  }
  return `<g class="tr-olcu${sinif ? ` ${sinif}` : ''}">${s2}${metin(g.metinXY[0], g.metinXY[1], yazi, 'tr-yazi tr-olcu-yazi', ` text-anchor="middle" transform="rotate(${r2(g.aci)} ${r2(g.metinXY[0])} ${r2(g.metinXY[1])})"`)}</g>`;
}
/** omuzlu kılavuz sonu: p noktasından yön (ux) ile 26 px yatay omuz, metin omuzun üstünde */
function omuz(p, sag, yazi) {
  const q = [p[0] + (sag ? 26 : -26), p[1]], w = 12 * yazi.length + 10;
  const ucX = sag ? q[0] + w : q[0] - w;
  return cizgi(p[0], p[1], ucX, q[1], 'tr-ince') + metin(sag ? q[0] + 4 : q[0] - 4, q[1] - 7, yazi, 'tr-yazi tr-olcu-yazi', ` text-anchor="${sag ? 'start' : 'end'}"`);
}
/** Ø: merkezden geçen çizgi, iki ok çemberin içinde dışa bakar, aci yönünde 'uzat' px dışarı çıkar, omuz ve metin */
export function capOlcu(cx, cy, r, aci, yazi, uzat = 46) {
  const c = Math.cos(aci), s = Math.sin(aci), p1 = [cx - r * c, cy - r * s], p2 = [cx + r * c, cy + r * s], p3 = [cx + (r + uzat) * c, cy + (r + uzat) * s];
  return `<g class="tr-olcu">${cizgi(p1[0], p1[1], p3[0], p3[1], 'tr-ince')}${ok(p1[0], p1[1], aci + Math.PI)}${ok(p2[0], p2[1], aci)}${omuz(p3, c >= 0, yazi)}</g>`;
}
/** R: merkezden yaya, ok ucu yayda dışa bakar; yay dışına uzatılmış omuz. iceri: içbükey yuvarlatma — kılavuz
 *  merkezin ötesine (boşluk tarafına) uzar, metin orada; ok yine yaya merkezden dışa bakar */
export function yaricapOlcu(cx, cy, r, aci, yazi, uzat = 40, { iceri = false } = {}) {
  const c = Math.cos(aci), s = Math.sin(aci), p2 = [cx + r * c, cy + r * s];
  const p3 = iceri ? [cx - uzat * c, cy - uzat * s] : [cx + (r + uzat) * c, cy + (r + uzat) * s];
  return `<g class="tr-olcu">${cizgi(iceri ? p2[0] : cx, iceri ? p2[1] : cy, p3[0], p3[1], 'tr-ince')}${ok(p2[0], p2[1], aci)}${omuz(p3, iceri ? c < 0 : c >= 0, yazi)}</g>`;
}
export const eksen = (x1, y1, x2, y2) => cizgi(x1, y1, x2, y2, 'tr-eksen');
export const merkez = (cx, cy, r, uzat = 10) => eksen(cx - r - uzat, cy, cx + r + uzat, cy) + eksen(cx, cy - r - uzat, cx, cy + r + uzat);
export const gorunur = d => `<path class="tr-gorunur" d="${d}"/>`;
export const gizli = d => `<path class="tr-gizli" d="${d}"/>`;
export const ince = d => `<path class="tr-ince-yol" d="${d}"/>`;
export const yol = P;

/** ISO 128-50 genel tarama: ince, 45°, eşit aralık; iki parça yan yana ise ikincisi −45° */
export function taramaDesen(id, { aci = 45, aralik = 9 } = {}) {
  return `<pattern id="${esc(id)}" patternUnits="userSpaceOnUse" width="${aralik}" height="${aralik}" patternTransform="rotate(${aci})"><line x1="0" y1="0" x2="0" y2="${aralik}" class="tr-tarama-cizgi"/></pattern>`;
}
export const taranmis = (d, id) => `<path class="tr-taranmis" d="${d}" fill="url(#${esc(id)})"/>`;

/** kesit düzlemi izi: ince zincir, uçlarda kalın parça, bakış okları (yon: +1 / −1, iz çizgisine dik), harfler */
export function kesitIzi(a, b, harf, yon = 1) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy), u = [dx / L, dy / L], n = [-u[1] * yon, u[0] * yon];
  const kalin = (p, q) => `<line x1="${r2(p[0])}" y1="${r2(p[1])}" x2="${r2(q[0])}" y2="${r2(q[1])}" class="tr-kesit-uc"/>`;
  const uc = (p, i) => {
    const q = [p[0] + u[0] * 20 * i, p[1] + u[1] * 20 * i], m = [q[0] - u[0] * 10 * i, q[1] - u[1] * 10 * i];
    const okKok = [m[0], m[1]], okUc = [m[0] + n[0] * 30, m[1] + n[1] * 30];
    return kalin(p, q) + cizgi(okKok[0], okKok[1], okUc[0], okUc[1], 'tr-ince') + ok(okUc[0], okUc[1], Math.atan2(n[1], n[0]))
      + metin(okUc[0] + n[0] * 18, okUc[1] + n[1] * 18 + 8, harf, 'tr-yazi tr-harf', ' text-anchor="middle"');
  };
  return `<g class="tr-kesit-izi">${cizgi(a[0], a[1], b[0], b[1], 'tr-eksen')}${uc(a, 1)}${uc(b, -1)}</g>`;
}
/** kırık: (x, y1)–(x, y2) dikey kesme çizgisi, ortada zikzak; kalinlik görünür sınırı */
export function kirik(x, y1, y2, gen = 9) {
  const m = (y1 + y2) / 2;
  return `<path class="tr-ince-yol" d="${P([[x, y1 - 8], [x, m - 12], [x - gen, m - 4], [x + gen, m + 4], [x, m + 12], [x, y2 + 8]])}"/>`;
}
/** poz balonu: r = 17, kılavuz hedefte noktayla biter */
export function balon(x, y, no, hx, hy) {
  const d = Math.hypot(hx - x, hy - y), ux = (hx - x) / d, uy = (hy - y) / d;
  return `<g class="tr-balon">${cizgi(x + ux * 17, y + uy * 17, hx, hy, 'tr-ince')}<circle cx="${r2(hx)}" cy="${r2(hy)}" r="3" class="tr-ok"/><circle cx="${r2(x)}" cy="${r2(y)}" r="17" class="tr-balon-daire"/>${metin(x, y + 7, no, 'tr-yazi tr-balon-no', ' text-anchor="middle"')}</g>`;
}
/** ISO 1302: talaşlı işlem istenen yüzey; sol kol 60° kısa, sağ kol uzun, üstte yatay çizgi ve Ra */
export function yuzey(x, y, Ra) {
  const h = 16, sol = [x - h / Math.tan(Math.PI / 3), y - h], sag = [x + 2 * h / Math.tan(Math.PI / 3), y - 2 * h];
  return `<g class="tr-yuzey"><path class="tr-ince-yol" d="${P([sol, [x, y], sag, [sag[0] + 52, sag[1]]])}"/><path class="tr-ince-yol" d="${P([sol, [x + h / Math.tan(Math.PI / 3), y - h]])}"/>${metin(sag[0] + 4, sag[1] - 6, `Ra ${Ra}`, 'tr-yazi tr-olcu-yazi')}</g>`;
}
/** ISO 2553 köşe kaynağı: ok çizgisi hedefe, referans çizgisi yatay, ok tarafında (çizginin altında) dik üçgen, a ölçüsü solda */
export function kaynak(hx, hy, x, y, a, boy = null) {
  const ref = 120, ucg = 16;
  return `<g class="tr-kaynak">${cizgi(x, y, hx, hy, 'tr-ince')}${ok(hx, hy, Math.atan2(hy - y, hx - x))}${cizgi(x, y, x + ref, y, 'tr-ince')}`
    + `<path class="tr-ince-yol" d="${P([[x + 46, y], [x + 46, y + ucg], [x + 46 + ucg, y]])}"/>`
    + `${metin(x + 40, y + 22, `a${a}`, 'tr-yazi tr-olcu-yazi', ' text-anchor="end"')}${boy ? metin(x + 70, y + 22, boy, 'tr-yazi tr-olcu-yazi') : ''}`
    + `${cizgi(x + ref, y, x + ref + 12, y - 12, 'tr-ince')}${cizgi(x + ref, y, x + ref + 12, y + 12, 'tr-ince')}</g>`;
}
/** ISO 5459 referans: yüzeye oturan dolu üçgen, kare çerçevede harf (yon: üçgenden çerçeveye birim vektör) */
export function datum(x, y, harf, yon = [0, 1]) {
  const n = [-yon[1], yon[0]], t = 9, uc = [x + yon[0] * 40, y + yon[1] * 40];
  const tri = P([[x + n[0] * t, y + n[1] * t], [x - n[0] * t, y - n[1] * t], [x + yon[0] * 14, y + yon[1] * 14]]) + 'Z';
  return `<g class="tr-datum"><path class="tr-ok" d="${tri}"/>${cizgi(x + yon[0] * 14, y + yon[1] * 14, uc[0], uc[1], 'tr-ince')}<rect x="${r2(uc[0] - 16 + yon[0] * 16)}" y="${r2(uc[1] - 16 + yon[1] * 16)}" width="32" height="32" class="tr-kutu"/>${metin(uc[0] + yon[0] * 16, uc[1] + yon[1] * 16 + 8, harf, 'tr-yazi tr-harf', ' text-anchor="middle"')}</g>`;
}
/** ISO 1101 geometrik tolerans simgeleri, çizilmiş (yazı tipine bağlı değil); merkez (cx, cy) */
export const SIMGE = {
  konum: (cx, cy) => `<circle cx="${r2(cx)}" cy="${r2(cy)}" r="7" class="tr-ince"/>${cizgi(cx - 11, cy, cx + 11, cy, 'tr-ince')}${cizgi(cx, cy - 11, cx, cy + 11, 'tr-ince')}`,
  duzlemsellik: (cx, cy) => `<path class="tr-ince-yol" d="${P([[cx - 11, cy + 6], [cx + 5, cy + 6], [cx + 11, cy - 6], [cx - 5, cy - 6]])}Z"/>`,
  diklik: (cx, cy) => cizgi(cx - 11, cy + 8, cx + 11, cy + 8, 'tr-ince') + cizgi(cx, cy + 8, cx, cy - 10, 'tr-ince'),
  paralellik: (cx, cy) => cizgi(cx - 9, cy + 9, cx - 1, cy - 9, 'tr-ince') + cizgi(cx + 1, cy + 9, cx + 9, cy - 9, 'tr-ince'),
  dairesellik: (cx, cy) => `<circle cx="${r2(cx)}" cy="${r2(cy)}" r="9" class="tr-ince"/>`,
};
/** ISO 1101 tolerans çerçevesi: hücreler [simge adı (SIMGE), değer, referans…]; genişlik içeriğe göre */
export function tolerans(x, y, hucreler) {
  let cx = x, s = '';
  hucreler.forEach((h, i) => {
    const simge = i === 0 && SIMGE[h], w = simge ? 40 : Math.max(36, 12 * String(h).length + 18);
    s += `<rect x="${r2(cx)}" y="${r2(y)}" width="${w}" height="34" class="tr-kutu"/>` + (simge ? SIMGE[h](cx + w / 2, y + 17) : metin(cx + w / 2, y + 25, h, 'tr-yazi tr-olcu-yazi', ' text-anchor="middle"'));
    cx += w;
  });
  return `<g class="tr-tolerans">${s}</g>`;
}
/** ISO 5456-2 izdüşüm sembolü (h: büyük çap). birinci açı: kesik koni solda dar ucu solda, daireler sağda */
export function izdusum(x, y, aci = 'birinci', h = 30) {
  const d = h / 2, L = 1.2 * h, k = [[0, -d / 2], [L, -d], [L, d], [0, d / 2]];
  const birinci = aci === 'birinci', koniX = birinci ? x : x + 1.9 * h, daireX = birinci ? x + L + 0.9 * h : x + 0.5 * h;
  const koni = P(k.map(([a, b]) => [koniX + a, y + b])) + 'Z';
  return `<g class="tr-izdusum" aria-label="${birinci ? 'birinci açı izdüşümü' : 'üçüncü açı izdüşümü'}"><path class="tr-gorunur tr-ince-gor" d="${koni}"/>${eksen(koniX - 6, y, koniX + L + 6, y)}<circle cx="${r2(daireX)}" cy="${r2(y)}" r="${r2(d)}" class="tr-gorunur tr-ince-gor"/><circle cx="${r2(daireX)}" cy="${r2(y)}" r="${r2(d / 2)}" class="tr-gorunur tr-ince-gor"/>${merkez(daireX, y, d, 6)}</g>`;
}
export const IZDUSUM_GEO = { birinci: { daireSagda: true }, ucuncu: { daireSagda: false } };

/** ISO 5457 çerçeve. sol dosyalama payı daha geniş; bölge ızgarası: yatayda 1…nx, dikeyde A…; ortalama işaretleri */
export function cerceve(W, H, { sol = 40, pay = 16, nx = 8, ny = 6, bant = 22 } = {}) {
  const x0 = sol, y0 = pay, x1 = W - pay, y1 = H - pay, ic = { x: x0 + bant, y: y0 + bant, w: x1 - x0 - 2 * bant, h: y1 - y0 - 2 * bant };
  let s = `<rect x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}" class="tr-cerceve-dis"/><rect x="${ic.x}" y="${ic.y}" width="${ic.w}" height="${ic.h}" class="tr-cerceve"/>`;
  const harf = i => String.fromCharCode(65 + i);
  let ince = '';
  for (let i = 0; i <= nx; i++) {
    const x = ic.x + ic.w * i / nx;
    if (i > 0 && i < nx) ince += `M${r2(x)} ${y0}V${ic.y}M${r2(x)} ${r2(ic.y + ic.h)}V${y1}`;
    if (i < nx) { const mx = x + ic.w / nx / 2; s += metin(mx, y0 + bant / 2 + 7, i + 1, 'tr-yazi tr-bolge', ' text-anchor="middle"') + metin(mx, y1 - bant / 2 + 7, i + 1, 'tr-yazi tr-bolge', ' text-anchor="middle"'); }
  }
  for (let j = 0; j <= ny; j++) {
    const y = ic.y + ic.h * j / ny;
    if (j > 0 && j < ny) ince += `M${x0} ${r2(y)}H${ic.x}M${r2(ic.x + ic.w)} ${r2(y)}H${x1}`;
    if (j < ny) { const my = y + ic.h / ny / 2 + 7; s += metin(x0 + bant / 2, my, harf(j), 'tr-yazi tr-bolge', ' text-anchor="middle"') + metin(x1 - bant / 2, my, harf(j), 'tr-yazi tr-bolge', ' text-anchor="middle"'); }
  }
  /* ortalama işaretleri: her kenarın ortasında, kesme kenarından iç çerçeveye kalın kısa çizgi */
  const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  s += `<path class="tr-ince-yol" d="${ince}"/><path class="tr-ortala" d="${[[mx, 2, mx, ic.y + 6], [mx, H - 2, mx, ic.y + ic.h - 6], [2, my, ic.x + 6, my], [W - 2, my, ic.x + ic.w - 6, my]].map(([a, b, c, d]) => `M${r2(a)} ${r2(b)}L${r2(c)} ${r2(d)}`).join('')}"/>`;
  /* kesme köşeleri: dört köşede dolu ikizkenar dik üçgen */
  const k = 12;
  s += `<path class="tr-ok" d="${[[0, 0, 1, 1], [W, 0, -1, 1], [0, H, 1, -1], [W, H, -1, -1]].map(([x, y, a, b]) => `${P([[x, y], [x + a * k, y], [x, y + b * k]])}Z`).join('')}"/>`;
  return { svg: `<g class="tr-cerceve-g">${s}</g>`, ic, bolge: (x, y) => `${harf(Math.min(ny - 1, Math.floor((y - ic.y) / (ic.h / ny))))}${Math.min(nx, Math.floor((x - ic.x) / (ic.w / nx)) + 1)}` };
}

/**
 * ISO 7200 düzeninde antet: satırlar [[{ ad, deger, w (pay), buyuk? }]]; sağ alt köşeye hizalanır (x, y sol üst).
 * Alan adı küçük üst satır, değer altında. Toplam genişlik w, satır yükseklikleri h.
 */
export function antet(x, y, w, satirlar, { h = 58 } = {}) {
  let s = `<rect x="${r2(x)}" y="${r2(y)}" width="${r2(w)}" height="${r2(h * satirlar.length)}" class="tr-cerceve"/>`;
  satirlar.forEach((satir, j) => {
    const top = satir.reduce((a, c) => a + (c.w ?? 1), 0); let cx = x;
    const yy = y + j * h;
    if (j) s += cizgi(x, yy, x + w, yy, 'tr-ince');
    satir.forEach((c, i) => {
      const cw = w * (c.w ?? 1) / top;
      if (i) s += cizgi(cx, yy, cx, yy + h, 'tr-ince');
      s += metin(cx + 8, yy + 19, c.ad, 'tr-yazi tr-alan-ad') + metin(cx + 8, yy + h - 6, c.deger, `tr-yazi tr-alan-deger${c.buyuk ? ' tr-alan-buyuk' : ''}`);
      cx += cw;
    });
  });
  return `<g class="tr-antet">${s}</g>`;
}
/** grafik ölçek: uzunluk px, n bölme (siyah / beyaz dönüşümlü), etiketler 0 … toplam (birim) */
export function olcekCubugu(x, y, px, toplam, n = 4, birim = 'mm') {
  let s = '';
  for (let i = 0; i < n; i++) s += `<rect x="${r2(x + px * i / n)}" y="${r2(y)}" width="${r2(px / n)}" height="8" class="${i % 2 ? 'tr-kutu' : 'tr-ok'}"/>`;
  s += metin(x, y + 32, '0', 'tr-yazi tr-olcu-yazi', ' text-anchor="middle"') + metin(x + px, y + 32, `${toplam} ${birim}`, 'tr-yazi tr-olcu-yazi', ' text-anchor="middle"');
  return `<g class="tr-olcek">${s}</g>`;
}
/** revizyon tablosu: başlık satırı + satırlar [rev, açıklama, tarih]; üstten aşağı */
export function revizyon(x, y, w, satirlar, { h = 34 } = {}) {
  const sut = [0.12, 0.62, 0.26], bas = ['Rev', 'Değişiklik', 'Tarih'];
  let s = '';
  [bas, ...satirlar].forEach((r, j) => {
    let cx = x; const yy = y + j * h;
    s += `<rect x="${r2(x)}" y="${r2(yy)}" width="${r2(w)}" height="${h}" class="tr-kutu${j ? '' : ' tr-kutu-bas'}"/>`;
    r.forEach((t, i) => { if (i) s += cizgi(cx, yy, cx, yy + h, 'tr-ince'); s += metin(cx + 8, yy + h - 10, t, j ? 'tr-yazi tr-olcu-yazi' : 'tr-yazi tr-alan-ad'); cx += w * sut[i]; });
  });
  return `<g class="tr-revizyon">${s}</g>`;
}
