/* cad-veri.mjs — CAD ve analiz dışa aktarımlarını okuyan saf çekirdek (three'siz, DOM'suz).
 *
 * Yarışma günü akışı: Ansys Discovery / Mechanical'dan çıkan dosya ne ise o okunur, sayı elle
 * yazılmaz. Bu modül Node'da da çalışır; scripts/validate-cad.mjs her okuyucuyu ters testlerle sınar.
 *
 *   ağ      : STL (ikili + ASCII, çok "solid"), OBJ (o/g gövdeleri), GLB / glTF (düğüm dönüşümleriyle)
 *   yoğunluk: 2B dizi (runs[i].density[satır][sütun]) ve 3B voksel (runs[i].density[x][y][z] ya da düz + shape)
 *   sonuç   : Mechanical "Export → Text File" tablosu (düğüm, X/Y/Z, değer; birim başlıktaki parantezden)
 *             ve bu deponun JSON biçimi (fields[].nodes = [x, y, z, değer])
 *   grafik  : studies/cards/out/<kart>/result.json satırları (malzeme, rota, hacim, kütle, CO₂)
 *
 * Birim: STL/OBJ birimsizdir. Sahne uzunluğu `unit` ile mm'ye çevrilir; verilmezse sınır kutusundan
 * tahmin edilir ve tahmin olduğu ekranda yazılır (birimTahmini).
 */

/* ── yardımcılar ─────────────────────────────────────────────────────────── */

const yaziCoz = (buf) => new TextDecoder('utf-8').decode(buf instanceof ArrayBuffer ? new Uint8Array(buf) : buf);

/** Uzunluk birimi → mm çarpanı. Hoşgörülü yazım: "mm", "MM", "millimetre", "m", "in", "inch". */
export const MM = { mm: 1, cm: 10, m: 1000, in: 25.4, ft: 304.8, um: 1e-3 };
export function birimCarpani(birim) {
  const b = String(birim || '').trim().toLowerCase().replace(/[^a-zµ]/g, '');
  if (b in MM) return MM[b];
  if (/^milli/.test(b)) return 1;
  if (/^centi/.test(b)) return 10;
  if (/^(metre|meter)s?$/.test(b)) return 1000;
  if (/^inch/.test(b)) return 25.4;
  if (/^(µm|micro)/.test(b)) return 1e-3;
  return null;
}

/** Birimsiz ağın birimini sınır kutusundan tahmin eder: bir uçak parçası 5 mm–3 m arasıdır.
 *  En büyük kenar < 5 ise metre (Mechanical SI çıktısı), aksi hâlde mm. Tahmin olduğu döner. */
export function birimTahmini(kutu) {
  const enBuyuk = Math.max(kutu.max[0] - kutu.min[0], kutu.max[1] - kutu.min[1], kutu.max[2] - kutu.min[2]);
  return enBuyuk < 5 ? { birim: 'm', tahmin: true } : { birim: 'mm', tahmin: true };
}

export function sinirKutusu(poz) {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < poz.length; i += 3) {
    for (let k = 0; k < 3; k++) { const v = poz[i + k]; if (v < min[k]) min[k] = v; if (v > max[k]) max[k] = v; }
  }
  return { min, max, boyut: [max[0] - min[0], max[1] - min[1], max[2] - min[2]] };
}

/* ── STL ─────────────────────────────────────────────────────────────────── */

/** İkili mi? Boyut = 84 + 50·n kesin ölçüt; "solid" ile başlayan ikili dosyalar da vardır. */
export function stlIkiliMi(buf) {
  const ab = buf instanceof ArrayBuffer ? buf : buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  if (ab.byteLength < 84) return false;
  const n = new DataView(ab).getUint32(80, true);
  return 84 + 50 * n === ab.byteLength;
}

/** STL → { pozisyon: Float32Array (üçgen başına 9), govdeler: [{ ad, ilk, sayi }] } (ilk/sayi üçgen). */
export function stlOku(buf) {
  const ab = buf instanceof ArrayBuffer ? buf : buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  if (stlIkiliMi(ab)) {
    const dv = new DataView(ab), n = dv.getUint32(80, true), poz = new Float32Array(n * 9);
    for (let t = 0; t < n; t++) {
      const o = 84 + t * 50 + 12;
      for (let k = 0; k < 9; k++) poz[t * 9 + k] = dv.getFloat32(o + k * 4, true);
    }
    const baslik = yaziCoz(new Uint8Array(ab, 0, 80)).replace(/\0+$/, '').trim();
    return { bicim: 'stl-ikili', pozisyon: poz, govdeler: [{ ad: baslik.replace(/^solid\s*/i, '') || 'body', ilk: 0, sayi: n }] };
  }
  const yazi = yaziCoz(ab);
  if (!/^\s*solid/i.test(yazi) || !/facet/i.test(yazi)) throw new Error('STL tanınmadı: ne ikili (84 + 50·n bayt) ne ASCII ("solid … facet").');
  const poz = [], govdeler = [];
  let govde = null;
  for (const satir of yazi.split(/\r?\n/)) {
    const s = satir.trim();
    if (/^solid\b/i.test(s)) { govde = { ad: s.slice(5).trim() || `body ${govdeler.length + 1}`, ilk: poz.length / 9, sayi: 0 }; govdeler.push(govde); }
    else if (/^vertex\b/i.test(s)) {
      const p = s.split(/\s+/).slice(1, 4).map(Number);
      if (p.some(v => !Number.isFinite(v))) throw new Error(`STL köşe satırı okunamadı: "${s}"`);
      poz.push(...p);
    } else if (/^endfacet\b/i.test(s) && govde) govde.sayi++;
  }
  if (poz.length % 9) throw new Error('ASCII STL: üçgen başına üç köşe yok.');
  return { bicim: 'stl-ascii', pozisyon: Float32Array.from(poz), govdeler: govdeler.filter(g => g.sayi > 0) };
}

/* ── OBJ ─────────────────────────────────────────────────────────────────── */

export function objOku(metin) {
  const yazi = typeof metin === 'string' ? metin : yaziCoz(metin);
  const v = [], poz = [], govdeler = [];
  let govde = null;
  const yeniGovde = (ad) => { govde = { ad, ilk: poz.length / 9, sayi: 0 }; govdeler.push(govde); };
  for (const satir of yazi.split(/\r?\n/)) {
    const s = satir.trim();
    if (!s || s[0] === '#') continue;
    const p = s.split(/\s+/);
    if (p[0] === 'v') v.push([+p[1], +p[2], +p[3]]);
    else if (p[0] === 'o' || p[0] === 'g') yeniGovde(p.slice(1).join(' ') || `body ${govdeler.length + 1}`);
    else if (p[0] === 'f') {
      if (!govde) yeniGovde('body');
      const idx = p.slice(1).map(t => { const i = parseInt(t.split('/')[0], 10); return i < 0 ? v.length + i : i - 1; });
      for (let k = 1; k + 1 < idx.length; k++) {           // çokgen → yelpaze üçgenleri
        for (const i of [idx[0], idx[k], idx[k + 1]]) {
          if (!v[i]) throw new Error(`OBJ yüzü var olmayan köşeye bakıyor: ${i + 1}`);
          poz.push(...v[i]);
        }
        govde.sayi++;
      }
    }
  }
  return { bicim: 'obj', pozisyon: Float32Array.from(poz), govdeler: govdeler.filter(g => g.sayi > 0) };
}

/* ── GLB / glTF 2.0 ──────────────────────────────────────────────────────── */

const BILESEN = { 5120: [Int8Array, 1], 5121: [Uint8Array, 1], 5122: [Int16Array, 2], 5123: [Uint16Array, 2], 5125: [Uint32Array, 4], 5126: [Float32Array, 4] };
const ADET = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

function matCarp(a, b) {                                     // 4×4, sütun öncelikli (glTF)
  const o = new Array(16).fill(0);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k];
  return o;
}
function trsMatris({ translation: t = [0, 0, 0], rotation: q = [0, 0, 0, 1], scale: s = [1, 1, 1] }) {
  const [x, y, z, w] = q;
  return [
    (1 - 2 * (y * y + z * z)) * s[0], (2 * (x * y + z * w)) * s[0], (2 * (x * z - y * w)) * s[0], 0,
    (2 * (x * y - z * w)) * s[1], (1 - 2 * (x * x + z * z)) * s[1], (2 * (y * z + x * w)) * s[1], 0,
    (2 * (x * z + y * w)) * s[2], (2 * (y * z - x * w)) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0,
    t[0], t[1], t[2], 1,
  ];
}

/** GLB (ArrayBuffer) ya da glTF (JSON metni, gömülü data: URI) → { pozisyon, govdeler }. Her ağlı düğüm bir gövde. */
export function glbOku(buf) {
  let json, bin = null;
  const ab = buf instanceof ArrayBuffer ? buf : (typeof buf === 'string' ? null : buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
  if (ab && ab.byteLength >= 12 && new DataView(ab).getUint32(0, true) === 0x46546C67) {
    const dv = new DataView(ab);
    if (dv.getUint32(4, true) !== 2) throw new Error('GLB sürümü 2 değil.');
    let o = 12;
    while (o < ab.byteLength) {
      const uz = dv.getUint32(o, true), tur = dv.getUint32(o + 4, true);
      if (tur === 0x4E4F534A) json = JSON.parse(yaziCoz(new Uint8Array(ab, o + 8, uz)));
      else if (tur === 0x004E4942) bin = ab.slice(o + 8, o + 8 + uz);
      o += 8 + uz;
    }
  } else json = JSON.parse(typeof buf === 'string' ? buf : yaziCoz(ab));
  if (!json?.asset?.version?.startsWith('2')) throw new Error('glTF 2.0 değil (asset.version).');
  const zorunlu = json.extensionsRequired || [];
  if (zorunlu.length) throw new Error(`Desteklenmeyen glTF eklentisi: ${zorunlu.join(', ')} — sıkıştırmasız dışa aktarın.`);
  const tamponlar = (json.buffers || []).map((b, i) => {
    if (!b.uri) { if (i === 0 && bin) return bin; throw new Error('glTF tamponu yok.'); }
    const m = /^data:[^;]*;base64,(.*)$/.exec(b.uri);
    if (!m) throw new Error(`Dış tampon dosyası okunmuyor (${b.uri}) — GLB olarak dışa aktarın.`);
    const ham = typeof atob === 'function' ? atob(m[1]) : Buffer.from(m[1], 'base64').toString('binary');
    const u = new Uint8Array(ham.length); for (let k = 0; k < ham.length; k++) u[k] = ham.charCodeAt(k);
    return u.buffer;
  });
  const erisim = (i) => {
    const a = json.accessors[i], bv = json.bufferViews[a.bufferView];
    const [Tip, bayt] = BILESEN[a.componentType], n = ADET[a.type];
    const adim = bv.byteStride || bayt * n, taban = (bv.byteOffset || 0) + (a.byteOffset || 0);
    const dv = new DataView(tamponlar[bv.buffer]), out = new Float64Array(a.count * n);
    const oku = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' }[a.componentType];
    for (let e = 0; e < a.count; e++) for (let c = 0; c < n; c++) out[e * n + c] = dv[oku](taban + e * adim + c * bayt, true);
    void Tip;
    return out;
  };
  const poz = [], govdeler = [];
  const gez = (di, ust) => {
    const d = json.nodes[di];
    const m = matCarp(ust, d.matrix || trsMatris(d));
    if (d.mesh != null) {
      const mesh = json.meshes[d.mesh], ilk = poz.length / 9;
      for (const p of mesh.primitives) {
        if ((p.mode ?? 4) !== 4) continue;                    // yalnız üçgen listesi
        const P = erisim(p.attributes.POSITION);
        const I = p.indices != null ? erisim(p.indices) : Float64Array.from({ length: P.length / 3 }, (_, k) => k);
        for (const i of I) {
          const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2];
          poz.push(m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]);
        }
      }
      const sayi = poz.length / 9 - ilk;
      if (sayi) govdeler.push({ ad: d.name || mesh.name || `body ${govdeler.length + 1}`, ilk, sayi });
    }
    for (const c of d.children || []) gez(c, m);
  };
  const birim = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const sahne = json.scenes?.[json.scene ?? 0];
  const kokler = sahne ? sahne.nodes : (json.nodes || []).map((_, i) => i);
  for (const k of kokler) gez(k, birim);
  if (!govdeler.length) throw new Error('glTF içinde üçgen ağı yok.');
  return { bicim: ab && new DataView(ab).getUint32(0, true) === 0x46546C67 ? 'glb' : 'gltf', pozisyon: Float32Array.from(poz), govdeler, yukari: 'y' };
}

/** Dosya adı + içerik → ağ. Uzantı yoksa içerikten anlar. */
export function agOku(ad, buf) {
  const u = String(ad || '').toLowerCase().split(/[?#]/)[0].split('.').pop();
  if (u === 'stl') return stlOku(buf);
  if (u === 'obj') return objOku(buf);
  if (u === 'glb' || u === 'gltf') return glbOku(u === 'gltf' ? yaziCoz(buf) : buf);
  const ab = buf instanceof ArrayBuffer ? buf : buf.buffer;
  if (new DataView(ab).getUint32(0, true) === 0x46546C67) return glbOku(ab);
  if (stlIkiliMi(ab)) return stlOku(ab);
  const bas = yaziCoz(new Uint8Array(ab, 0, Math.min(400, ab.byteLength)));
  if (/^\s*solid/i.test(bas)) return stlOku(ab);
  return objOku(ab);
}

/* ── kaynak, kırışık normaller, bağlı bileşenler ─────────────────────────── */

/** Üçgen çorbası → { konum (eşsiz köşeler), indis }. tol: kutu köşegeninin 1e-6'sı. */
export function kaynakla(poz) {
  const k = sinirKutusu(poz), kosegen = Math.hypot(...k.boyut) || 1, tol = kosegen * 1e-6;
  const harita = new Map(), konum = [], indis = new Uint32Array(poz.length / 3);
  for (let i = 0; i < poz.length; i += 3) {
    const anahtar = `${Math.round(poz[i] / tol)},${Math.round(poz[i + 1] / tol)},${Math.round(poz[i + 2] / tol)}`;
    let id = harita.get(anahtar);
    if (id === undefined) { id = konum.length / 3; harita.set(anahtar, id); konum.push(poz[i], poz[i + 1], poz[i + 2]); }
    indis[i / 3] = id;
  }
  return { konum: Float32Array.from(konum), indis };
}

/** Kırışık açılı normaller: CAD kenarı (> acı°) keskin kalır, kavis yumuşak. Üçgen çorbası düzeninde döner. */
export function kirisikNormaller(poz, aciDerece = 30) {
  const { konum, indis } = kaynakla(poz);
  const nt = indis.length / 3, yuzN = new Float32Array(nt * 3);
  const komsu = Array.from({ length: konum.length / 3 }, () => []);
  for (let t = 0; t < nt; t++) {
    const a = t * 9, ux = poz[a + 3] - poz[a], uy = poz[a + 4] - poz[a + 1], uz = poz[a + 5] - poz[a + 2];
    const vx = poz[a + 6] - poz[a], vy = poz[a + 7] - poz[a + 1], vz = poz[a + 8] - poz[a + 2];
    yuzN[t * 3] = uy * vz - uz * vy; yuzN[t * 3 + 1] = uz * vx - ux * vz; yuzN[t * 3 + 2] = ux * vy - uy * vx;  // alan ağırlıklı
    for (let c = 0; c < 3; c++) komsu[indis[t * 3 + c]].push(t);
  }
  const esik = Math.cos(aciDerece * Math.PI / 180), out = new Float32Array(poz.length);
  const birimN = (t) => { const l = Math.hypot(yuzN[t * 3], yuzN[t * 3 + 1], yuzN[t * 3 + 2]) || 1; return [yuzN[t * 3] / l, yuzN[t * 3 + 1] / l, yuzN[t * 3 + 2] / l]; };
  for (let t = 0; t < nt; t++) {
    const n0 = birimN(t);
    for (let c = 0; c < 3; c++) {
      let x = 0, y = 0, z = 0;
      for (const s of komsu[indis[t * 3 + c]]) {
        const n = birimN(s);
        if (n[0] * n0[0] + n[1] * n0[1] + n[2] * n0[2] >= esik) { x += yuzN[s * 3]; y += yuzN[s * 3 + 1]; z += yuzN[s * 3 + 2]; }
      }
      const l = Math.hypot(x, y, z) || 1;
      out[t * 9 + c * 3] = x / l; out[t * 9 + c * 3 + 1] = y / l; out[t * 9 + c * 3 + 2] = z / l;
    }
  }
  return out;
}

/** Tek gövdeli dosyada (Discovery'nin birleşik STL'si) gövdeleri köşe paylaşımından bulur.
 *  Döner: üçgen başına bileşen numarası ve bileşen sayısı (büyükten küçüğe sıralı). */
export function bagliBilesenler(poz) {
  const { konum, indis } = kaynakla(poz);
  const ata = Int32Array.from({ length: konum.length / 3 }, (_, i) => i);
  const bul = (i) => { while (ata[i] !== i) { ata[i] = ata[ata[i]]; i = ata[i]; } return i; };
  for (let t = 0; t < indis.length; t += 3) {
    const a = bul(indis[t]); ata[bul(indis[t + 1])] = a; ata[bul(indis[t + 2])] = a;
  }
  const sayac = new Map(), ucgenKok = new Int32Array(indis.length / 3);
  for (let t = 0; t < ucgenKok.length; t++) { const r = bul(indis[t * 3]); ucgenKok[t] = r; sayac.set(r, (sayac.get(r) || 0) + 1); }
  const sira = [...sayac.entries()].sort((a, b) => b[1] - a[1]).map(([r]) => r);
  const no = new Map(sira.map((r, i) => [r, i]));
  return { bilesen: Int32Array.from(ucgenKok, r => no.get(r)), sayi: sira.length, ucgenSayisi: sira.map(r => sayac.get(r)) };
}

/** Gövdeleri belirler: dosya birden çok gövde taşıyorsa onlar; tek gövdede bağlı bileşenler (küçük kırıntılar
 *  — toplam üçgenin %0,5'inden azı — en yakın büyük gövdeye katılmaz, ayrı listelenir ama patlatılmaz). */
export function govdeleriBul(ag) {
  const nt = ag.pozisyon.length / 9;
  if (ag.govdeler.length > 1) {
    const ucgen = new Int32Array(nt);
    ag.govdeler.forEach((g, i) => ucgen.fill(i, g.ilk, g.ilk + g.sayi));
    return { ucgenGovde: ucgen, adlar: ag.govdeler.map(g => g.ad), kaynak: 'file' };
  }
  const b = bagliBilesenler(ag.pozisyon);
  const ad = ag.govdeler[0]?.ad || 'body';
  return { ucgenGovde: b.bilesen, adlar: b.ucgenSayisi.map((_, i) => b.sayi === 1 ? ad : `Body ${i + 1}`), kaynak: b.sayi === 1 ? 'file' : 'connectivity' };
}

/* ── yoğunluk alanları ───────────────────────────────────────────────────── */

const ilkSayi = (o, anahtarlar) => { for (const k of anahtarlar) if (o && Number.isFinite(+o[k]) && o[k] !== null && o[k] !== '') return { k, v: +o[k] }; return null; };

/** Topoloji çıktısı → { boyut: 2|3, nx, ny, nz, seviyeler: [{ hacim, alan: Float32Array, kutle_kg?, ... }], hucre_mm, kalinlik_mm, meta }.
 *  2B: density[satır][sütun], satır 0 ÜSTTE (görüntü düzeni; retain_sweep.json böyle) → x = sütun, y = satır ters.
 *  3B: density[x][y][z] (iç içe) ya da düz dizi + shape [nx, ny, nz] (x en dışta). */
export function yogunlukOku(json) {
  const runs = Array.isArray(json.runs) ? json.runs : (json.density ? [json] : null);
  if (!runs?.length) throw new Error('Yoğunluk dosyasında runs[i].density yok.');
  const meta = json.meta || {};
  const hucre = ilkSayi(meta, ['voxel_mm', 'voxel_size_mm', 'element_size_mm', 'cell_mm', 'h_mm'])
    ?? (() => { const m = ilkSayi(meta, ['voxel_m', 'voxel_size_m', 'element_size_m']); return m ? { k: m.k, v: m.v * 1000 } : null; })()
    ?? ilkSayi(json, ['voxel_mm', 'element_size_mm']);
  const kalinlik = ilkSayi(meta, ['thickness_mm', 't_mm']) ?? (() => { const m = ilkSayi(meta, ['thickness_m']); return m ? { k: m.k, v: m.v * 1000 } : null; })();
  const ro = ilkSayi(meta, ['density_kg_m3', 'rho_kg_m3']) ?? ilkSayi(meta.material || {}, ['density_kg_m3', 'rho_kg_m3']);
  let boyut = 0, nx = 0, ny = 0, nz = 1;
  const seviyeler = runs.map((r, i) => {
    const d = r.density;
    let alan;
    if (Array.isArray(d) && Array.isArray(d[0]) && Array.isArray(d[0][0])) {          // 3B iç içe: [x][y][z]
      boyut = 3; nx = d.length; ny = d[0].length; nz = d[0][0].length;
      alan = new Float32Array(nx * ny * nz);
      for (let x = 0; x < nx; x++) for (let y = 0; y < ny; y++) for (let z = 0; z < nz; z++) alan[x + nx * (y + ny * z)] = d[x][y][z];
    } else if (Array.isArray(d) && Array.isArray(d[0])) {                               // 2B: [satır][sütun], satır 0 üstte
      boyut = 2; ny = d.length; nx = d[0].length; nz = 1;
      alan = new Float32Array(nx * ny);
      for (let s = 0; s < ny; s++) for (let c = 0; c < nx; c++) alan[c + nx * (ny - 1 - s)] = d[s][c];
    } else if (Array.isArray(d) && (r.shape || json.shape || meta.shape)) {             // düz + shape, x en dışta
      const sh = r.shape || json.shape || meta.shape;
      boyut = sh.length; [nx, ny, nz = 1] = sh;
      alan = new Float32Array(nx * ny * nz);
      for (let x = 0; x < nx; x++) for (let y = 0; y < ny; y++) for (let z = 0; z < nz; z++) alan[x + nx * (y + ny * z)] = d[(x * ny + y) * nz + z];
    } else throw new Error(`runs[${i}].density biçimi tanınmadı (2B dizi, 3B dizi ya da düz + shape bekleniyor).`);
    const hacimN = ilkSayi(r, ['volume', 'volfrac', 'retained', 'volume_fraction']);
    let toplam = 0, kati = 0;
    for (const v of alan) { toplam += v; if (v >= 0.5) kati++; }
    return {
      hacim: hacimN ? hacimN.v : null,                          // optimizasyonun hedefi (dosyadan)
      olculenHacim: toplam / alan.length,                       // alanın ortalaması (kutuya göre)
      katiOran: kati / alan.length,
      kutle_kg: ilkSayi(r, ['mass_kg'])?.v ?? null,
      uyum: ilkSayi(r, ['compliance'])?.v ?? null,
      uyumGoreli: ilkSayi(r, ['compliance_rel'])?.v ?? null,
      gri: ilkSayi(r, ['grey_percent'])?.v ?? null,
      yineleme: ilkSayi(r, ['iterations'])?.v ?? null,
      alan,
    };
  });
  return {
    boyut, nx, ny, nz, seviyeler,
    hucre_mm: hucre?.v ?? null, kalinlik_mm: kalinlik?.v ?? null, ro_kg_m3: ro?.v ?? null,
    problem: meta.problem ?? json.problem ?? null, not: meta.note ?? null, malzeme: meta.material?.name ?? meta.material ?? null, meta,
  };
}

/** Bir seviyenin kütlesi: dosyada mass_kg varsa o; yoksa Σρ_e·V_hücre·ρ_malzeme (hücre, kalınlık ve yoğunluk varsa);
 *  yoksa eşlenen result.json satırından. Kaynak her zaman döner. */
export function seviyeKutlesi(Y, sev, sonucSatiri = null) {
  if (sev.kutle_kg != null) return { kg: sev.kutle_kg, kaynak: 'density file (mass_kg)' };
  if (Y.hucre_mm && Y.ro_kg_m3 && (Y.boyut === 3 || Y.kalinlik_mm)) {
    let toplam = 0; for (const v of sev.alan) toplam += v;
    const hucreHacmi = Y.boyut === 3 ? Y.hucre_mm ** 3 : Y.hucre_mm ** 2 * Y.kalinlik_mm;   // mm³
    return { kg: toplam * hucreHacmi * 1e-9 * Y.ro_kg_m3, kaynak: 'Σ density × cell volume × ρ' };
  }
  const kg = sonucSatiri?.kutle_kg ?? sonucSatiri?.mass_kg;
  if (kg != null) return { kg, kaynak: `result.json · ${sonucSatiri.malzeme ?? sonucSatiri.material}` };
  return null;
}

/** İki seviye arasında doğrusal geçiş (biçim morfu): a, b aynı ızgarada. */
export function karistir(a, b, s, out = new Float32Array(a.length)) {
  for (let i = 0; i < a.length; i++) out[i] = a[i] + (b[i] - a[i]) * s;
  return out;
}

/* ── yüzey ağları (naive surface nets) ───────────────────────────────────── */

/** Hücre değerli ızgaradan eş-yüzey: değerler hücre merkezlerinde, dışı sıfırla doldurulur.
 *  2B alan nz katmana uzatılarak aynı yolla levhaya dönüşür. Döner: { konum, indis } (birim: hücre). */
export function yuzeyAgi(alan, nx, ny, nz, esik = 0.5) {
  const X = nx + 2, Y = ny + 2, Z = nz + 2;                   // bir hücrelik sıfır çerçeve
  const deg = (x, y, z) => (x < 1 || y < 1 || z < 1 || x > nx || y > ny || z > nz) ? 0 : alan[(x - 1) + nx * ((y - 1) + ny * (z - 1))];
  const kose = new Int32Array((X - 1) * (Y - 1) * (Z - 1)).fill(-1);
  const kid = (x, y, z) => x + (X - 1) * (y + (Y - 1) * z);
  const konum = [], indis = [];
  const KOSE = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
  const KENAR = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let z = 0; z < Z - 1; z++) for (let y = 0; y < Y - 1; y++) for (let x = 0; x < X - 1; x++) {
    const v = KOSE.map(([a, b, c]) => deg(x + a, y + b, z + c));
    let ic = 0; for (const d of v) if (d >= esik) ic++;
    if (ic === 0 || ic === 8) continue;
    let sx = 0, sy = 0, sz = 0, n = 0;
    for (const [i, j] of KENAR) {
      if ((v[i] >= esik) === (v[j] >= esik)) continue;
      const t = (esik - v[i]) / (v[j] - v[i]);
      sx += KOSE[i][0] + (KOSE[j][0] - KOSE[i][0]) * t; sy += KOSE[i][1] + (KOSE[j][1] - KOSE[i][1]) * t; sz += KOSE[i][2] + (KOSE[j][2] - KOSE[i][2]) * t; n++;
    }
    kose[kid(x, y, z)] = konum.length / 3;
    // örnek noktası hücre merkezi: ızgara (x, y, z) → hücre koordinatı x − 0,5 (çerçeve payı düşülür)
    konum.push(x + sx / n - 0.5, y + sy / n - 0.5, z + sz / n - 0.5);
  }
  // her eksen kenarında işaret değişimi → dört komşu hücrenin köşelerinden dörtgen. Kenar dolgu noktasından
  // (indis 0) da başlayabilir: ilk sürüm döngüyü 1'den başlatıyordu ve ızgara kenarına değen malzemede ağ delikti
  // (validate-cad: braket levhasında 522 açık kenar).
  const eksenler = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (let z = 0; z < Z; z++) for (let y = 0; y < Y; y++) for (let x = 0; x < X; x++) {
    const a = deg(x, y, z) >= esik;
    for (const [ex, ey, ez] of eksenler) {
      if (x + ex > X - 1 || y + ey > Y - 1 || z + ez > Z - 1) continue;
      if ((!ex && x < 1) || (!ey && y < 1) || (!ez && z < 1)) continue;   // dik eksenlerde komşu hücre (−1) gerekir
      const b = deg(x + ex, y + ey, z + ez) >= esik;
      if (a === b) continue;
      let q;
      if (ex) q = [kid(x, y - 1, z - 1), kid(x, y, z - 1), kid(x, y, z), kid(x, y - 1, z)];
      else if (ey) q = [kid(x - 1, y, z - 1), kid(x - 1, y, z), kid(x, y, z), kid(x, y, z - 1)];
      else q = [kid(x - 1, y - 1, z), kid(x, y - 1, z), kid(x, y, z), kid(x - 1, y, z)];
      const k = q.map(i => kose[i]);
      if (k.some(i => i < 0)) continue;
      if (a) indis.push(k[0], k[1], k[2], k[0], k[2], k[3]); else indis.push(k[0], k[2], k[1], k[0], k[3], k[2]);
    }
  }
  return { konum: Float32Array.from(konum), indis: Uint32Array.from(indis) };
}

/** 2B alanı nz katmanlı levhaya uzatır (yuzeyAgi'na verilecek). */
export function levhayaUzat(alan, nx, ny, nz) {
  const out = new Float32Array(nx * ny * nz);
  for (let z = 0; z < nz; z++) out.set(alan, z * nx * ny);
  return out;
}

/* ── sonuç alanları (Mechanical metin dışa aktarımı ve JSON) ─────────────── */

/** Mechanical "Export → Text File": sekme ayrılmış başlık + satırlar.
 *  Örnek başlık: "Node Number	X Location (mm)	Y Location (mm)	Z Location (mm)	Equivalent (von-Mises) Stress (MPa)".
 *  Döner: { ad, birim, uzunlukBirimi, dugumler: [[x, y, z, değer]] }. */
export function mechanicalMetniOku(metin) {
  const satirlar = (typeof metin === 'string' ? metin : yaziCoz(metin)).split(/\r?\n/).filter(s => s.trim());
  const ayir = (s) => s.includes('\t') ? s.split('\t') : s.split(/\s{2,}|,/);
  const bas = ayir(satirlar[0]).map(s => s.trim());
  const sutun = (re) => bas.findIndex(b => re.test(b));
  const ix = sutun(/^X\b/i), iy = sutun(/^Y\b/i), iz = sutun(/^Z\b/i);
  if (ix < 0 || iy < 0 || iz < 0) throw new Error('Mechanical metninde X/Y/Z Location sütunları yok.');
  const iv = bas.length - 1;
  const parantez = (s) => (/\(([^)]*)\)\s*$/.exec(s) || [])[1] || '';
  const dugumler = [];
  for (const s of satirlar.slice(1)) {
    const p = ayir(s).map(t => Number(t.trim().replace(',', '.')));
    if ([p[ix], p[iy], p[iz], p[iv]].every(Number.isFinite)) dugumler.push([p[ix], p[iy], p[iz], p[iv]]);
  }
  return { ad: bas[iv].replace(/\s*\([^)]*\)\s*$/, ''), birim: parantez(bas[iv]), uzunlukBirimi: parantez(bas[ix]) || null, dugumler };
}

/** Sonuç JSON'u (bu deponun biçimi) → { birimler, alanlar: [{ ad, birim, dugumler }], yerdegistirme?: { birim, dugumler: [x,y,z,ux,uy,uz] } } */
export function sonucOku(json) {
  if (typeof json === 'string' && !/^\s*\{/.test(json)) {
    const m = mechanicalMetniOku(json);
    return { birimler: { length: m.uzunlukBirimi || 'mm' }, alanlar: [{ ad: m.ad, birim: m.birim, dugumler: m.dugumler }], yerdegistirme: null, ag: null, kaynak: 'mechanical-text' };
  }
  const j = typeof json === 'string' ? JSON.parse(json) : json;
  const alanlar = (j.fields || []).map(f => ({ ad: f.name, birim: f.unit, dugumler: f.nodes }));
  if (!alanlar.length) throw new Error('Sonuç dosyasında fields[] yok.');
  return {
    birimler: j.units || { length: 'mm' }, alanlar,
    yerdegistirme: j.displacement ? { birim: j.displacement.unit, dugumler: j.displacement.nodes } : null,
    ag: j.mesh || null, problem: j.problem || null, not: j.note || null, kaynak: 'json',
  };
}

/** En yakın düğüm eşlemesi (ızgara karması). noktalar: Float32Array xyz; dugumler: [[x,y,z,...]].
 *  Döner: düğüm indisleri, köşe başına uzaklık, en büyük uzaklık ve karma hücresi (düğüm aralığı ölçeği). */
export function enYakinDugum(noktalar, dugumler) {
  const k = sinirKutusu(Float32Array.from(dugumler.flatMap(d => d.slice(0, 3))));
  const hucre = Math.max(...k.boyut) / Math.cbrt(dugumler.length) || 1;
  const anahtar = (x, y, z) => `${Math.floor(x / hucre)},${Math.floor(y / hucre)},${Math.floor(z / hucre)}`;
  const kova = new Map();
  dugumler.forEach((d, i) => { const a = anahtar(d[0], d[1], d[2]); if (!kova.has(a)) kova.set(a, []); kova.get(a).push(i); });
  const out = new Int32Array(noktalar.length / 3), uzaklik = new Float32Array(out.length);
  let enBuyuk = 0;
  for (let p = 0; p < out.length; p++) {
    const x = noktalar[p * 3], y = noktalar[p * 3 + 1], z = noktalar[p * 3 + 2];
    const cx = Math.floor(x / hucre), cy = Math.floor(y / hucre), cz = Math.floor(z / hucre);
    let en = -1, d2 = Infinity;
    for (let r = 1; en < 0 || r <= 2; r++) {                 // halka halka büyüt; bulunca bir halka daha bak
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (let l = -r; l <= r; l++) {
        for (const di of kova.get(`${cx + i},${cy + j},${cz + l}`) || []) {
          const d = dugumler[di], q = (d[0] - x) ** 2 + (d[1] - y) ** 2 + (d[2] - z) ** 2;
          if (q < d2) { d2 = q; en = di; }
        }
      }
      if (r > 64) break;
    }
    out[p] = en; uzaklik[p] = Math.sqrt(d2); enBuyuk = Math.max(enBuyuk, uzaklik[p]);
  }
  return { indis: out, uzaklik, enBuyukUzaklik: enBuyuk, hucre };
}

/* ── ortak ağ hazırlığı ───────────────────────────────────────────────────── */

/** Ağı üçgen çorbası olarak döndürür (mm). Yoğunluk dosyasından: seçilen seviyenin ρ = 0,5 yüzeyi. */
export function agHazirla(kaynak, { ad, buf, json, unit, seviye = -1 }) {
  if (kaynak === 'density') {
    const Y = yogunlukOku(json), sv = Y.seviyeler.at(seviye);
    const nz = Y.boyut === 3 ? Y.nz : Math.max(2, Math.round(Y.kalinlik_mm && Y.hucre_mm ? Y.kalinlik_mm / Y.hucre_mm : 4));
    const ag = yuzeyAgi(Y.boyut === 3 ? sv.alan : levhayaUzat(sv.alan, Y.nx, Y.ny, nz), Y.nx, Y.ny, nz, 0.5);
    const h = Y.hucre_mm ?? 1, hz = Y.boyut === 3 ? h : (Y.kalinlik_mm ? Y.kalinlik_mm / nz : h);
    const poz = new Float32Array(ag.indis.length * 3);
    ag.indis.forEach((k, i) => { poz[i * 3] = (ag.konum[k * 3] + 0.5) * h; poz[i * 3 + 1] = (ag.konum[k * 3 + 1] + 0.5) * h; poz[i * 3 + 2] = (ag.konum[k * 3 + 2] + 0.5) * hz; });
    return { poz, bicim: `density ρ = 0.5 (${Y.boyut}-D)`, birim: { birim: 'mm', tahmin: !Y.hucre_mm }, govdeSayisi: 1 };
  }
  const ag = agOku(ad, buf), kutu = sinirKutusu(ag.pozisyon);
  const birim = birimCarpani(unit) ? { birim: String(unit).toLowerCase(), tahmin: false } : /^gl/.test(ag.bicim) ? { birim: 'm', tahmin: false } : birimTahmini(kutu);
  const c = birimCarpani(birim.birim);
  return { poz: Float32Array.from(ag.pozisyon, v => v * c), bicim: ag.bicim, birim, govdeSayisi: govdeleriBul(ag).adlar.length };
}

/* ── renk haritaları ─────────────────────────────────────────────────────── */

/* matplotlib 3.9 viridis ve cividis, 17 eşit aralıklı durak (colormaps[ad](i/16), 8 bit). Algısal olarak
   tekdüze, gri tonda sıralı; cividis renk körlüğünde (deutan/protan) neredeyse değişmez. jet/rainbow yok. */
export const HARITALAR = {
  viridis: ['#440154', '#48186a', '#472d7b', '#424086', '#3b528b', '#33638d', '#2c728e', '#26828e', '#21918c', '#1fa088', '#28ae80', '#3fbc73', '#5ec962', '#84d44b', '#addc30', '#d8e219', '#fde725'],
  cividis: ['#00224e', '#002e6a', '#1a386f', '#32436d', '#434e6c', '#535a6d', '#61656f', '#6f7073', '#7d7c78', '#8c8878', '#9b9476', '#aba072', '#bcae6c', '#cdbb63', '#dec958', '#f0d846', '#fee838'],
};
const hex3 = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
/** t ∈ [0,1] → [r,g,b] ∈ [0,1] (doğrusal ara değer, sRGB). */
export function haritaRengi(ad, t) {
  const d = HARITALAR[ad] || HARITALAR.viridis, u = Math.min(1, Math.max(0, Number.isFinite(t) ? t : 0)) * (d.length - 1);
  const i = Math.min(d.length - 2, Math.floor(u)), s = u - i, a = hex3(d[i]), b = hex3(d[i + 1]);
  return [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s];
}
export const haritaCss = (ad, t) => `rgb(${haritaRengi(ad, t).map(v => Math.round(v * 255)).join(',')})`;

/** Renk çubuğu tikleri: 1-2-5 adımı, aralığı kapsayan 4–7 tik. */
export function tikler(lo, hi, hedef = 5) {
  const aralik = hi - lo || Math.abs(hi) || 1, ham = aralik / hedef, us = 10 ** Math.floor(Math.log10(ham));
  const adim = [1, 2, 2.5, 5, 10].map(m => m * us).find(a => aralik / a <= hedef + 1);
  const out = [];
  for (let v = Math.ceil(lo / adim - 1e-9) * adim; v <= hi + adim * 1e-9; v += adim) out.push(+v.toPrecision(12));
  return { tikler: out, adim };
}

/** Eksen alanı: aralığı KAPSAYAN güzel uçlar (alt uç adımın tabanı, üst uç tavanı) ve aradaki tikler.
 *  tikler() yalnız aralığın içindeki tikleri verir; eksen ondan kurulunca veri kenardan taşıyordu. */
export function guzelAralik(lo, hi, hedef = 5) {
  const { adim } = tikler(lo, hi, hedef);
  const a = Math.floor(lo / adim + 1e-9) * adim, b = Math.ceil(hi / adim - 1e-9) * adim;
  const out = [];
  for (let v = a; v <= b + adim * 1e-9; v += adim) out.push(+v.toPrecision(12));
  return { lo: a, hi: b, tikler: out, adim };
}

/* ── result.json (Ideathon kart çıktısı) ─────────────────────────────────── */

/** studies/cards/out/<kart>/result.json → grafik verisi. Her satır bir (malzeme, rota, hacim) seçeneği.
 *  Kullanım oranı: utilisation nesnesinin en büyüğü (yöneten ölçüt), yoksa sigma_over_Fty. */
export function sonucKartiOku(json) {
  const j = typeof json === 'string' ? JSON.parse(json) : json;
  if (!Array.isArray(j.rows) || !j.rows.length) throw new Error('result.json içinde rows[] yok.');
  const satirlar = j.rows.map(r => {
    const u = r.utilisation && typeof r.utilisation === 'object' ? r.utilisation : null;
    const kullanim = u ? Math.max(...Object.values(u).filter(Number.isFinite)) : (Number.isFinite(r.sigma_over_Fty) ? r.sigma_over_Fty : null);
    return {
      malzeme: r.material, rota: r.route, hacim: r.volume, kutle_kg: r.mass_kg, kullanim,
      yoneten: r.governs ?? null, gecer: r.passes ?? null,
      co2Uretim: r.co2_production_kg ?? null, co2Kullanim: r.co2_use_kg ?? null, co2Toplam: r.co2_total_kg ?? null,
    };
  });
  const secenekler = new Map();
  for (const s of satirlar) {
    const k = `${s.malzeme} · ${s.rota}`;
    if (!secenekler.has(k)) secenekler.set(k, { malzeme: s.malzeme, rota: s.rota, satirlar: [] });
    secenekler.get(k).satirlar.push(s);
  }
  for (const s of secenekler.values()) s.satirlar.sort((a, b) => a.kutle_kg - b.kutle_kg);
  return {
    kart: j.card ?? null, kaynak: j.source ?? null, not: j.note ?? null,
    limit_N: j.limit_N ?? null, ultimate_N: j.ultimate_N ?? null,
    satirlar, secenekler: [...secenekler.values()],
    siralama: (j.ranking || []).map(r => ({ malzeme: r.material, rota: r.route, hacim: r.volume, kutle_kg: r.mass_kg, co2Uretim: r.co2_production_kg, co2Kullanim: r.co2_use_kg, co2Toplam: r.co2_total_kg, gecer: r.passes })),
    disarida: (j.excluded || []).map(e => ({ malzeme: e.material, rota: e.route, neden: e.reason })),
  };
}

/** Rota kodu → okunur ad. Bilinmeyen kod olduğu gibi döner. */
/** Biçim kodu → ekranda yazılan ad. */
export const BICIM_ADI = { 'stl-ikili': 'STL (binary)', 'stl-ascii': 'STL (ASCII)', obj: 'OBJ', glb: 'GLB', gltf: 'glTF' };

export const ROTA = { am_TO: 'TO + AM', machined_TO: 'TO + machined', am: 'AM', machined: 'machined', cast: 'cast' };
export const rotaAdi = (r) => ROTA[r] || String(r ?? '');
