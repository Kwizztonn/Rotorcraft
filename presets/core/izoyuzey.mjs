/* izoyuzey.mjs — skaler alanın eş-değer yüzeyi (naive surface nets). three'siz, DOM'suz; Node'da sınanır.

   Neden: CR3BP'de "aşılamaz enerji sınırı" bir EĞRİ değil, (x, y, z) uzayında 2Ω(x, y, z) = C yüzeyidir
   (sıfır-hız yüzeyi, Hill bölgesinin sınırı). Düz-çizgi 2B kesit yerine bu yüzeyi göstermek için hacimden
   üçgen ağ çıkarmak gerekir. Surface nets (Gibson 1998, "Constrained elastic surface nets"; burada sadeleştirilmiş
   naive sürüm): işaret değiştiren her hücreye BİR köşe (kenar kesişimlerinin ortalaması), işaret değiştiren her
   ızgara kenarına onu çevreleyen dört hücrenin köşelerinden BİR dörtgen. Tablo gerektirmez, ağ kapalıdır
   (yüzey kutu sınırını kesmiyorsa her kenar tam iki üçgende — scripts/validate-cr3bp.mjs sınar).

   Kullanım:
     const g = izgaraOrnekle((x, y, z) => f, { min: [x0, y0, z0], max: [x1, y1, z1], n: [nx, ny, nz] });
     const ag = esDegerYuzey(g, seviye, { egim: (x, y, z) => [fx, fy, fz] });   // egim isteğe bağlı (yoksa sonlu fark)
     → { konum: Float32Array, normal: Float32Array, indeks: Uint32Array, kose, ucgen }
   Normaller EĞİMİN TERSİ yönünde (f'nin azaldığı tarafa) bakar ve üçgen sarımı normalle tutarlıdır (CCW dışa). */

export function izgaraOrnekle(f, { min, max, n }) {
  const [nx, ny, nz] = n, d = new Float32Array(nx * ny * nz);
  const h = [0, 1, 2].map(a => (max[a] - min[a]) / (n[a] - 1));
  for (let k = 0; k < nz; k++) { const z = min[2] + k * h[2];
    for (let j = 0; j < ny; j++) { const y = min[1] + j * h[1];
      for (let i = 0; i < nx; i++) d[i + nx * (j + ny * k)] = f(min[0] + i * h[0], y, z); } }
  return { d, n: [nx, ny, nz], min: min.slice(), max: max.slice(), h };
}

export function esDegerYuzey(g, seviye, { egim = null, kirp = null } = {}) {
  const { d, n: [nx, ny, nz], min, h } = g;
  const id = (i, j, k) => i + nx * (j + ny * k);
  const hucre = new Int32Array((nx - 1) * (ny - 1) * (nz - 1)).fill(-1);
  const hid = (i, j, k) => i + (nx - 1) * (j + (ny - 1) * k);
  const konum = [];
  const KOSE = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
  const KENAR = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  const v = new Float64Array(8);
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let ic = 0;
    for (let c = 0; c < 8; c++) { v[c] = d[id(i + KOSE[c][0], j + KOSE[c][1], k + KOSE[c][2])] - seviye; if (v[c] > 0) ic++; }
    if (ic === 0 || ic === 8) continue;
    let sx = 0, sy = 0, sz = 0, say = 0;
    for (const [a, b] of KENAR) {
      if ((v[a] > 0) === (v[b] > 0)) continue;
      const t = v[a] / (v[a] - v[b]);
      sx += KOSE[a][0] + t * (KOSE[b][0] - KOSE[a][0]); sy += KOSE[a][1] + t * (KOSE[b][1] - KOSE[a][1]); sz += KOSE[a][2] + t * (KOSE[b][2] - KOSE[a][2]); say++;
    }
    hucre[hid(i, j, k)] = konum.length / 3;
    konum.push(min[0] + (i + sx / say) * h[0], min[1] + (j + sy / say) * h[1], min[2] + (k + sz / say) * h[2]);
  }
  /* dörtgenler: her ızgara kenarı için, kenarı paylaşan dört hücre */
  const dort = [];
  const kenarDortgen = (a0, a1, b, c) => {   // a0,a1: kenarın iki ucu (değer); b, c: dört hücre kimliği listesi
    if ((a0 > 0) === (a1 > 0)) return;
    if (b.some(x => x < 0)) return;
    dort.push(a0 > 0 ? [b[0], b[1], b[2], b[3]] : [b[0], b[3], b[2], b[1]]);
  };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++)      // x kenarları
    kenarDortgen(d[id(i, j, k)] - seviye, d[id(i + 1, j, k)] - seviye, [hucre[hid(i, j - 1, k - 1)], hucre[hid(i, j, k - 1)], hucre[hid(i, j, k)], hucre[hid(i, j - 1, k)]]);
  for (let k = 1; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++)      // y kenarları
    kenarDortgen(d[id(i, j, k)] - seviye, d[id(i, j + 1, k)] - seviye, [hucre[hid(i - 1, j, k - 1)], hucre[hid(i - 1, j, k)], hucre[hid(i, j, k)], hucre[hid(i, j, k - 1)]]);
  for (let k = 0; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++)      // z kenarları
    kenarDortgen(d[id(i, j, k)] - seviye, d[id(i, j, k + 1)] - seviye, [hucre[hid(i - 1, j - 1, k)], hucre[hid(i, j - 1, k)], hucre[hid(i, j, k)], hucre[hid(i - 1, j, k)]]);

  /* normaller: eğimin tersi (f azalan yön) */
  const nk = konum.length / 3, normal = new Float32Array(nk * 3);
  const fd = (x, y, z) => {           // ızgaradan üç doğrusal örnek
    const fx = (x - min[0]) / h[0], fy = (y - min[1]) / h[1], fz = (z - min[2]) / h[2];
    const i = Math.max(0, Math.min(nx - 2, Math.floor(fx))), j = Math.max(0, Math.min(ny - 2, Math.floor(fy))), k = Math.max(0, Math.min(nz - 2, Math.floor(fz)));
    const u = fx - i, w = fy - j, s = fz - k, L = (a, b, t) => a + (b - a) * t;
    return L(L(L(d[id(i, j, k)], d[id(i + 1, j, k)], u), L(d[id(i, j + 1, k)], d[id(i + 1, j + 1, k)], u), w),
             L(L(d[id(i, j, k + 1)], d[id(i + 1, j, k + 1)], u), L(d[id(i, j + 1, k + 1)], d[id(i + 1, j + 1, k + 1)], u), w), s);
  };
  for (let q = 0; q < nk; q++) {
    const x = konum[3 * q], y = konum[3 * q + 1], z = konum[3 * q + 2];
    let gr = egim ? egim(x, y, z) : [(fd(x + h[0] / 2, y, z) - fd(x - h[0] / 2, y, z)) / h[0], (fd(x, y + h[1] / 2, z) - fd(x, y - h[1] / 2, z)) / h[1], (fd(x, y, z + h[2] / 2) - fd(x, y, z - h[2] / 2)) / h[2]];
    const L = Math.hypot(gr[0], gr[1], gr[2]) || 1; normal[3 * q] = -gr[0] / L; normal[3 * q + 1] = -gr[1] / L; normal[3 * q + 2] = -gr[2] / L;
  }
  /* üçgenler: dörtgeni kısa köşegenden böl, sarımı normale göre doğrula */
  const P = i => [konum[3 * i], konum[3 * i + 1], konum[3 * i + 2]];
  const d2 = (a, b) => { const p = P(a), r = P(b); return (p[0] - r[0]) ** 2 + (p[1] - r[1]) ** 2 + (p[2] - r[2]) ** 2; };
  const indeks = [];
  const ucgen = (a, b, c) => {
    if (kirp && !kirp(P(a), P(b), P(c))) return;
    const pa = P(a), pb = P(b), pc = P(c);
    const ux = pb[0] - pa[0], uy = pb[1] - pa[1], uz = pb[2] - pa[2], vx = pc[0] - pa[0], vy = pc[1] - pa[1], vz = pc[2] - pa[2];
    const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
    const nx_ = normal[3 * a] + normal[3 * b] + normal[3 * c], ny_ = normal[3 * a + 1] + normal[3 * b + 1] + normal[3 * c + 1], nz_ = normal[3 * a + 2] + normal[3 * b + 2] + normal[3 * c + 2];
    if (cx * nx_ + cy * ny_ + cz * nz_ < 0) indeks.push(a, c, b); else indeks.push(a, b, c);
  };
  for (const [a, b, c, e] of dort) {
    if (d2(a, c) <= d2(b, e)) { ucgen(a, b, c); ucgen(a, c, e); } else { ucgen(a, b, e); ucgen(b, c, e); }
  }
  return { konum: new Float32Array(konum), normal, indeks: new Uint32Array(indeks), kose: nk, ucgen: indeks.length / 3 };
}

/** Ağ denetimi: her yönlü olmayan kenarın kaç üçgende kullanıldığı → { sinir: 1 kez, cokKatli: > 2, toplam }. */
export function kenarDenetimi(indeks) {
  const m = new Map(), ekle = (a, b) => { const k = a < b ? a * 4294967296 + b : b * 4294967296 + a; m.set(k, (m.get(k) || 0) + 1); };
  for (let t = 0; t < indeks.length; t += 3) { ekle(indeks[t], indeks[t + 1]); ekle(indeks[t + 1], indeks[t + 2]); ekle(indeks[t + 2], indeks[t]); }
  let sinir = 0, cokKatli = 0; for (const v of m.values()) { if (v === 1) sinir++; else if (v > 2) cokKatli++; }
  return { sinir, cokKatli, toplam: m.size };
}

/** Kapalı ağın hacmi (diverjans teoremi): Σ (a · (b × c)) / 6. Normaller dışa bakıyorsa pozitif. */
export function agHacmi(konum, indeks) {
  let V = 0;
  for (let t = 0; t < indeks.length; t += 3) {
    const a = 3 * indeks[t], b = 3 * indeks[t + 1], c = 3 * indeks[t + 2];
    V += konum[a] * (konum[b + 1] * konum[c + 2] - konum[b + 2] * konum[c + 1]) - konum[a + 1] * (konum[b] * konum[c + 2] - konum[b + 2] * konum[c]) + konum[a + 2] * (konum[b] * konum[c + 1] - konum[b + 1] * konum[c]);
  }
  return V / 6;
}
