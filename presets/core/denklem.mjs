/* DENKLEM ÇEKİRDEĞİ — dizgilenmiş TeX atomlarını satıra yerleştirir ve SVG'ye çizer.
 *
 * Atomlar derleme anında üretilir (scripts/uret-denklem-atomlari.py → STIX glif
 * yolları + kalem vuruşları, presets/equation_theme/atomlar.mjs). Tarayıcıda TeX
 * dizgicisi yok; bu modül yalnız YAPI kurar: satır, kesir, boşluk. Böylece bir
 * türetmede aynı terim satırdan satıra KİMLİĞİYLE taşınabilir (anahtar eşleme).
 *
 * İfade düğümleri:
 *   'T^2'                          atom — anahtar = tex (satırda tekrar: 'm', 'm#2')
 *   { t: 'a^3', k: 'a', rol: 2 }   atom — k: eşleme anahtarı, rol: renk yuvası (1–6)
 *   { pay: […], payda: […], k }    kesir — çubuğun anahtarı k (yoksa 'kesir', 'kesir#2')
 *   { b: 0.3 }                     yatay boşluk (em)
 *   '@(' '@)' '@[' '@]'            kesir boyunda büyük ayraç (üreteçte özel atom)
 *
 * Birim: 1 em = 100; y aşağı; satırın kökeni taban çizgisinin solu.
 */
import { GLIFLER, ATOMLAR } from '../equation_theme/atomlar.mjs';

export { GLIFLER, ATOMLAR };
export { atomlariTopla } from './denklem-agac.mjs';

const EKSEN = 24;        // matematik ekseni: '=' işaretinin ortası (STIX, em/100)
const CUBUK = 5;         // kesir çubuğu kalınlığı
const KESIR_ARA = 11;    // çubuk ile pay/payda arası
const KESIR_KENAR = 10;  // çubuğun pay/paydadan taşması
const ILISKI = new Set(['=', '\\approx', '\\equiv', '<', '>', '\\leq', '\\geq', '\\to', '\\Rightarrow', '\\propto', '\\sim', '\\neq', '\\mapsto']);
const IKILI = new Set(['+', '-', '\\pm', '\\mp', '\\cdot', '\\times']);
const ISLEM = /^\\(ln|log|exp|sin|cos|tan|lim|max|min)$/;
const BOSLUK = { iliski: 26, ikili: 20, islem: 16, kesir: 10 };

const atomTex = d => (typeof d === 'string' ? d : d.t);
const sinif = d => {
  if (typeof d !== 'string' && !('t' in d)) return 'yapi';
  const t = atomTex(d);
  return ILISKI.has(t) ? 'iliski' : IKILI.has(t) ? 'ikili' : ISLEM.test(t) ? 'islem' : 'atom';
};

export function atomBul(tex) {
  const a = ATOMLAR[tex];
  if (!a) throw new Error(`denklem: "${tex}" atomu üretilmemiş — python -X utf8 scripts/uret-denklem-atomlari.py`);
  return a;
}

/* İfadeyi yerleştirir. Dönüş: { ogeler: [{ anahtar, tex, x, y, s, rol, atom }],
 *   cubuklar: [{ anahtar, x, y, w, h, rol }], gruplar: Map(kesir anahtarı → üye anahtarları),
 *   w, u (taban üstü), a (taban altı) }. Kesrin rol'ü çocuklarına miras kalır. */
export function yerlestir(ifade, { olcek = 1 } = {}) {
  const sayac = new Map();
  const anahtarVer = k => {
    const n = (sayac.get(k) || 0) + 1;
    sayac.set(k, n);
    return n === 1 ? k : `${k}#${n}`;
  };
  const ogeler = [];
  let sira = 0;           // yazı sırası: pay → çubuk → payda (kalem bu sırayla yazar)
  const cubuklar = [];
  const gruplar = new Map();

  const satir = (dugumler, x0, y0, s, rm = 0) => {
    let x = x0, u = 0, a = 0;
    let onceki = null, oncekiTekli = false;
    dugumler.forEach((d, i) => {
      if (d && typeof d === 'object' && 'b' in d) { x += d.b * 100 * s; return; }
      const sn = sinif(d);
      // satır başındaki ya da ilişki/işlemden sonraki eksi tekli işarettir: boşluk almaz
      const tekli = sn === 'ikili' && (onceki === null || onceki === 'iliski' || onceki === 'ikili');
      // TeX aralıkları: ilişki kalın, ikili işlem orta, işlem adı (ln) ince; kesrin iki yanında boş ayraç payı
      const ara = (sn === 'iliski' || onceki === 'iliski') ? BOSLUK.iliski
        : ((sn === 'ikili' && !tekli) || (onceki === 'ikili' && !oncekiTekli)) ? BOSLUK.ikili
          : ((sn === 'islem' && onceki) || onceki === 'islem') ? BOSLUK.islem
            : (sn === 'yapi' || onceki === 'yapi') ? BOSLUK.kesir : 0;
      if (i > 0) x += ara * s;
      if (sn === 'yapi') {
        const k = kesir(d, x, y0, s, rm);
        x += k.w; u = Math.max(u, k.u); a = Math.max(a, k.a);
      } else {
        const tex = atomTex(d);
        const atom = atomBul(tex);
        ogeler.push({ n: sira++, anahtar: anahtarVer(typeof d === 'string' ? tex : (d.k ?? tex)), tex, x, y: y0, s,
          rol: typeof d === 'string' ? rm : (d.rol ?? rm), atom });
        x += atom.w * s; u = Math.max(u, atom.u * s); a = Math.max(a, atom.a * s);
      }
      onceki = sn; oncekiTekli = tekli;
    });
    return { w: x - x0, u, a };
  };

  /* Ölçüm için kuru koşu: ogeler/cubuklar'a dokunmadan kutu döndürür. */
  const olc = (dugumler, s) => {
    const kayitO = ogeler.length, kayitC = cubuklar.length;
    const sayacKayit = new Map(sayac), grupKayit = new Map(gruplar);
    const k = satir(dugumler, 0, 0, s);
    ogeler.length = kayitO; cubuklar.length = kayitC;
    gruplar.clear(); for (const [a, b] of grupKayit) gruplar.set(a, b);
    sayac.clear(); for (const [a, b] of sayacKayit) sayac.set(a, b);
    return k;
  };

  const kesir = (d, x0, y0, s, rm) => {
    const rol = d.rol ?? rm;
    const p = olc(d.pay, s), q = olc(d.payda, s);
    const o0 = ogeler.length, c0 = cubuklar.length;
    const w = Math.max(p.w, q.w) + 2 * KESIR_KENAR * s;
    const cy = y0 - EKSEN * s;
    const payY = cy - (CUBUK / 2 + KESIR_ARA) * s - p.a;
    const paydaY = cy + (CUBUK / 2 + KESIR_ARA) * s + q.u;
    satir(d.pay, x0 + (w - p.w) / 2, payY, s, rol);
    const anahtar = anahtarVer(d.k ?? 'kesir');
    cubuklar.push({ n: sira++, anahtar, x: x0 + 2 * s, y: cy - CUBUK / 2 * s, w: w - 4 * s, h: CUBUK * s, rol });
    satir(d.payda, x0 + (w - q.w) / 2, paydaY, s, rol);
    gruplar.set(anahtar, [...ogeler.slice(o0), ...cubuklar.slice(c0)].map(o => o.anahtar));
    return { w, u: y0 - (payY - p.u), a: (paydaY + q.a) - y0 };
  };

  const kutu = satir(ifade, 0, 0, olcek);
  return { ogeler, cubuklar, gruplar, ...kutu };
}

/* Bir öğenin mürekkep kutusu (sahne birimi): { x, y, w, h } */
export function ogeKutusu(o) {
  if ('h' in o && !o.atom) return { x: o.x, y: o.y, w: o.w, h: o.h };
  const a = o.atom;
  return { x: o.x + a.x0 * o.s, y: o.y - a.u * o.s, w: (a.x1 - a.x0) * o.s, h: (a.u + a.a) * o.s };
}

/* Anahtar listesinin (kesir anahtarı grubunu açar) birleşik mürekkep kutusu. */
export function anahtarKutusu(yer, anahtarlar) {
  const ac = k => (yer.gruplar.has(k) ? yer.gruplar.get(k) : [k]);
  const istenen = new Set(anahtarlar.flatMap(ac));
  const kutular = [...yer.ogeler, ...yer.cubuklar].filter(o => istenen.has(o.anahtar)).map(ogeKutusu);
  if (!kutular.length) throw new Error(`denklem: anahtar bulunamadı: ${anahtarlar.join(', ')}`);
  return kutularBirlesimi(kutular);
}

export function kutularBirlesimi(kutular) {
  const x0 = Math.min(...kutular.map(k => k.x)), y0 = Math.min(...kutular.map(k => k.y));
  const x1 = Math.max(...kutular.map(k => k.x + k.w)), y1 = Math.max(...kutular.map(k => k.y + k.h));
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}

const NS = 'http://www.w3.org/2000/svg';
export const svgEl = (ad, nit = {}, ebeveyn) => {
  const el = document.createElementNS(NS, ad);
  for (const [k, v] of Object.entries(nit)) el.setAttribute(k, v);
  if (ebeveyn) ebeveyn.appendChild(el);
  return el;
};

/* Atomun glif yollarını <g> içine çizer (atomun kendi koordinatında). */
export function atomGlifleri(atom, g) {
  for (const [gid, gx, gy, gs] of atom.g) {
    const gl = GLIFLER[gid];
    if (!gl?.d) continue;
    svgEl('path', { d: gl.d, transform: `translate(${gx} ${gy}) scale(${gs})` }, g);
  }
  for (const [x, y, w, h] of atom.r) svgEl('rect', { x, y, width: w, height: h }, g);
  return g;
}

/* Yerleşimi bir <g>'ye çizer; her atom ve çubuk data-k taşır.
 * Dönüş: Map(anahtar → eleman). */
export function cizYerlesim(yer, ebeveyn, { rolSinifi = r => (r ? `dk-rol-${r}` : '') } = {}) {
  const harita = new Map();
  for (const o of yer.ogeler) {
    const g = svgEl('g', { class: `dk-atom ${rolSinifi(o.rol)}`.trim(), 'data-k': o.anahtar,
      transform: `translate(${r2(o.x)} ${r2(o.y)}) scale(${o.s})` }, ebeveyn);
    atomGlifleri(o.atom, g);
    harita.set(o.anahtar, g);
  }
  for (const c of yer.cubuklar) {
    const el = svgEl('rect', { class: `dk-cubuk ${rolSinifi(c.rol)}`.trim(), 'data-k': c.anahtar,
      x: r2(c.x), y: r2(c.y), width: r2(c.w), height: r2(c.h) }, ebeveyn);
    harita.set(c.anahtar, el);
  }
  return harita;
}

export const r2 = v => Math.round(v * 100) / 100;

/* Kendi başına taşınabilir SVG metni (kopyalama için): yollar satır içi. */
export function svgMetni(ifade, { yukseklik = 120, renk = 'currentColor', etiket = '' } = {}) {
  const yer = yerlestir(ifade);
  const pay = 12;
  const vb = [-pay, -yer.u - pay, yer.w + 2 * pay, yer.u + yer.a + 2 * pay].map(r2);
  const kap = document.createElementNS(NS, 'svg');
  kap.setAttribute('viewBox', vb.join(' '));
  kap.setAttribute('height', yukseklik);
  kap.setAttribute('role', 'img');
  if (etiket) kap.setAttribute('aria-label', etiket);
  const g = svgEl('g', { fill: renk }, kap);
  cizYerlesim(yer, g, { rolSinifi: () => '' });
  return kap.outerHTML;
}
