/* VEKTÖR MERCEĞİ — büyük vektörlerin ucundaki KÜÇÜK farkı okunur kılar (Canvas 2D).
 *
 * Sorun: hız üçgeninde (V = V_p + v∞, v = v_c + ΔV) fark vektörü toplamın
 * %5–15'i kadardır. Tek ölçekte çizince fark 8–20 px'e iner, üç ok başı aynı
 * noktaya yığılır, etiketler üst üste biner (olc-oklar.mjs bunu "yigin",
 * "metin", "kisa" diye ölçer). Ölçeği büyütmek toplam vektörü taşırır.
 *
 * Çözüm (figür büyüteci): asıl çizim GERÇEK ölçekte, sade kalır (etiketsiz).
 * Uç bölgesi, yanda ×N yazılı dairesel bir mercekte büyütülür: mercek içinde
 * okların kuyrukları dışarıdan girer, başlar normal boyutta çizilir, etiketler
 * çakışma denetimiyle yerleşir. Büyütme oranı ekranda yazılıdır — ölçek gizlenmez.
 *
 *   vektorMercegi(ctx, {
 *     odak: [x, y], odakR: 14,                  // asıl çizimde büyütülen daire
 *     merkez: [x, y], R: 70,                    // mercek dairesi (ekranda)
 *     vektorler: [{ a: [x, y], b: [x, y], renk, kalinlik, etiket, kesik }],
 *     cemberler: [{ m: [x, y], r }],            // asıl koordinatta (kesikli çizilir)
 *     zemin: '#0c0f14', cerceve: 'rgba(255,255,255,.35)', yazi: '#cfd6e2', font: '11px ui-monospace, monospace',
 *   });
 * Dönen: { m (büyütme), kutular (yerleşen etiket kutuları) }
 *
 * etiketYerlestir(ctx, adaylar, engeller): genel çakışmasız etiket seçici; bir
 * etiketin 8 aday konumundan çizgilere ve öteki etiketlere değmeyen ilkini seçer. */
import { okCanvas } from './isaretci.mjs';

const kutuCakisir = (a, b, p = 2) => a.x0 < b.x1 + p && b.x0 < a.x1 + p && a.y0 < b.y1 + p && b.y0 < a.y1 + p;
/* bir doğru parçası kutuya giriyor mu (Liang–Barsky) */
function parcaKutu(p, q, k, p0 = 1) {
  let t0 = 0, t1 = 1;
  const dx = q[0] - p[0], dy = q[1] - p[1];
  const kenar = [[-dx, p[0] - (k.x0 - p0)], [dx, (k.x1 + p0) - p[0]], [-dy, p[1] - (k.y0 - p0)], [dy, (k.y1 + p0) - p[1]]];
  for (const [pp, qq] of kenar) {
    if (pp === 0) { if (qq < 0) return false; continue; }
    const r = qq / pp;
    if (pp < 0) { if (r > t1) return false; if (r > t0) t0 = r; } else { if (r < t0) return false; if (r < t1) t1 = r; }
  }
  return true;
}

/**
 * Etiketleri çakışmasız yerleştir. adaylar: [{ metin, x, y, uzak, renk }] — (x, y) çapa
 * (genelde ok ucu), uzak: çapadan uzaklık. engeller: { parcalar: [[p, q]], kutular: [] }.
 * icinde(kutu) → false dönen konumlar elenir (ör. mercek dairesi dışı).
 */
/* a→b parçasının daire içinde kalan başlangıcı (a dışarıdaysa daireye girdiği nokta) */
function kirp(a, b, m, r) {
  if (Math.hypot(a[0] - m[0], a[1] - m[1]) <= r) return a;
  const dx = b[0] - a[0], dy = b[1] - a[1], fx = a[0] - m[0], fy = a[1] - m[1];
  const A = dx * dx + dy * dy, B = 2 * (fx * dx + fy * dy), C = fx * fx + fy * fy - r * r, D = B * B - 4 * A * C;
  if (D < 0 || A === 0) return a;
  const t = (-B - Math.sqrt(D)) / (2 * A);
  return t >= 0 && t <= 1 ? [a[0] + dx * t, a[1] + dy * t] : a;
}

export function etiketYerlestir(ctx, adaylar, engeller = {}, icinde = () => true) {
  const kutular = [...(engeller.kutular || [])], parcalar = engeller.parcalar || [];
  const sonuc = [];
  const yonler = [[1, -1], [1, 1], [-1, -1], [-1, 1], [1, 0], [-1, 0], [0, -1], [0, 1]];
  for (const e of adaylar) {
    if (e.font) ctx.font = e.font;                        /* etikete özgü yazı tipiyle ölç */
    const w = ctx.measureText(e.metin).width, h = (parseFloat(ctx.font.match(/(\d+(?:\.\d+)?)px/)?.[1]) || 11) * 1.15;
    let secilen = null, enIyi = null;
    /* önce asıl çapa, sonra yedek çapalar (ör. okun gövde ortası); her biri için artan uzaklık */
    for (const c of [e, ...(e.yedek || [])]) {
    const tercih = c.yon ? [c.yon, ...yonler] : yonler;
    const u0 = c.uzak ?? e.uzak ?? 8;
    for (const uzak of [u0, u0 + 10, u0 + 22, u0 + 36]) {
      for (const [ux, uy] of tercih) {
        const n = Math.hypot(ux, uy) || 1;
        const cx = c.x + ux / n * uzak, cy = c.y + uy / n * uzak;
        const x0 = ux > .3 ? cx : ux < -.3 ? cx - w : cx - w / 2;
        const y0 = uy > .3 ? cy : uy < -.3 ? cy - h : cy - h / 2;
        const k = { x0, y0, x1: x0 + w, y1: y0 + h };
        if (!icinde(k)) continue;
        const ceza = kutular.filter(b => kutuCakisir(k, b)).length * 10 + parcalar.filter(([p, q]) => parcaKutu(p, q, k)).length;
        if (ceza === 0) { secilen = k; break; }
        if (!enIyi || ceza < enIyi.ceza) enIyi = { ...k, ceza };
      }
      if (secilen) break;
    }
    if (secilen) break;
    }
    const k = secilen || enIyi;
    if (!k) continue;
    kutular.push(k);
    sonuc.push({ ...e, kutu: k });
  }
  return sonuc;
}

/**
 * Vektörü çiz; `kaydir` px verilirse ok, ölçü oku gibi dik yönde kaydırılır ve uçlarından
 * ince yardımcı çizgiler çekilir — aynı doğru üzerindeki vektörler (Hohmann'da v, v_c, ΔV)
 * birbirinin gövdesini örtmez. Dönen: ekranda çizilen [a, b] parçası.
 */
export function vektorCiz(ctx, v) {
  let { a, b } = v;
  if (v.kaydir) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, k = v.kaydir;
    const nx = -(b[1] - a[1]) / L * k, ny = (b[0] - a[0]) / L * k;
    const a2 = [a[0] + nx, a[1] + ny], b2 = [b[0] + nx, b[1] + ny];
    ctx.save(); ctx.strokeStyle = v.renk; ctx.globalAlpha *= .55; ctx.lineWidth = 1; ctx.setLineDash([2, 2]);
    ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(a2[0] + nx * .25, a2[1] + ny * .25); ctx.moveTo(b[0], b[1]); ctx.lineTo(b2[0] + nx * .25, b2[1] + ny * .25); ctx.stroke(); ctx.restore();
    a = a2; b = b2;
  }
  okCanvas(ctx, { x1: a[0], y1: a[1], x2: b[0], y2: b[1], renk: v.renk, kalinlik: v.kalinlik ?? 1.8, kesik: v.kesik,
    bosluk: v.bosluk ?? [0, 0], bas: v.bas ?? { boy: Math.max(8, (v.kalinlik ?? 1.8) * 4.5) } });
  return [a, b];
}

/** Fark vektörü ilk/son vektörle neredeyse aynı doğrultudaysa (≤ esik derece) true. */
export function dogrusal(fark, ref, esik = 12) {
  const c = (fark[0] * ref[0] + fark[1] * ref[1]) / ((Math.hypot(...fark) * Math.hypot(...ref)) || 1);
  return Math.abs(c) >= Math.cos(esik * Math.PI / 180);
}

/** Vektör etiketi adayı: gövdenin ortası, ağırlık merkezinden UZAĞA dik yönde. */
export function vektorEtiketi(v, agirlik, uzak = 7) {
  const mx = (v.a[0] + v.b[0]) / 2, my = (v.a[1] + v.b[1]) / 2;
  const L = Math.hypot(v.b[0] - v.a[0], v.b[1] - v.a[1]) || 1;
  let nx = -(v.b[1] - v.a[1]) / L, ny = (v.b[0] - v.a[0]) / L;
  if (agirlik && (mx - agirlik[0]) * nx + (my - agirlik[1]) * ny < 0) { nx = -nx; ny = -ny; }
  return { metin: v.etiket, renk: v.renk, x: mx, y: my, uzak, yon: [nx, ny] };
}

/**
 * Merceğin neye odaklanacağı: üçgenin uç bölgesi (merkez + iki uç) mercekte sığıyor VE iki uç
 * en az `ayrim` px ayrılıyorsa hepsi; değilse iki uca yakınlaşılır (merkez dışarıda kalabilir,
 * oklar mercek kenarından girer). Dönen { odak, odakR } (asıl çizim pikselinde).
 */
export function mercekCercevesi(merkezNokta, uc1, uc2, R, { doluluk = .76, ayrim = 30 } = {}) {
  const pts = [merkezNokta, uc1, uc2];
  const x0 = Math.min(...pts.map(p => p[0])), x1 = Math.max(...pts.map(p => p[0]));
  const y0 = Math.min(...pts.map(p => p[1])), y1 = Math.max(...pts.map(p => p[1]));
  const odak = [(x0 + x1) / 2, (y0 + y1) / 2];
  const yaricap = Math.max(...pts.map(p => Math.hypot(p[0] - odak[0], p[1] - odak[1])), 1) / doluluk;
  const d = Math.hypot(uc1[0] - uc2[0], uc1[1] - uc2[1]);
  if (d * R / yaricap >= ayrim) return { odak, odakR: yaricap };
  return { odak: [(uc1[0] + uc2[0]) / 2, (uc1[1] + uc2[1]) / 2], odakR: Math.max(.5, d * R / ayrim) };
}

export function vektorMercegi(ctx, s) {
  const { odak, odakR, merkez, R, vektorler = [], cemberler = [] } = s;
  if (!(odakR > 0) || !(R > 0)) return null;
  const m = R / odakR;
  const T = p => [merkez[0] + (p[0] - odak[0]) * m, merkez[1] + (p[1] - odak[1]) * m];
  const font = s.font || '11px ui-monospace, monospace';
  ctx.save();
  /* asıl çizimdeki büyütülen bölge + iki teğete yakın bağlantı çizgisi */
  ctx.strokeStyle = s.cerceve || 'rgba(255,255,255,.35)'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(odak[0], odak[1], odakR, 0, Math.PI * 2); ctx.stroke();
  const dx = merkez[0] - odak[0], dy = merkez[1] - odak[1], D = Math.hypot(dx, dy) || 1;
  const nx = -dy / D, ny = dx / D;
  ctx.globalAlpha = .55;
  for (const s2 of [1, -1]) {
    ctx.beginPath();
    ctx.moveTo(odak[0] + nx * odakR * s2, odak[1] + ny * odakR * s2);
    ctx.lineTo(merkez[0] + nx * R * s2, merkez[1] + ny * R * s2);
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
  /* mercek: opak zemin, kırpılmış içerik */
  ctx.fillStyle = s.zemin || '#0c0f14';
  ctx.beginPath(); ctx.arc(merkez[0], merkez[1], R, 0, Math.PI * 2); ctx.fill();
  ctx.save();
  ctx.beginPath(); ctx.arc(merkez[0], merkez[1], R - 1, 0, Math.PI * 2); ctx.clip();
  for (const c of cemberler) {
    const p = T(c.m);
    ctx.strokeStyle = c.renk || 'rgba(255,255,255,.3)'; ctx.lineWidth = 1; ctx.setLineDash([3, 4]);
    ctx.beginPath(); ctx.arc(p[0], p[1], c.r * m, 0, Math.PI * 2); ctx.stroke(); ctx.setLineDash([]);
  }
  const parcalar = [];
  for (const v of vektorler) {
    let a = T(v.a); const b = T(v.b);
    /* kuyruk mercek dışındaysa kenara çek: başın ve gövdenin görünen kısmı aynı, geometri kısalmaz */
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (L > R * 3) a = [b[0] - (b[0] - a[0]) / L * R * 3, b[1] - (b[1] - a[1]) / L * R * 3];
    parcalar.push(vektorCiz(ctx, { ...v, a, b }));
  }
  /* etiketler: ok uçlarına, çizgilere ve birbirine değmeden, mercek içinde */
  ctx.font = font; ctx.textBaseline = 'top'; ctx.textAlign = 'left';
  const icinde = k => [[k.x0, k.y0], [k.x1, k.y0], [k.x0, k.y1], [k.x1, k.y1]].every(([x, y]) => Math.hypot(x - merkez[0], y - merkez[1]) < R - 4);
  /* etiket: gövdenin mercekte GÖRÜNEN kısmının ortası, dik yönde; uçlardaki başlar engel */
  const gorunen = vektorler.map((v, i) => ({ ...v, a: parcalar[i][0], b: parcalar[i][1] }));
  const gx = gorunen.reduce((t, v) => t + v.b[0], 0) / (gorunen.length || 1), gy = gorunen.reduce((t, v) => t + v.b[1], 0) / (gorunen.length || 1);
  const adaylar = gorunen.filter(v => v.etiket).map(v => {
    /* kuyruğu mercek dışında kalan uzun vektörde etiket ucun yakınına (görünen kısım) */
    const ic = kirp(v.a, v.b, merkez, R - 6);
    return vektorEtiketi({ ...v, a: ic }, [gx, gy], 6);
  });
  const baslar = gorunen.map(v => ({ x0: v.b[0] - 8, y0: v.b[1] - 8, x1: v.b[0] + 8, y1: v.b[1] + 8 }));
  const kutular = etiketYerlestir(ctx, adaylar, { parcalar, kutular: baslar }, icinde);
  for (const e of kutular) {
    ctx.fillStyle = s.zemin || '#0c0f14'; ctx.globalAlpha = .8;
    ctx.fillRect(e.kutu.x0 - 2, e.kutu.y0 - 1, e.kutu.x1 - e.kutu.x0 + 4, e.kutu.y1 - e.kutu.y0 + 2);
    ctx.globalAlpha = 1; ctx.fillStyle = e.renk || s.yazi || '#cfd6e2';
    ctx.fillText(e.metin, e.kutu.x0, e.kutu.y0 + 1);
  }
  ctx.restore();
  ctx.strokeStyle = s.cerceve || 'rgba(255,255,255,.35)'; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.arc(merkez[0], merkez[1], R, 0, Math.PI * 2); ctx.stroke();
  /* büyütme oranı: ölçek gizlenmez */
  const oran = `×${m >= 10 ? Math.round(m) : (Math.round(m * 10) / 10).toString().replace('.', ',')}`;
  ctx.font = font; ctx.textBaseline = 'middle'; ctx.textAlign = 'center';
  const ox = merkez[0], oy = merkez[1] + R + 13;          // rozet dairenin altında, içeriği örtmez
  const w = ctx.measureText(oran).width + 8;
  ctx.fillStyle = s.zemin || '#0c0f14'; ctx.fillRect(ox - w / 2, oy - 8, w, 16);
  ctx.strokeStyle = s.cerceve || 'rgba(255,255,255,.35)'; ctx.strokeRect(ox - w / 2, oy - 8, w, 16);
  ctx.fillStyle = s.yazi || '#cfd6e2'; ctx.fillText(oran, ox, oy);
  ctx.restore();
  return { m, kutular };
}
