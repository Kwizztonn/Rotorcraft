/* FİLM KATMANI — film üstü yazı katmanı için düzen ve çizim (Canvas 2D). Saf düzen fonksiyonları DOM'suz,
 * node'da sınanır; çizim fonksiyonları bir CanvasRenderingContext2D alır. Her şey t'nin saf fonksiyonudur:
 * önizlemede ve kare-doğru kayıtta aynı kod aynı kareyi çizer.
 *
 * AYAP ve HELIOS-NET filmlerinden (skills/direct-science-film/references/dersler-ayap-helios.md §3):
 *   • etiket kameraya bağlı kaymaz → köşede SABİT panel; köşe ölçülerek seçilir (koseSec)
 *   • alt etiketler değiştirilmez, BİRİKİR; en son açılan etkin (kılavuz + altın madde imi)
 *   • kılavuz yazının üstünden geçmez: blok iç kenarında ortak hizada biter (panelDuzeni.kenarX)
 *   • okunurluk: kutu yok, kenarı sönen koyu elips perde
 *   • okuma süresi = kelime / (195 k/dk) + 0,5 sn; giriş/çıkış animasyonu bundan düşülür (okumaSuresi)
 *
 *   kademeler(W, H)                        G1 · G2 · G3 · G4 punto ölçüleri (ref = min(W, H)), çizgi kalınlığı
 *   okumaSuresi(metin, { kdk, giris, cikis })  { kelime, gereken, pencere }  (pencere = gereken + giriş + çıkış)
 *   koseSec(ornekler, { kenarX, kenarY })  çapa örneklerinin (0..1 ekran) en az düştüğü köşe + sayım
 *   kilavuzYolu(x0, y0, x1, y1)            45° + yatay kıl çizgi noktaları
 *   panelDuzeni({ W, H, kose, g, satirlar, olc, mx, my })  blok kutusu, satır konumları, kılavuz kenarı
 *   kilavuzYaziyiKeserMi(yol, kutular)     kılavuz parçalarından biri bir yazı kutusunu kesiyor mu
 *   parcaPaneliCiz(ctx, ayar)              parça + biriken alt etiketler + kılavuzlar + perde (Canvas 2D)
 *
 * Doğrulama: node scripts/validate-film-katman.mjs
 */

const doy = (x, a, b) => Math.min(1, Math.max(0, (x - a) / (b - a)));
const cikisEgri = x => 1 - Math.pow(1 - x, 3);
export const pencere = (t, bas, son, gir = 0.3, cik = 0.4) => doy(t, bas, bas + gir) * (1 - doy(t, son - cik, son));

/** Punto kademeleri (HELIOS-NET katman.mjs ile aynı oranlar): ≤ 5 kademe G1×1,15 · G2 · G3 · G4 · G4×0,8. */
export function kademeler(W, H) {
  const ref = Math.min(W, H);
  return { ref, G1: ref * 0.07, G2: ref * 0.034, G3: ref * 0.025, G4: ref * 0.0165, cizgi: Math.max(1, ref / 900) };
}

/** Okuma süresi: harf ya da rakam taşıyan sözcükler sayılır ("·", "→", "×" sayılmaz). 195 k/dk text_motion ile aynı. */
export function okumaSuresi(metin, { kdk = 195, giris = 0.4, cikis = 0.3, pay = 0.5 } = {}) {
  const kelime = String(metin || '').split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
  const gereken = kelime / (kdk / 60) + pay;
  return { kelime, gereken, pencere: gereken + giris + cikis };
}

/** Köşe seçimi: ornekler = [{ x, y }] (0..1, bölüm boyunca çapa izdüşümleri). Her köşe bölgesine düşen örnek
 *  sayılır; en az düşen köşe döner (eşitlikte üst köşeler ve sağ önce: okuma sırası + HELIOS-NET tercihi). */
export function koseSec(ornekler, { kenarX = 0.38, kenarY = 0.42 } = {}) {
  const bolge = {
    sagUst: p => p.x > 1 - kenarX && p.y < kenarY, solUst: p => p.x < kenarX && p.y < kenarY,
    sagAlt: p => p.x > 1 - kenarX && p.y > 1 - kenarY, solAlt: p => p.x < kenarX && p.y > 1 - kenarY,
  };
  const sayim = Object.fromEntries(Object.keys(bolge).map(k => [k, ornekler.filter(bolge[k]).length]));
  const kose = Object.keys(bolge).reduce((a, b) => (sayim[b] < sayim[a] ? b : a));
  return { kose, sayim };
}

/** 45° + yatay kıl çizgi (AYAP v15 dili): dik fark yatayı aşarsa önce dikey, sonra 45°. */
export function kilavuzYolu(x0, y0, x1, y1) {
  const dx = x1 - x0, dy = y1 - y0, yon = Math.sign(dx) || 1, dik = Math.sign(dy) || 1;
  if (Math.abs(dy) < Math.abs(dx)) return [[x0, y0], [x0 + yon * Math.abs(dy), y1], [x1, y1]];
  return [[x0, y0], [x0, y0 + dik * (Math.abs(dy) - Math.abs(dx))], [x1, y1]];
}

/**
 * Panel düzeni. satirlar: [{ id, tur: 'no'|'ad'|'aciklama'|'alt', metin }] (yukarıdan aşağı).
 * olc(metin, tur) → piksel genişlik (çizimde ctx.measureText; sınamada sabit genişlik).
 * Dönüş: { kose, hiza, x, blok: {x, y, w, h}, kenarX, satirlar: [{ id, tur, x, y, w, kutu }] }.
 * Blok alt köşelerde aşağıdan yukarı büyümez: satır yerleri SON satır sayısına göre baştan ayrılır
 * (biriken alt etiket yerini önceden bulur, blok zıplamaz).
 */
export function panelDuzeni({ W, H, kose = 'sagUst', g = kademeler(W, H), satirlar, olc, mx = W * 0.06, my = H * 0.075 }) {
  const sag = kose.startsWith('sag'), alt = kose.endsWith('Alt'), hiza = sag ? 'right' : 'left', x = sag ? W - mx : mx;
  const adim = { no: g.G2 * 1.2, ad: g.G3 * 1.45, aciklama: g.G4 * 2.3, alt: g.G4 * 1.9 };
  const boy = { no: g.G4, ad: g.G2, aciklama: g.G3, alt: g.G4 };
  // taban çizgileri: her satır bir öncekinin altına, türüne göre aralıkla
  const yerler = []; let y = 0;
  satirlar.forEach((s, i) => { if (i > 0) y += adim[satirlar[i - 1].tur] ?? g.G4 * 1.9; yerler.push(y); });
  const yukseklik = y + g.G4 * 1.2;
  const y0 = alt ? H - my - yukseklik : my + g.G4 * 1.2;
  const genislikler = satirlar.map(s => olc(s.metin, s.tur) + (s.tur === 'alt' ? g.G4 * 1.0 : 0));
  const blokW = Math.max(0, ...genislikler);
  const kenarX = sag ? x - blokW - g.G4 * 0.9 : x + blokW + g.G4 * 0.9;
  const out = satirlar.map((s, i) => {
    const yy = y0 + yerler[i], w = genislikler[i], kx = sag ? x - w : x, b = boy[s.tur] ?? g.G4;
    return { id: s.id, tur: s.tur, x, y: yy, w, kutu: { x: kx, y: yy - b * 0.85, w, h: b * 1.1 } };
  });
  const blok = { x: sag ? x - blokW : x, y: y0 - g.G4 * 1.2, w: blokW, h: yukseklik + g.G4 * 1.2 };
  return { kose, hiza, x, blok, kenarX, satirlar: out };
}

/** Kılavuz yolunun herhangi bir parçası kutulardan birini kesiyor mu (kenar teması sayılmaz). */
export function kilavuzYaziyiKeserMi(yol, kutular, pay = 0.5) {
  const icinde = (px, py, k) => px > k.x + pay && px < k.x + k.w - pay && py > k.y + pay && py < k.y + k.h - pay;
  for (let i = 1; i < yol.length; i++) {
    const [ax, ay] = yol[i - 1], [bx, by] = yol[i], n = Math.max(2, Math.ceil(Math.hypot(bx - ax, by - ay)));
    for (let j = 0; j <= n; j++) { const u = j / n, px = ax + (bx - ax) * u, py = ay + (by - ay) * u; if (kutular.some(k => icinde(px, py, k))) return true; }
  }
  return false;
}

/* ---------------- çizim (Canvas 2D) ---------------- */
const SERIF = '"Source Serif 4", Georgia, serif', SANS = '"Source Sans 3", system-ui, sans-serif';
const STIL = g => ({
  no: { font: `600 ${Math.round(g.G4)}px ${SANS}`, aralik: g.G4 * 0.15 },
  ad: { font: `500 ${Math.round(g.G2)}px ${SERIF}`, aralik: 0 },
  aciklama: { font: `400 ${Math.round(g.G3)}px ${SANS}`, aralik: 0 },
  alt: { font: `600 ${Math.round(g.G4)}px ${SANS}`, aralik: g.G4 * 0.16 },
  deger: { font: `400 ${Math.round(g.G4)}px ${SANS}`, aralik: 0 },
});
function yaz(ctx, stil, metin, x, y, hiza, renk, alfa = 1) {
  ctx.save(); ctx.font = stil.font; if ('letterSpacing' in ctx) ctx.letterSpacing = `${stil.aralik.toFixed(2)}px`;
  ctx.textAlign = hiza; ctx.textBaseline = 'alphabetic'; ctx.fillStyle = renk; ctx.globalAlpha *= alfa; ctx.fillText(metin, x, y); ctx.restore();
}
function olcer(ctx, g) {
  const st = STIL(g);
  return (metin, tur) => { ctx.save(); ctx.font = st[tur === 'alt' ? 'alt' : tur].font; if ('letterSpacing' in ctx) ctx.letterSpacing = `${st[tur === 'alt' ? 'alt' : tur].aralik.toFixed(2)}px`; const w = ctx.measureText(metin).width; ctx.restore(); return w; };
}
function cizgiCiz(ctx, yol, f, renk, kalinlik, alfa) {
  if (f <= 0) return;
  const parca = yol.slice(1).map((q, i) => Math.hypot(q[0] - yol[i][0], q[1] - yol[i][1])), uz = parca.reduce((a, b) => a + b, 0) * f;
  ctx.save(); ctx.globalAlpha *= alfa; ctx.strokeStyle = renk; ctx.lineWidth = kalinlik; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(...yol[0]); let d = 0;
  for (let i = 1; i < yol.length; i++) {
    if (d + parca[i - 1] <= uz) { ctx.lineTo(...yol[i]); d += parca[i - 1]; }
    else { const u = (uz - d) / (parca[i - 1] || 1); ctx.lineTo(yol[i - 1][0] + (yol[i][0] - yol[i - 1][0]) * u, yol[i - 1][1] + (yol[i][1] - yol[i - 1][1]) * u); break; }
  }
  ctx.stroke(); ctx.restore();
}
function isaretCiz(ctx, x, y, r, renk, alfa) {
  ctx.save(); ctx.globalAlpha *= alfa; ctx.fillStyle = 'rgba(10,12,16,0.55)'; ctx.beginPath(); ctx.arc(x, y, r * 2.4, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = renk; ctx.lineWidth = r * 0.4; ctx.stroke(); ctx.fillStyle = renk; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.restore();
}

/**
 * Parça paneli çizimi. ayar:
 *   t, W, H, kose, tema { yazi, soluk, vurgu }
 *   parca { no, ad, aciklama, bas, son, capa: {x, y} | null }
 *   altlar [{ ad, deger, bas, capa: {x, y} | null }]  — bas sırasına göre; biriken liste, en son açılan etkin
 * Döner: { duzen, etkin } (denetim/kayıt için).
 */
export function parcaPaneliCiz(ctx, { t, W, H, kose = 'sagUst', tema = { yazi: '#F4EEE1', soluk: '#CFC7B8', vurgu: '#D3B26A' }, parca, altlar = [] }) {
  const a = pencere(t, parca.bas, parca.son, 0.3, 0.45);
  if (a <= 0) return null;
  const g = kademeler(W, H), st = STIL(g), olc = olcer(ctx, g), tr = t - parca.bas;
  const sirali = [...altlar].sort((p, q) => p.bas - q.bas);
  const satirlar = [
    { id: 'no', tur: 'no', metin: parca.no ?? '' }, { id: 'ad', tur: 'ad', metin: parca.ad }, { id: 'aciklama', tur: 'aciklama', metin: parca.aciklama ?? '' },
    ...sirali.map((s, i) => ({ id: `alt${i}`, tur: 'alt', metin: `${s.ad}  ·  ${s.deger}` })),
  ];
  const d = panelDuzeni({ W, H, kose, g, satirlar, olc });
  const etkin = sirali.filter(s => t >= s.bas).at(-1) ?? null, sag = d.hiza === 'right';
  ctx.save(); ctx.globalAlpha = a;
  // okunurluk perdesi: kenarı sönen koyu elips
  { const cx = d.blok.x + d.blok.w / 2, cy = d.blok.y + d.blok.h / 2;
    ctx.save(); ctx.translate(cx, cy); ctx.scale(d.blok.w * 0.78 + g.G4 * 1.5, d.blok.h * 0.95 + g.G4);
    const rg = ctx.createRadialGradient(0, 0, 0, 0, 0, 1); rg.addColorStop(0, 'rgba(6,7,10,0.58)'); rg.addColorStop(0.62, 'rgba(6,7,10,0.42)'); rg.addColorStop(1, 'rgba(6,7,10,0)');
    ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(0, 0, 1, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
  const [sNo, sAd, sAc] = d.satirlar;
  yaz(ctx, st.no, sNo.tur && parca.no ? parca.no : '', sNo.x, sNo.y, d.hiza, tema.vurgu, cikisEgri(doy(tr, 0.1, 0.4)));
  yaz(ctx, st.ad, parca.ad, sAd.x, sAd.y, d.hiza, tema.yazi, cikisEgri(doy(tr, 0.15, 0.55)));
  yaz(ctx, st.aciklama, parca.aciklama ?? '', sAc.x, sAc.y, d.hiza, tema.soluk, cikisEgri(doy(tr, 0.35, 0.75)));
  // parça kılavuzu: blok iç kenarına; alt etiket etkinken %20'ye söner
  if (parca.capa) {
    const son = etkin ? 1 - 0.8 * cikisEgri(doy(t - etkin.bas, 0, 0.4)) : 1;
    cizgiCiz(ctx, kilavuzYolu(parca.capa.x, parca.capa.y, d.kenarX, sAd.y - g.G2 * 0.32), cikisEgri(doy(tr, 0.12, 0.6)), tema.vurgu, g.cizgi * 1.15, son);
    isaretCiz(ctx, parca.capa.x, parca.capa.y, g.ref * 0.0042 * (etkin ? 0.8 : 1), tema.vurgu, son * Math.min(1, tr / 0.35));
  }
  sirali.forEach((s, i) => {
    const ts = t - s.bas; if (ts < -0.05) return;
    const satir = d.satirlar[3 + i], akt = s === etkin, gir = cikisEgri(doy(ts, 0, 0.3)), alfa = gir * (akt ? 1 : 0.8);
    const wAd = olc(s.ad, 'alt'), wTop = satir.w - g.G4, xBas = sag ? satir.x - g.G4 * 1.0 - wTop : satir.x + g.G4 * 1.0;
    ctx.save(); ctx.globalAlpha *= alfa; ctx.fillStyle = akt ? tema.vurgu : tema.soluk;
    ctx.beginPath(); ctx.arc(sag ? satir.x - g.G4 * 0.25 : satir.x + g.G4 * 0.25, satir.y - g.G4 * 0.33, g.G4 * (akt ? 0.24 : 0.17), 0, Math.PI * 2); ctx.fill(); ctx.restore();
    yaz(ctx, st.alt, s.ad, xBas, satir.y, 'left', akt ? tema.yazi : tema.soluk, alfa);
    yaz(ctx, st.deger, `  ·  ${s.deger}`, xBas + wAd, satir.y, 'left', tema.soluk, alfa);
    if (akt && s.capa) {
      cizgiCiz(ctx, kilavuzYolu(s.capa.x, s.capa.y, d.kenarX, satir.y - g.G4 * 0.33), cikisEgri(doy(ts, 0.05, 0.45)), tema.vurgu, g.cizgi * 1.15, gir);
      isaretCiz(ctx, s.capa.x, s.capa.y, g.ref * 0.0034, tema.vurgu, gir);
    }
  });
  ctx.restore();
  return { duzen: d, etkin: etkin?.ad ?? null };
}
