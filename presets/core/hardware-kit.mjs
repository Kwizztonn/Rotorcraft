/* hardware-kit.mjs — THE SHARED AEROSPACE HARDWARE VOCABULARY.
 * docs/exploded-system-plan.md §2.1.
 *
 * A bolt circle is a bolt circle on a satellite, a surface habitat and a
 * launch vehicle. Before this file there were two kits with overlapping
 * ideas under different names, and anything new would have grown a third -
 * which is also why "some sections are still basic" was possible at all:
 * there was no one place that said what a finished part is made of.
 *
 * Nine families live here: fastening, structure, thermal, fluid,
 * electrical, RF, propulsion, mechanism and marking.
 *
 * Contract for every builder:
 *   - takes (THREE, kit, ...dimensions, opts)
 *   - returns a Group at its own origin; the caller places it
 *   - carries userData.notes.why - what requirement it answers
 *   - obeys the axis contract: no bare CylinderGeometry / ConeGeometry /
 *     LatheGeometry, only core/geometry-axis.mjs
 *
 * three is passed in; this module never imports it.
 */

import { cylGeoX, cylGeoY, cylGeoZ, coneGeoZ, latheX, latheZ, latheZYonlu, PHI_Z, pahliKutuGeo, kureGeoZ } from './geometry-axis.mjs';

const TAU = Math.PI * 2;

/**
 * One material family for every object.
 *
 * Kept in one place because a shared vocabulary that renders differently
 * per preset is not shared. Tokens override individual entries so a scene
 * can still carry its own palette.
 */
export function hardwareMaterials(THREE, tokens = {}) {
  const std = (c, r, m, ek = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...ek });
  return {
    /* -- metals and structure -- */
    alu: std(tokens.alu ?? 0xa8aeb8, .44, .72),
    aluDark: std(tokens.aluDark ?? 0x5a6068, .58, .66),
    metal: std(tokens.metal ?? 0x9aa2ad, .48, .72),
    koyuMetal: std(tokens.koyuMetal ?? 0x454b55, .62, .68),
    black: std(0x22262c, .86, .16),
    white: std(0xd8dae0, .72, .12),
    /* -- thermal -- */
    /* Gold MLI: not an arbitrary colour. The outer layer is aluminised
       Kapton, and Kapton is amber. */
    mli: std(tokens.mli ?? 0xc9a24a, .62, .55),
    mliSilver: std(0xb9bec6, .38, .78),
    /* OSR tiles are second-surface mirrors: near white, very low alpha. */
    osr: std(0xe6ecf2, .10, .30),
    /* -- interfaces -- */
    connector: std(0x8f6a3a, .42, .82),
    bakir: std(0xa86b3c, .40, .85),
    gold: std(0xd0a84e, .34, .88),
    conta: std(0x2a2e35, .88, .10),
    kablo: std(0x23262c, .92, .05),
    cam: std(0x8fb4c9, .06, .0, { transparent: true, opacity: .34 }),
    cell: std(0x1b2b3f, .28, .52),
    /* -- crew-facing -- */
    /* Handrail yellow is a standard: the gloved hand does not look for it,
       it finds it. */
    korkuluk: std(tokens.korkuluk ?? 0xd8b24a, .42, .55),
    ikaz: std(0xc9563f, .70, .10),
    regolit: std(tokens.regolit ?? 0x6b5a48, .96, .02),
  };
}

/* ══ from the satellite kit ═══════════════════════════════════════ */

/* ── procedural textures ─────────────────────────────────────────────── */

/** MLI quilt: tape seams one way, layer joins the other, crinkle highlights. */
export function mliTexture(THREE, { tint = '#c9a24a' } = {}) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = tint; g.fillRect(0, 0, 256, 256);
  /* Tape seams run one way only. Equal lines both ways reads as woven
     fabric, which is what the habitat blanket looked like before it was
     fixed. */
  g.strokeStyle = 'rgba(60,44,18,.24)'; g.lineWidth = 2;
  for (let x = 0; x <= 256; x += 38) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 256); g.stroke(); }
  g.strokeStyle = 'rgba(60,44,18,.08)'; g.lineWidth = 1;
  for (let y = 0; y <= 256; y += 64) { g.beginPath(); g.moveTo(0, y); g.lineTo(256, y); g.stroke(); }
  /* Crinkle: a blanket is never flat, and the highlights are what say so. */
  g.fillStyle = 'rgba(255,240,205,.10)';
  for (let i = 0; i < 120; i++) {
    const x = (i * 71) % 256, y = (i * 113) % 256;
    g.fillRect(x, y, 10 + (i % 7), 3);
  }
  g.fillStyle = 'rgba(40,28,8,.08)';
  for (let i = 0; i < 90; i++) g.fillRect((i * 97) % 256, (i * 59) % 256, 7, 2);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/** OSR tile grid: discrete quartz mirrors with visible grout lines. */
export function osrTexture(THREE) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#e9eef4'; g.fillRect(0, 0, 256, 256);
  g.strokeStyle = 'rgba(120,134,150,.55)'; g.lineWidth = 2;
  for (let i = 0; i <= 256; i += 32) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke();
    g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke();
  }
  /* Tiles are individually bonded, so they are never perfectly uniform.
     The first version stepped the highlighted tile by (5, 3) per index,
     which walks a straight diagonal across the grid - the panel came out
     with visible stripes running corner to corner. A hashed index picks
     tiles that do not line up. */
  g.fillStyle = 'rgba(190,205,220,.30)';
  let h = 2166136261 >>> 0;
  for (let i = 0; i < 26; i++) {
    h ^= i + 0x9e37; h = Math.imul(h, 16777619) >>> 0;
    const tx = (h >>> 5) % 8, ty = (h >>> 17) % 8;
    g.fillRect(tx * 32 + 2, ty * 32 + 2, 28, 28);
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/** Solar cell grid with interconnect fingers and bus bars. */
export function cellTexture(THREE) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#16263a'; g.fillRect(0, 0, 256, 256);
  /* Cell boundaries. */
  g.strokeStyle = 'rgba(150,180,215,.40)'; g.lineWidth = 2;
  for (let i = 0; i <= 256; i += 42) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke();
    g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke();
  }
  /* Interconnect fingers: the fine lines that carry current off each cell. */
  g.strokeStyle = 'rgba(190,210,235,.22)'; g.lineWidth = 1;
  for (let i = 0; i <= 256; i += 6) { g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke(); }
  /* Bus bars, thicker, one per cell column. */
  g.strokeStyle = 'rgba(210,225,245,.55)'; g.lineWidth = 3;
  for (let i = 21; i <= 256; i += 42) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke(); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/** Identification decal: part number over a pale plate. */
export function decalTexture(THREE, lines, { bg = '#cfd4da', fg = '#23262c' } = {}) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 96;
  const g = c.getContext('2d');
  g.fillStyle = bg; g.fillRect(0, 0, 256, 96);
  g.fillStyle = fg; g.textAlign = 'center';
  lines.forEach((t, i) => {
    g.font = `${i === 0 ? 'bold 30' : '21'}px "Segoe UI", sans-serif`;
    g.fillText(t, 128, 48 + (i - (lines.length - 1) / 2) * 32 + 10);
  });
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/* ── parts ────────────────────────────────────────────────────────────
   Each returns a Group at its own origin; the caller places it. */

/* ── ortak ayrıntı yardımcıları (dışa aktarılmaz) ─────────────────────
   Parça kataloğunun ikinci elden geçirilmesinde (gerçekçi ayrıntı) her kurucu
   aynı bağlantı elemanlarını kendi kaba kopyasıyla çiziyordu: altı köşeli bir
   silindir "cıvata", düz bir disk "rondela". Ölçüler burada standarttan gelir:
     altıgen başlı cıvata ISO 4017 — anahtar ağzı s = 1,6d, baş yüksekliği k = 0,65d
     rondela ISO 7089          — dış çap 2d, kalınlık 0,18d
     altıgen somun ISO 4032    — yükseklik 0,84d (kilitli: + naylon bilezik 0,3d)
   Yatak yüzü z = 0, eksen +Z; çağıran yerleştirir. */
const _V2 = (THREE, pts) => pts.map(([x, y]) => new THREE.Vector2(x, y));
/** Birden çok indeksli geometriyi tek geometride birleştir (konum, normal, uv). */
function birlestir(THREE, geolar) {
  const poz = [], nor = [], uv = [], idx = [];
  let taban = 0;
  for (const g of geolar) {
    const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      poz.push(p.getX(i), p.getY(i), p.getZ(i));
      nor.push(n.getX(i), n.getY(i), n.getZ(i));
      uv.push(u ? u.getX(i) : 0, u ? u.getY(i) : 0);
    }
    if (g.index) for (let i = 0; i < g.index.count; i++) idx.push(g.index.getX(i) + taban);
    else for (let i = 0; i < p.count; i++) idx.push(i + taban);
    taban += p.count;
    g.dispose();
  }
  const s = new THREE.BufferGeometry();
  s.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
  s.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  s.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  s.setIndex(idx);
  return s;
}
/** KESKİN lathe: three'nin LatheGeometry'si profil köşelerinde normalleri ortalar ve
    işlenmiş bir halka (flanş, rondela) simit gibi yumuşak görünür. Her profil kenarı
    kendi lathe'i olarak kurulup birleştirilir: kenarlar keskin, çevre yönü yumuşak. */
function keskinLathe(THREE, pts, seg = 32) {
  const parca = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-9) continue;
    const geo = latheZ(_V2(THREE, [a, b]), seg, null).geometry;
    /* latheZ y'si azalan kenarı ters çevirip dışa baktırır; saat yönü tersi (CCW) kapalı
       profilde aşağı inen kenar İÇ duvardır ve eksene bakmalı: normal ve sarım geri çevrilir */
    if (b[1] < a[1]) {
      const n = geo.attributes.normal;
      for (let k = 0; k < n.count; k++) n.setXYZ(k, -n.getX(k), -n.getY(k), -n.getZ(k));
      const ix = geo.index;
      for (let k = 0; k < ix.count; k += 3) { const t = ix.getX(k + 1); ix.setX(k + 1, ix.getX(k + 2)); ix.setX(k + 2, t); }
    }
    parca.push(geo);
  }
  return birlestir(THREE, parca);
}
/** Kapalı halka (rondela, flanş, bilezik): iç/dış yarıçap, yükseklik — keskin kenarlı, z 0..h. */
function halkaGeo(THREE, ri, ro, h, seg = 32) {
  return keskinLathe(THREE, [[ri, 0], [ro, 0], [ro, h], [ri, h], [ri, 0]], seg);
}
/** İki nokta arasında silindir (a → b), Euler yok: tek adımda hizalanır. */
function cubuk(THREE, a, b, r, mat, seg = 12, rB = r) {
  const m = new THREE.Mesh(cylGeoZ(r, rB, a.distanceTo(b), seg), mat);
  m.position.copy(a).add(b).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), b.clone().sub(a).normalize());
  return m;
}
/** Altıgen cıvata başı (+ rondela): yatak yüzü z = 0. Geometriler çağrı içinde paylaşılır. */
function civataBasi(THREE, M, d, { rondela = true, mat = M.metal } = {}) {
  const g = new THREE.Group(), rc = 1.6 * d / Math.sqrt(3), k = 0.65 * d, tw = rondela ? 0.18 * d : 0;
  if (rondela) g.add(new THREE.Mesh(paylas(`rond:${d}`, () => halkaGeo(THREE, d * 0.53, d, tw, 24)), M.metal));
  const govde = new THREE.Mesh(paylas(`hexb:${d}`, () => cylGeoZ(rc, rc, k * 0.78, 6)), mat);
  govde.position.z = tw + k * 0.39;
  const pah = new THREE.Mesh(paylas(`hexp:${d}`, () => cylGeoZ(rc * 0.8, rc, k * 0.22, 6)), mat);
  pah.position.z = tw + k * 0.89;
  g.add(govde, pah);
  return g;
}
/** Kilitli altıgen somun + rondela + taşan diş: yatak yüzü z = 0. */
function kilitliSomun(THREE, M, d, { tasma = 2.5 } = {}) {
  const g = new THREE.Group(), rc = 1.6 * d / Math.sqrt(3), m = 0.84 * d, tw = 0.18 * d, p = 0.15 * d;
  g.add(new THREE.Mesh(paylas(`rond:${d}`, () => halkaGeo(THREE, d * 0.53, d, tw, 24)), M.metal));
  const somun = new THREE.Mesh(paylas(`hexs:${d}`, () => cylGeoZ(rc, rc, m, 6)), M.koyuMetal);
  somun.position.z = tw + m / 2;
  /* naylon bilezik: kilitli somunu düz somundan ayıran tek görünür şey */
  const naylon = new THREE.Mesh(paylas(`nay:${d}`, () => cylGeoZ(rc * 0.78, rc * 0.82, 0.3 * d, 18)), M.ikaz);
  naylon.position.z = tw + m + 0.15 * d;
  /* diş ucu: somundan en az iki diş taşar (montaj kuralı) */
  const dis = new THREE.Mesh(paylas(`disu:${d}:${tasma}`, () => cylGeoZ(d * 0.47, d * 0.5, tasma * p + 0.3 * d, 16)), M.metal);
  dis.position.z = tw + m + (tasma * p + 0.3 * d) / 2;
  g.add(somun, naylon, dis);
  for (let i = 0; i < tasma; i++) {
    const r = new THREE.Mesh(paylas(`disr:${d}`, () => halkaGeo(THREE, d * 0.44, d * 0.505, p * 0.45, 16)), M.aluDark);
    r.position.z = tw + m + 0.3 * d + i * p;
    g.add(r);
  }
  return g;
}
/** Bağlam: parçanın oturduğu ama parçaya ait olmayan gövde (tank, flanş, kablo) —
    yarı saydam yüzey + kenar çizgisi. Katalogda parçanın NEYİ tuttuğunu söyler. */
function baglam(THREE, geo, { opaklik = 0.12 } = {}) {
  const g = new THREE.Group();
  const yuz = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x9aa6bd, roughness: .5, metalness: .1, transparent: true, opacity: opaklik, depthWrite: false }));
  yuz.userData.baglam = true;
  const kenar = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 24), new THREE.LineBasicMaterial({ color: 0x8792a8, transparent: true, opacity: .45 }));
  g.add(yuz, kenar);
  g.userData.baglam = true;
  return g;
}
/** Yuvarlak köşeli dikdörtgen Shape (merkezde). */
function yuvarlakDikdortgen(THREE, w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  r = Math.min(r, w / 2, h / 2);
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0);
  s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2);
  s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI);
  s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5);
  return s;
}
/** Shape'i z = 0'dan yukarı `der` kadar çek (pah isteğe bağlı). */
function cekGeo(THREE, shape, der, pah = 0) {
  const geo = new THREE.ExtrudeGeometry(shape, { depth: Math.max(1e-5, der - 2 * pah), bevelEnabled: pah > 0, bevelThickness: pah, bevelSize: pah, bevelSegments: 2, curveSegments: 10 });
  if (pah > 0) geo.translate(0, 0, pah);
  return geo;
}

/* ── akışkan bağlantı yardımcıları ──
   Uçuş hatları çoğunlukla 37° havşalı (AN/MS) bağlantıyla birleşir: borunun ucunda
   kovan, üstünde altıgen B somunu, karşıda nipel. Bu üçlü bir hat ucunu "boru
   kesilmiş" değil "bağlanmış" yapar. Eksen +Z, borunun girdiği yön −Z. */
function bSomunu(THREE, M, r) {
  const g = new THREE.Group();
  const rc = r * 2.4;
  const somun = new THREE.Mesh(paylas(`bsom:${r}`, () => cylGeoZ(rc, rc, r * 3.2, 6)), M.alu);
  somun.position.z = r * 1.6;
  const kovan = new THREE.Mesh(paylas(`bkov:${r}`, () => cylGeoZ(r * 1.25, r * 1.4, r * 1.6, 16)), M.metal);
  kovan.position.z = -r * 0.6;
  const nipel = new THREE.Mesh(paylas(`bnip:${r}`, () => cylGeoZ(r * 1.6, r * 1.6, r * 2.2, 6)), M.koyuMetal);
  nipel.position.z = r * 4.3;
  g.add(somun, kovan, nipel);
  return g;
}

/* ── konnektör yuvası (MIL-DTL-38999 seri III sınıfı, panel tipi) ──
   Kare flanş + 4 vida, dişli kovan, ekleme yüzü (iğneler), anahtar yuvası.
   Kapaklı ise iple bağlı toz kapağı takılı. Montaj yüzü z = 0, eksen +Z. */
function yuvaKonnektor(THREE, M, r, { kapak = false, iyne = 7, anahtarAci = Math.PI / 2 } = {}) {
  const g = new THREE.Group();
  const a = r * 2.3, tf = r * 0.16;
  const fl = new THREE.Mesh(pahliKutuGeo(a, a, tf, tf * 0.3), M.alu);
  fl.position.z = tf / 2;
  g.add(fl);
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const v = civataBasi(THREE, M, r * 0.16, { rondela: false, mat: M.koyuMetal });
    v.position.set(x * a * 0.36, y * a * 0.36, tf);
    g.add(v);
  }
  const kovan = new THREE.Mesh(cylGeoZ(r, r, r * 0.9, 32), M.alu);
  kovan.position.z = tf + r * 0.45;
  g.add(kovan);
  for (let i = 0; i < 4; i++) {
    const d = new THREE.Mesh(paylas(`ykDis:${r}`, () => halkaGeo(THREE, r * 0.99, r * 1.04, r * 0.05, 32)), M.metal);
    d.position.z = tf + r * (0.3 + i * 0.13);
    g.add(d);
  }
  if (kapak) {
    const kp = new THREE.Mesh(cylGeoZ(r * 1.12, r * 1.12, r * 0.55, 32), M.koyuMetal);
    kp.position.z = tf + r * 0.9 + r * 0.1;
    const tirtil = new THREE.Mesh(cylGeoZ(r * 1.14, r * 1.14, r * 0.3, 24), M.black);
    tirtil.position.z = tf + r * 0.85;
    g.add(kp, tirtil);
    /* ip: kapaktan flanşın köşesine sarkan tel halat */
    const ip = new THREE.CatmullRomCurve3([new THREE.Vector3(r * 1.1, 0, tf + r * 0.8), new THREE.Vector3(r * 1.5, -r * 0.3, tf + r * 0.4), new THREE.Vector3(a * 0.42, -a * 0.42, tf + r * 0.05)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(ip, 10, r * 0.04, 5, false), M.metal));
  } else {
    const yuz = new THREE.Mesh(cylGeoZ(r * 0.8, r * 0.8, r * 0.02, 28), M.black);
    yuz.position.z = tf + r * 0.86;
    g.add(yuz);
    const pinG = paylas(`ykPin:${r}`, () => cylGeoZ(r * 0.05, r * 0.05, r * 0.08, 8));
    for (let i = 0; i < iyne; i++) {
      const p = new THREE.Mesh(pinG, M.gold);
      const ra = i ? r * 0.48 : 0, f = (i - 1) * TAU / Math.max(1, iyne - 1);
      p.position.set(Math.cos(f) * ra, Math.sin(f) * ra, tf + r * 0.9);
      g.add(p);
    }
    /* anahtar yuvası: ana anahtar kanalı (koyu çentik) */
    const anahtar = new THREE.Mesh(new THREE.BoxGeometry(r * 0.22, r * 0.12, r * 0.92), M.black);
    anahtar.position.set(Math.cos(anahtarAci) * r * 0.95, Math.sin(anahtarAci) * r * 0.95, tf + r * 0.45);
    anahtar.rotation.z = anahtarAci - Math.PI / 2;
    g.add(anahtar);
  }
  return g;
}

/**
 * Cıvata çemberi: bir flanşı karşı parçaya bağlayan cıvatalar.
 *
 * Her cıvata ISO 4017 altıgen baş + ISO 7089 rondela (yardımcı civataBasi);
 * yatak yüzü z = 0, yani flanşın ÜSTÜNE oturur, içine gömülmez. Sayı katalogdaki
 * bağlantı satırından gelir — çizim ile tanım ayrışamaz.
 *
 * `flans: true` (katalog) iki flanşı, contayı ve alttaki kilitli somunları da çizer:
 * tek başına bir cıvata dizisi havada duran başlar gibi okunuyordu.
 */
export function boltCircle(THREE, M, r, n = 12, { head = null, flans = false } = {}) {
  const g = new THREE.Group();
  const rb = head ?? Math.max(r * 0.035, 0.006);
  const d = rb / 0.924;                                    // köşe yarıçapı 0,924d → nominal çap
  for (let i = 0; i < n; i++) {
    const a = i * TAU / n;
    const b = civataBasi(THREE, M, d);
    b.position.set(Math.cos(a) * r, Math.sin(a) * r, 0);
    b.rotation.z = a;
    g.add(b);
  }
  if (flans) {
    const t = 1.6 * d, en = 2.6 * d;
    const ust = new THREE.Mesh(halkaGeo(THREE, r - en, r + en, t, 96), M.alu);
    ust.position.z = -t;
    const conta = new THREE.Mesh(halkaGeo(THREE, r - en * 0.7, r + en * 0.7, t * 0.12, 96), M.conta);
    conta.position.z = -t - t * 0.12;
    const alt = new THREE.Mesh(halkaGeo(THREE, r - en * 1.15, r + en * 1.15, t, 96), M.aluDark);
    alt.position.z = -2 * t - t * 0.12;
    /* boru (gövde) duvarı: flanşın neyin ucunda olduğunu söyler */
    const duvar = new THREE.Mesh(halkaGeo(THREE, r - en * 1.15, r - en * 0.75, t * 2.6, 96), M.aluDark);
    duvar.position.z = -2 * t - t * 0.12 - t * 2.6;
    g.add(ust, conta, alt, duvar);
    for (let i = 0; i < n; i++) {
      const a = i * TAU / n;
      const s = kilitliSomun(THREE, M, d);
      s.position.set(Math.cos(a) * r, Math.sin(a) * r, -2 * t - t * 0.12);
      s.scale.z = -1;                                      // alttan: yatak yüzü alt flanşın altında
      g.add(s);
    }
  }
  g.userData.notes = { why: 'Flanşı karşı parçaya bağlar; cıvata sayısı katalogdaki bağlantı satırından gelir — çizim ile tanım ayrışamaz. Rondela yükü flanşa yayar, kilitli somun titreşimde gevşemeyi önler.' };
  return g;
}

/**
 * Petek sandviç panel: iki yüz levhası, aralarında alüminyum petek çekirdek,
 * çevrede kenar kapatma kanalı ve ekipmanın cıvatalandığı gömme inserler.
 *
 * Merkez kökende (kalınlık ±t/2) — satellite_integration ve biçim grameri bu
 * yerleşimle konumlar. İnserler yüzeyle aynı hizada, ortasında dişli delik:
 * eski sürümde paneli boydan boya delen çubuklar olarak çiziliyordu.
 * `kesit: true` (katalog) bir köşede üst levhayı kaldırıp altıgen hücreleri gösterir.
 */
export function honeycombPanel(THREE, M, w, h, t, { inserts = true, osrMap = null, kesit = false } = {}) {
  const g = new THREE.Group();
  const face = osrMap
    ? new THREE.MeshStandardMaterial({ map: osrMap, roughness: .12, metalness: .3 })
    : M.alu;
  if (osrMap) { osrMap.repeat.set(Math.max(2, w * 2.2), Math.max(2, h * 2.2)); }
  const ty = Math.max(0.0005, t * 0.03);                   // yüz levhası (0,5 mm sınıfı)
  const ek = (m, x, y, z) => { m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  const kk = Math.max(0.006, t * 0.35);                    // kenar kanalı genişliği
  const kx = kesit ? Math.min(w * 0.3, 0.16) : 0, ky = kesit ? Math.min(h * 0.32, 0.12) : 0;   // açılan köşe (+X, −Y)
  const tc = t - 2 * ty;
  /* L biçimli parça: köşe (+X, −Y) açıksa iki kutu, değilse tek kutu */
  const lParca = (z, kalin, mat, ic = 0) => {
    const W = w - 2 * ic, H = h - 2 * ic;
    if (!kesit) { ek(new THREE.Mesh(new THREE.BoxGeometry(W, H, kalin), mat), 0, 0, z); return; }
    ek(new THREE.Mesh(new THREE.BoxGeometry(W - kx, H, kalin), mat), -kx / 2, 0, z);
    ek(new THREE.Mesh(new THREE.BoxGeometry(kx, H - ky, kalin), mat), W / 2 - kx / 2, ky / 2, z);
  };
  /* çekirdek bloğu (koyu): kenarda görünür; kesit köşesinde yerini hücreler alır */
  lParca(0, tc, M.koyuMetal, kk);
  /* üst yüz levhası: kesit varsa köşe açık */
  lParca(t / 2 - ty / 2, ty, face);
  ek(new THREE.Mesh(new THREE.BoxGeometry(w, h, ty), M.aluDark), 0, 0, -t / 2 + ty / 2);
  /* kenar kapatma kanalı (C profil): çekirdeği kapatır, panel kenarında görülen şey.
     Kesitte açılan köşenin iki kenarı (sağ ve alt) kısalır. */
  ek(new THREE.Mesh(new THREE.BoxGeometry(w, kk, tc), M.aluDark), 0, h / 2 - kk / 2, 0);
  ek(new THREE.Mesh(new THREE.BoxGeometry(w - kx, kk, tc), M.aluDark), -kx / 2, -h / 2 + kk / 2, 0);
  ek(new THREE.Mesh(new THREE.BoxGeometry(kk, h - 2 * kk, tc), M.aluDark), -w / 2 + kk / 2, 0, 0);
  ek(new THREE.Mesh(new THREE.BoxGeometry(kk, h - 2 * kk - ky, tc), M.aluDark), w / 2 - kk / 2, ky / 2, 0);
  if (kesit) {
    /* altıgen hücreler: 6 segmentli lathe halkası = altıgen tüp; tek InstancedMesh */
    const hc = 0.0048, duv = 0.0003;                        // 3/16" hücre, 0,3 mm folyo (çizimde kalınlaştırılmış)
    const hucre = latheZ(_V2(THREE, [[hc / 2 - duv * 2, 0], [hc / 2, 0], [hc / 2, t - 2 * ty], [hc / 2 - duv * 2, t - 2 * ty], [hc / 2 - duv * 2, 0]]), 6, null).geometry;
    const dxh = hc * 1.5, dyh = hc * Math.sqrt(3);
    const nx = Math.floor(kx / dxh), ny = Math.floor(ky / (dyh / 2));
    const im = new THREE.InstancedMesh(hucre, M.alu, nx * ny);
    const mt = new THREE.Matrix4(); let k = 0;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const x = w / 2 - kx + hc + i * dxh, y = -h / 2 + hc + j * dyh / 2 + (i % 2 ? dyh / 4 : 0);
      if (x > w / 2 - hc * 0.6 || y > -h / 2 + ky - hc * 0.6) continue;
      mt.makeTranslation(x, y, -t / 2 + ty); im.setMatrixAt(k++, mt);
    }
    im.count = k;
    g.add(im);
  }
  if (inserts) {
    /* gömme inserler: yüzeyle aynı hizada flanş + dişli delik; ızgara aralığı ekipman
       ayaklarının neden oldukları yerde durduğunu açıklar */
    const nx = Math.max(2, Math.round(w / 0.11)), ny = Math.max(2, Math.round(h / 0.11));
    const ri = Math.min(0.0055, t * 0.3);
    const fl = paylas(`insF:${ri}`, () => halkaGeo(THREE, ri * 0.42, ri, 0.0004, 16));
    const del = paylas(`insD:${ri}`, () => cylGeoZ(ri * 0.42, ri * 0.42, 0.0003, 12));
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const x = (i / (nx - 1) - 0.5) * w * 0.86, y = (j / (ny - 1) - 0.5) * h * 0.86;
      if (kesit && x > w / 2 - kx - ri && y < -h / 2 + ky + ri) continue;
      ek(new THREE.Mesh(fl, M.aluDark), x, y, t / 2);
      ek(new THREE.Mesh(del, M.black), x, y, t / 2 + 0.00016);
    }
  }
  g.userData.notes = { why: 'Yüz levhaları, kenar kapatma kanalı ve ekipmanın cıvatalandığı gömme inserler: 25 mm\'lik yapı, karton değil. Çekirdek eğilmede levhaları ayrı tutar, ağırlığın çoğu boşluktur.' };
  return g;
}

/**
 * Equipment box: chassis, mounting feet, a connector bank and a decal.
 *
 * The connector count follows the box's declared power and data: a unit
 * that draws 340 W and moves 420 Mbps does not leave the bench with two
 * plugs on it.
 */
export function equipmentBox(THREE, M, w, h, d, opts = {}) {
  const {
    connectors = 4, decal = null, fins = false, tip = 'genel',
    kapakVida = 14, flans = true, dolgu = true,
  } = opts;
  const g = new THREE.Group();
  const ek = (m) => { m.castShadow = true; m.receiveShadow = true; g.add(m); return m; };

  /* The housing is three plates, not one block. A milled shell has a
     shoulder where the lid lands and a flange where it bolts down, and
     those two steps are most of what tells the eye it was machined
     rather than extruded. One BoxGeometry cannot say any of it. */
  const govdeY = h * 0.78;
  const govde = ek(new THREE.Mesh(new THREE.BoxGeometry(w, govdeY, d), M.alu));
  govde.position.y = -h * 0.06;

  /* Shoulder: a thin proud band at the lid joint. This is the chamfer
     substitute - a real bevel would cost a custom geometry per box, and
     the step reads the same at every distance that matters here. */
  const omuz = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 1.02, h * 0.05, d * 1.02), M.aluDark));
  omuz.position.y = govdeY / 2 - h * 0.06;

  /* Lid, inset, with the gap that says it comes off. */
  const kapak = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.94, h * 0.1, d * 0.94), M.metal));
  kapak.position.y = govdeY / 2 + h * 0.02;

  /* Closure screws right round the lid. On real hardware this line is the
     single most recognisable feature of an equipment box. */
  const cevre = 2 * (w * 0.94 + d * 0.94);
  const n = Math.max(6, kapakVida);
  for (let i = 0; i < n; i++) {
    const t = (i / n) * cevre;
    let x, z;
    const a = w * 0.94, b = d * 0.94;
    if (t < a) { x = -a / 2 + t; z = -b / 2; }
    else if (t < a + b) { x = a / 2; z = -b / 2 + (t - a); }
    else if (t < 2 * a + b) { x = a / 2 - (t - a - b); z = b / 2; }
    else { x = -a / 2; z = b / 2 - (t - 2 * a - b); }
    const v = ek(new THREE.Mesh(cylGeoY(Math.min(w, d) * 0.018, Math.min(w, d) * 0.018, h * 0.03, 6), M.koyuMetal));
    v.position.set(x * 0.94, govdeY / 2 + h * 0.07, z * 0.94);
  }

  if (flans) {
    /* Mounting flange: wider than the body, because the bolts have to go
       somewhere that is not the pressure shell of the box. */
    const fl = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 1.18, h * 0.06, d * 1.06), M.aluDark));
    fl.position.y = -h * 0.45;
    for (const ex of [-1, 1]) for (const ez of [-1, 0, 1]) {
      const boss = ek(new THREE.Mesh(cylGeoY(Math.min(w, d) * 0.055, Math.min(w, d) * 0.06, h * 0.09, 10), M.alu));
      boss.position.set(ex * w * 0.55, -h * 0.43, ez * d * 0.4);
      const bas = ek(new THREE.Mesh(cylGeoY(Math.min(w, d) * 0.035, Math.min(w, d) * 0.035, h * 0.025, 6), M.gold));
      bas.position.set(ex * w * 0.55, -h * 0.37, ez * d * 0.4);
    }
  }
  if (dolgu) {
    /* Thermal gap filler. The box does not touch the panel; this does, and
       it is why the flange stands off at all. */
    const pad = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.92, h * 0.02, d * 0.9), M.conta));
    pad.position.y = -h * 0.5;
  }

  /* Lightening pockets on the two large faces. A milled housing has mass
     taken out wherever the load does not need it, and the ribs left
     between the pockets are the structure. A large face with nothing on it
     is the single strongest "this is a primitive" signal a box can send,
     and both long walls were bare. */
  {
    const sut = Math.max(2, Math.round(w / 0.085));
    const sir = Math.max(1, Math.round(govdeY / 0.075));
    const px = (w * 0.86) / sut, py = (govdeY * 0.72) / sir;
    for (const ez of [-1, 1]) {
      for (let i = 0; i < sut; i++) {
        for (let j = 0; j < sir; j++) {
          const cep = ek(new THREE.Mesh(
            new THREE.BoxGeometry(px * 0.76, py * 0.72, d * 0.03), M.koyuMetal));
          cep.position.set((i - (sut - 1) / 2) * px,
            -h * 0.06 + (j - (sir - 1) / 2) * py,
            ez * (d / 2 - d * 0.012));
        }
      }
    }
  }

  /* Connector bezel: a raised lip around the shells, not a panel over the
     face. The first attempt filled most of the front with a dark plate and
     the box read as a screen - the protection a connector bank actually
     has is a rim standing proud of it, so that is what is drawn. */
  {
    const bw = w * 0.82, bh = govdeY * 0.30, kal = Math.min(w, d) * 0.022;
    for (const [sw, sh, px, py] of [
      [bw, kal, 0, bh / 2], [bw, kal, 0, -bh / 2],
      [kal, bh + kal, -bw / 2, 0], [kal, bh + kal, bw / 2, 0],
    ]) {
      const cer = ek(new THREE.Mesh(new THREE.BoxGeometry(sw, sh, d * 0.05), M.aluDark));
      cer.position.set(px, -h * 0.08 + py, d / 2 + d * 0.012);
    }
  }
  const nk = Math.max(1, connectors);
  for (let i = 0; i < nk; i++) {
    const r = 0.012 + (i % 3) * 0.004;
    const x = (nk === 1 ? 0 : (i / (nk - 1) - 0.5)) * w * 0.68;
    const c = ek(new THREE.Mesh(cylGeoZ(r, r * 0.9, 0.022, 12), M.connector));
    c.position.set(x, -h * 0.08, d / 2 + 0.011);
    const shell = ek(new THREE.Mesh(new THREE.TorusGeometry(r * 1.25, r * 0.22, 6, 14), M.aluDark));
    shell.position.copy(c.position);
    /* Backshell and its strain relief: the harness does not hang off the
       pins, it hangs off this. */
    const arka = ek(new THREE.Mesh(cylGeoZ(r * 1.15, r * 1.3, 0.016, 10), M.aluDark));
    arka.position.set(x, -h * 0.08, d / 2 + 0.028);
    /* Keyway: the notch that stops the wrong plug going in. */
    const anahtar = ek(new THREE.Mesh(new THREE.BoxGeometry(r * 0.5, r * 0.5, 0.006), M.gold));
    anahtar.position.set(x, -h * 0.08 + r * 1.2, d / 2 + 0.02);
  }

  /* Identification: the big decal, plus the small plate every flight box
     carries with its serial on it. */
  if (decal) {
    const m = ek(new THREE.Mesh(new THREE.PlaneGeometry(w * 0.6, w * 0.6 * 96 / 256),
      new THREE.MeshStandardMaterial({ map: decal, roughness: .8, metalness: .05 })));
    m.position.set(0, govdeY / 2 + h * 0.075, 0);
    m.rotation.x = -Math.PI / 2;
  }
  const kunye = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.2, h * 0.008, d * 0.12), M.white));
  kunye.position.set(-w * 0.3, govdeY / 2 + h * 0.075, d * 0.3);

  if (fins) {
    for (let i = 0; i < 7; i++) {
      const fin = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.96, govdeY * 0.5, 0.004), M.aluDark));
      fin.position.set(0, -h * 0.02, (i / 6 - 0.5) * d * 0.82);
    }
  }

  /* What the box IS. Three machines were rendering identically because
     nothing distinguished them; these are the features you would use to
     tell them apart on a bench. */
  if (tip === 'guc') {
    /* Heavy power connectors and the fuse bank behind them. */
    for (const e of [-1, 1]) {
      const agir = ek(new THREE.Mesh(cylGeoZ(0.026, 0.024, 0.03, 14), M.bakir));
      agir.position.set(e * w * 0.3, h * 0.12, d / 2 + 0.015);
      const kelep = ek(new THREE.Mesh(new THREE.TorusGeometry(0.03, 0.006, 6, 16), M.aluDark));
      kelep.position.copy(agir.position);
    }
    for (let i = 0; i < 6; i++) {
      const sig = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.07, h * 0.05, d * 0.14), M.ikaz));
      sig.position.set((i / 5 - 0.5) * w * 0.7, govdeY / 2 + h * 0.065, -d * 0.28);
    }
    /* Bus bar: the only thing in the box that carries the whole load. */
    const bara = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.8, h * 0.03, d * 0.05), M.bakir));
    bara.position.set(0, -h * 0.28, d * 0.36);
  } else if (tip === 'batarya') {
    /* Cells, seen through a cut-away wall. A battery is a box full of
       cylinders and nothing else about it matters as much. */
    const pencere = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.86, govdeY * 0.7, d * 0.02),
      new THREE.MeshStandardMaterial({ color: 0x8aa0b4, roughness: .3, metalness: .2,
        transparent: true, opacity: .26, depthWrite: false })));
    pencere.position.set(0, -h * 0.06, -d / 2 + d * 0.01);
    const sut = Math.max(3, Math.round(w / 0.055));
    for (let i = 0; i < sut; i++) {
      for (const sy of [-1, 1]) {
        const hucre = ek(new THREE.Mesh(cylGeoY(0.017, 0.017, govdeY * 0.6, 12), M.koyuMetal));
        hucre.position.set((i / (sut - 1) - 0.5) * w * 0.78, -h * 0.06, sy * d * 0.2);
      }
    }
    /* Vent port: a cell that goes runaway has to have somewhere to go. */
    const vent = ek(new THREE.Mesh(cylGeoY(0.014, 0.014, h * 0.06, 12), M.koyuMetal));
    vent.position.set(w * 0.33, govdeY / 2 + h * 0.05, d * 0.25);
    const izgara = ek(new THREE.Mesh(new THREE.TorusGeometry(0.016, 0.004, 6, 14), M.alu));
    izgara.position.set(w * 0.33, govdeY / 2 + h * 0.08, d * 0.25);
  } else if (tip === 'rf') {
    /* Waveguide flange: the output does not leave on a coax, it leaves on
       a rectangular pipe with a bolt pattern around it. */
    const bayrak = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.22, h * 0.22, d * 0.04), M.gold));
    bayrak.position.set(w * 0.28, h * 0.1, -d / 2 - d * 0.02);
    for (let i = 0; i < 4; i++) {
      const a = i * TAU / 4 + Math.PI / 4;
      const c = ek(new THREE.Mesh(cylGeoZ(0.004, 0.004, d * 0.05, 6), M.koyuMetal));
      c.position.set(w * 0.28 + Math.cos(a) * w * 0.085, h * 0.1 + Math.sin(a) * h * 0.085, -d / 2 - d * 0.02);
    }
    const agiz = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.1, h * 0.05, d * 0.03), M.koyuMetal));
    agiz.position.set(w * 0.28, h * 0.1, -d / 2 - d * 0.035);
    /* Heat spreader: a TWTA is 38% efficient and the rest leaves here. */
    for (let i = 0; i < 5; i++) {
      const kaburga = ek(new THREE.Mesh(new THREE.BoxGeometry(w * 0.9, govdeY * 0.14, d * 0.035), M.metal));
      kaburga.position.set(0, -h * 0.3 + i * govdeY * 0.14, -d * 0.35);
    }
  }
  return g;
}

/**
 * MLI örtü sargısı: bir gövdeyi saran çok katmanlı yalıtım battaniyesi.
 *
 * Silindirik kabuk ÇİFT yüzlü (içi de görünür: eski sürüm tek yüzlüydü ve uzak
 * yarı kayboluyordu), bindirmeli bir dikiş (üst kanat cırt bantla kapanır),
 * iki uçta kenar bağlama bandı, çevre dikiş bantları ve topraklama kulakçığı.
 * Köken gövdenin merkezi; eksen `axis` (z ya da x). `govde: true` (katalog)
 * sarılan gövdeyi yarı saydam bağlam olarak çizer.
 */
export function blanketWrap(THREE, M, r, len, map, { seams = 6, axis = 'z', govde = false } = {}) {
  const g = new THREE.Group();
  const ic = new THREE.Group();                            // önce z ekseninde kurulur, sonda eksene çevrilir
  /* Doku isteğe bağlı: tuvali olmayan çağıran (Node tarafı) ya da yalnız `blanket: true`
     diyen satır yine battaniye alır; `map: undefined` ile repeat atamak çöküyordu. */
  const mat = map
    ? new THREE.MeshStandardMaterial({ map, roughness: .6, metalness: .5, side: THREE.DoubleSide })
    : new THREE.MeshStandardMaterial({ color: M.mli.color, roughness: .62, metalness: .5, side: THREE.DoubleSide });
  if (map) map.repeat.set(4, 2);
  const bos = 0.18;                                        // bindirme açıklığı (radyan)
  const kabuk = new THREE.Mesh(cylGeoZ(r, r, len, 48, true, bos / 2, TAU - bos), mat);
  kabuk.castShadow = true;
  ic.add(kabuk);
  /* bindirme kanadı: dikişin üstüne binen, biraz kabarık battaniye kenarı */
  const kanat = new THREE.Mesh(cylGeoZ(r * 1.012, r * 1.012, len, 6, true, -bos * 0.7, bos * 1.1), mat);
  ic.add(kanat);
  const cirt = new THREE.Mesh(cylGeoZ(r * 1.016, r * 1.016, len * 0.96, 4, true, -bos * 0.45, bos * 0.6), M.mliSilver);
  ic.add(cirt);
  /* çevre dikiş bantları (gümüş, ince): katmanları bir arada tutar */
  const bantG = (h) => cylGeoZ(r * 1.006, r * 1.006, h, 48, true);
  for (const e of [-1, 1]) {
    const b = new THREE.Mesh(bantG(Math.min(0.02, len * 0.05)), M.mliSilver);
    b.position.z = e * (len / 2 - Math.min(0.01, len * 0.025));
    ic.add(b);
  }
  for (let i = 1; i < seams; i++) {
    const b = new THREE.Mesh(bantG(Math.min(0.008, len * 0.02)), M.mliSilver);
    b.position.z = -len / 2 + i * len / seams;
    ic.add(b);
  }
  /* topraklama kulakçığı: alüminize katmanları yapıya bağlayan şerit ve pabuç */
  /* dikiş −Y'de (θ = 0); kulakçık +X yüzünde */
  const kul = new THREE.Mesh(new THREE.BoxGeometry(0.0006, r * 0.08, len * 0.06), M.alu);
  kul.position.set(r * 1.02, 0, len * 0.32);
  const pab = new THREE.Mesh(halkaGeo(THREE, 0.0025, 0.0055, 0.001, 16), M.bakir);
  pab.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0));
  pab.position.set(r * 1.025, 0, len * 0.32 - len * 0.03);
  ic.add(kul, pab);
  if (govde) ic.add(baglam(THREE, cylGeoZ(r * 0.94, r * 0.94, len * 1.06, 32), { opaklik: 0.2 }));
  if (axis === 'x') ic.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0));
  g.add(ic);
  g.userData.notes = { why: 'Çok katmanlı yalıtım: ışınımla ısı alışverişini keser. Battaniye gövdeye değmez (temas ısı köprüsüdür); bindirmeli dikiş cırt bantla kapanır, topraklama kulakçığı alüminize katmanlarda yük birikmesini önler.' };
  return g;
}

/**
 * Tek yakıtlı tutum iticisi (1–22 N sınıfı). Montaj braketi z = 0'da, itme
 * ekseni +Z (yüzeyden dışarı). Aşağıdan yukarı: braket (3 cıvata), çift yuvalı
 * solenoid vana + konnektör + yakıt girişi, ısıl yalıtım ayakları (ince
 * borular: katalizör yatağının 300 °C'si vanaya geçmesin), ısıtıcı sargılı
 * katalizör yatağı ve termoçift, içi boş çan lüle.
 */
export function thruster(THREE, M, scale = 1) {
  const g = new THREE.Group(), s = scale;
  /* braket: üçgen flanş + üç cıvata */
  const br = new THREE.Mesh(cylGeoZ(0.026 * s, 0.026 * s, 0.004 * s, 3), M.aluDark);
  br.position.z = 0.002 * s;
  g.add(br);
  for (let i = 0; i < 3; i++) {
    const a = i * TAU / 3 - Math.PI / 2;                    // üç kenarlı flanşın köşeleri: −90°, 30°, 150°
    const v = civataBasi(THREE, M, 0.003 * s);
    v.position.set(Math.cos(a) * 0.017 * s, Math.sin(a) * 0.017 * s, 0.004 * s);
    g.add(v);
  }
  /* çift yuvalı vana: iki bobin üst üste — tek vana arızası iticiyi açık bırakamaz */
  for (let i = 0; i < 2; i++) {
    const bob = new THREE.Mesh(cylGeoZ(0.011 * s, 0.011 * s, 0.014 * s, 24), i ? M.aluDark : M.alu);
    bob.position.z = 0.004 * s + 0.007 * s + i * 0.0155 * s;
    g.add(bob);
  }
  const kon = konnektorFisi(THREE, M, 0.005 * s, { kuyruk: 0.03 * s });
  kon.rotation.z = Math.PI;                                 // takma yüzü −X (vanaya), kablo +X
  kon.position.set(0.016 * s, 0, 0.015 * s);
  g.add(kon);
  const giris = new THREE.CatmullRomCurve3([new THREE.Vector3(-0.011 * s, 0, 0.012 * s), new THREE.Vector3(-0.022 * s, 0, 0.012 * s), new THREE.Vector3(-0.03 * s, 0, 0.004 * s), new THREE.Vector3(-0.045 * s, 0, 0.004 * s)]);
  g.add(new THREE.Mesh(new THREE.TubeGeometry(giris, 16, 0.0016 * s, 8, false), M.metal));
  /* ısıl yalıtım: üç ince boru ayak + ısı kalkanı disk */
  const zV = 0.035 * s, zK = 0.05 * s;
  const kalkan = new THREE.Mesh(cylGeoZ(0.012 * s, 0.012 * s, 0.0008 * s, 24), M.mliSilver);
  kalkan.position.z = zV + 0.002 * s;
  g.add(kalkan);
  for (let i = 0; i < 3; i++) {
    const a = i * TAU / 3;
    g.add(cubuk(THREE, new THREE.Vector3(Math.cos(a) * 0.007 * s, Math.sin(a) * 0.007 * s, zV), new THREE.Vector3(Math.cos(a) * 0.005 * s, Math.sin(a) * 0.005 * s, zK), 0.0008 * s, M.metal, 6));
  }
  /* katalizör yatağı: odası + ısıtıcı sargısı (helis) + termoçift */
  const oda = new THREE.Mesh(cylGeoZ(0.0065 * s, 0.0065 * s, 0.026 * s, 20), M.koyuMetal);
  oda.position.z = zK + 0.013 * s;
  g.add(oda);
  const helis = [];
  for (let i = 0; i <= 120; i++) { const t = i / 120, f = t * TAU * 7; helis.push(new THREE.Vector3(Math.cos(f) * 0.0072 * s, Math.sin(f) * 0.0072 * s, zK + 0.003 * s + t * 0.02 * s)); }
  g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(helis), 240, 0.0006 * s, 5, false), M.gold));
  /* ısı kalkanı: sargının üstünü saran ince folyo kılıf (ısıtıcı çıplak durmaz) */
  const kilif = new THREE.Mesh(cylGeoZ(0.0082 * s, 0.0082 * s, 0.017 * s, 24, true), M.mliSilver);
  kilif.position.z = zK + 0.0125 * s;
  g.add(kilif);
  const tc = new THREE.CatmullRomCurve3([new THREE.Vector3(0.0068 * s, 0, zK + 0.022 * s), new THREE.Vector3(0.012 * s, 0, zK + 0.015 * s), new THREE.Vector3(0.016 * s, 0, zV)]);
  g.add(new THREE.Mesh(new THREE.TubeGeometry(tc, 12, 0.0005 * s, 5, false), M.metal));
  /* lüle: boğaz → çan; dış koyu metal, içi kurum (arka yüzden siyah) */
  const zT = zK + 0.026 * s, rT = 0.0018 * s, rE = 0.011 * s, Lb = 0.038 * s;
  const prof = [];
  for (let i = 0; i <= 18; i++) { const u = i / 18; prof.push(new THREE.Vector2(rT + (rE - rT) * (1 - (1 - u) ** 2.2), zT + 0.003 * s + u * Lb)); }
  const dis = latheZ([new THREE.Vector2(0.0058 * s, zT), new THREE.Vector2(rT * 1.6, zT + 0.003 * s), ...prof.slice(1).map(v => new THREE.Vector2(v.x + 0.0006 * s, v.y))], 32, M.metal);   // niyobyum lüle: açık metal
  const icMat = new THREE.MeshStandardMaterial({ color: 0x15171b, roughness: .9, metalness: .2, side: THREE.BackSide });
  const ic = latheZ(prof, 32, icMat);
  const dudak = new THREE.Mesh(halkaGeo(THREE, rE, rE + 0.0009 * s, 0.0012 * s, 32), M.metal);
  dudak.position.z = zT + 0.003 * s + Lb - 0.0012 * s;
  g.add(dis, ic, dudak);
  g.userData.notes = { regime: 'propulsion',
    why: 'Tek yakıtlı itici: hidrazin katalizör yatağında ayrışır, sıcak gaz lüleden çıkar. Çift yuvalı vana tek arızada iticinin açık kalmasını önler; ince borulu ayaklar yatağın ısısını vanaya geçirmez.' };
  return g;
}

/**
 * Yıldız izleyici perdesi: tek konik kabuk (dışı metal, içi mat siyah), içte
 * aralıklı siyah halka kanatçıklar (her biri bir kaçak ışık yolunu keser), ağızda
 * keskin dudak, tabanda cıvatalı flanş. Eksen +Z, uzunluk ±len/2 — satellite_integration
 * perdeyi optik başlığın üstüne bu yerleşimle koyar.
 */
export function baffle(THREE, M, r, len) {
  const g = new THREE.Group();
  const r0 = r * 0.86, r1 = r * 1.12;                       // taban ve ağız iç yarıçapı
  const dis = latheZ([new THREE.Vector2(r0 + r * 0.03, -len / 2), new THREE.Vector2(r1 + r * 0.03, len / 2)], 48, M.alu);
  const icMat = new THREE.MeshStandardMaterial({ color: 0x0c0d10, roughness: .95, metalness: 0, side: THREE.BackSide });
  const ic = latheZ([new THREE.Vector2(r0, -len / 2), new THREE.Vector2(r1, len / 2)], 48, icMat);
  g.add(dis, ic);
  /* kanatçıklar: içe uzanan siyah halkalar; iç kenarları kabul konisini çizer */
  const n = 6;
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n, rr = r0 + (r1 - r0) * t, rin = r0 * (0.72 + 0.22 * t);
    const k = new THREE.Mesh(halkaGeo(THREE, rin, rr, Math.max(0.0006, len * 0.006), 48), M.black);
    k.position.z = -len / 2 + t * len;
    g.add(k);
  }
  /* ağız dudağı ve taban flanşı */
  const dudak = new THREE.Mesh(halkaGeo(THREE, r1, r1 + r * 0.06, len * 0.02, 48), M.aluDark);
  dudak.position.z = len / 2 - len * 0.02;
  const fl = new THREE.Mesh(halkaGeo(THREE, r0, r0 + r * 0.32, len * 0.04, 48), M.aluDark);
  fl.position.z = -len / 2;
  g.add(dudak, fl);
  for (let i = 0; i < 6; i++) {
    const a = i * TAU / 6;
    const v = civataBasi(THREE, M, r * 0.06, { rondela: false, mat: M.koyuMetal });
    v.position.set(Math.cos(a) * (r0 + r * 0.2), Math.sin(a) * (r0 + r * 0.2), -len / 2 + len * 0.04);
    g.add(v);
  }
  g.userData.notes = { regime: 'attitude',
    why: 'Güneşin ve parlak cisimlerin kaçak ışığını keser: içteki kanatçıklar saçılmayı katman katman söndürür, iç yüz mat siyahtır. Perdenin optikten uzun olması bu yüzdendir.' };
  return g;
}

/**
 * Kablo demeti: yedi telli sarmal demet (merkez + altı, hafif büküm adımı),
 * aralıklı Kapton bant sargıları, nokta bağları ve ayaklı yastıklı P-kelepçeler.
 * Eksen `axis` (x ya da z), merkez kökende — satellite_integration bu yerleşimle konumlar.
 */
export function harnessRun(THREE, M, len, { r = 0.012, clamps = null, axis = 'x' } = {}) {
  const g = new THREE.Group(), ic = new THREE.Group();
  const rt = r * 0.33, adim = Math.max(0.2, len * 0.8);   // tel yarıçapı, büküm adımı
  const renk = [M.white, M.white, M.mliSilver, M.white, M.koyuMetal, M.white, M.white];
  for (let k = 0; k < 7; k++) {
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const x = -len / 2 + (i / 40) * len, f = k ? (k - 1) * TAU / 6 + (x / adim) * TAU : 0, ro = k ? r * 0.64 : 0;
      pts.push(new THREE.Vector3(x, Math.cos(f) * ro, Math.sin(f) * ro));
    }
    ic.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 60, rt, 8, false), renk[k]));
  }
  const n = clamps ?? Math.max(2, Math.round(len / 0.3));
  const kap = new THREE.MeshStandardMaterial({ color: 0xb87b2a, roughness: .35, metalness: .1 });
  for (let i = 0; i < n * 3; i++) {
    const x = (i / (n * 3 - 1) - 0.5) * len * 0.92;
    if (i % 3 === 1) {
      const bant = new THREE.Mesh(cylGeoX(r * 1.02, r * 1.02, r * 0.9, 20, true), kap);
      bant.position.x = x;
      ic.add(bant);
    } else if (i % 3 === 2) {
      const bag = new THREE.Mesh(new THREE.TorusGeometry(r * 1.03, r * 0.07, 4, 16), M.white);
      bag.position.x = x; bag.rotation.y = Math.PI / 2;
      ic.add(bag);
    }
  }
  /* P-kelepçeler: yastık + bant + kulakçık (−Z) + ayak */
  for (let i = 0; i < n; i++) {
    const x = (i / Math.max(1, n - 1) - 0.5) * len * 0.94;
    const yas = new THREE.Mesh(new THREE.TorusGeometry(r * 1.12, r * 0.13, 6, 20), M.conta);
    yas.position.x = x; yas.rotation.y = Math.PI / 2;
    const bnt = new THREE.Mesh(new THREE.TorusGeometry(r * 1.26, r * 0.06, 4, 20), M.alu);
    bnt.position.x = x; bnt.rotation.y = Math.PI / 2;
    const kul = new THREE.Mesh(new THREE.BoxGeometry(r * 0.9, r * 0.9, r * 0.12), M.alu);
    kul.position.set(x, 0, -r * 1.75);
    const ayak = new THREE.Mesh(cylGeoZ(r * 0.32, r * 0.4, r * 0.9, 10), M.koyuMetal);
    ayak.position.set(x, 0, -r * 2.25);
    ic.add(yas, bnt, kul, ayak);
  }
  if (axis !== 'x') ic.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 1));
  g.add(ic);
  g.userData.notes = { why: 'Ekipmanlar arasında güç ve veri taşır. Teller hafif bükümle sarılır (demet esner, tek tele yük binmez); nokta bağları ve Kapton bant demeti toplar, yastıklı P-kelepçeler titreşimde yapıya sabitler.' };
  return g;
}

/**
 * Dalga kılavuzu: içi boş dikdörtgen kesit (iç yüzü karanlık, uçtan görünür),
 * uçlarda ve birleşimlerde kare UG tipi flanş + cıvatalar + conta çizgisi.
 * Eksen `axis` (x ya da z), merkez kökende — satellite_integration bu yerleşimle konumlar.
 */
export function waveguide(THREE, M, len, { w: wP = 0.05, h: hP = 0.025, axis = 'x' } = {}) {
  const g = new THREE.Group(), ic = new THREE.Group();
  /* eski yerleşim korunur: x ekseninde kesit Y = h, Z = w */
  const w = hP, h = wP;
  const d = Math.max(0.0015, w * 0.05);                    // duvar kalınlığı
  /* duvarlar: dört levha, X boyunca (içi boş) */
  const ust = new THREE.Mesh(new THREE.BoxGeometry(len, w, d), M.gold);
  ust.position.z = h / 2 - d / 2;
  const alt = ust.clone(); alt.position.z = -h / 2 + d / 2;
  const yan1 = new THREE.Mesh(new THREE.BoxGeometry(len, d, h - 2 * d), M.gold);
  yan1.position.y = w / 2 - d / 2;
  const yan2 = yan1.clone(); yan2.position.y = -w / 2 + d / 2;
  const icY = new THREE.Mesh(new THREE.BoxGeometry(len * 0.999, w - 2 * d, h - 2 * d), new THREE.MeshStandardMaterial({ color: 0x2a2416, roughness: .6, metalness: .6, side: THREE.BackSide }));
  ic.add(ust, alt, yan1, yan2, icY);
  const n = Math.max(2, Math.round(len / 0.35));
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1) - 0.5) * len * 0.98;
    const fl = new THREE.Mesh(pahliKutuGeo(0.008, w * 1.9, h * 2.4, 0.001), M.alu);
    fl.position.x = x;
    ic.add(fl);
    if (i > 0 && i < n - 1) {
      const conta = new THREE.Mesh(new THREE.BoxGeometry(0.0008, w * 1.92, h * 2.42), M.conta);
      conta.position.x = x;
      ic.add(conta);
    }
    for (const [yy, zz] of [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, -1], [0, 1]]) {
      const v = civataBasi(THREE, M, Math.min(w, h) * 0.12, { rondela: false, mat: M.koyuMetal });
      v.position.set(x + (i === n - 1 ? -0.004 : 0.004), yy * w * 0.78, zz * h * 0.98);
      v.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(i === n - 1 ? -1 : 1, 0, 0));
      ic.add(v);
    }
  }
  if (axis !== 'x') ic.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 1));
  g.add(ic);
  g.userData.notes = { why: 'Yüksek güçlü RF sinyalini koaksiyelden az kayıpla taşır; dikdörtgen kesit frekans bandına göre seçilir (geniş kenar yaklaşık yarım dalga boyundan büyük). Flanşlar cıvatalı ve contalıdır: birleşimde RF kaçağı ve sızıntı olmaz.' };
  return g;
}

/**
 * Menteşe ve mandal: iki yaprak, iç içe geçen menteşe yuvaları, pim (başlı +
 * kopilyalı) ve kapalı konumu tutan yaylı mandal.
 *
 * Eksen +X boyunca kökende (satellite_integration paneller arası eklemde bu
 * yerleşimle konumlar; uzunluk 0,09·s). Yapraklar ±Y'ye yatar, mandal +Z yüzünde.
 */
export function hingeLatch(THREE, M, s = 1) {
  const g = new THREE.Group();
  const L = 0.09 * s, rk = 0.011 * s, tp = 0.0035 * s, ly = 0.05 * s, nk = 5;
  const kL = L / nk;
  /* yaprak A (−Y) ve B (+Y): 4 köşeden vidalı, kenarları pahlı */
  for (const e of [-1, 1]) {
    const yap = new THREE.Mesh(pahliKutuGeo(L, ly, tp, 0.0008 * s), e < 0 ? M.alu : M.aluDark);
    yap.position.set(0, e * (rk * 0.6 + ly / 2), -rk + tp / 2);
    g.add(yap);
    for (const vx of [-1, 1]) for (const vy of [0.35, 0.8]) {
      const v = civataBasi(THREE, M, 0.003 * s, { mat: M.koyuMetal });
      v.position.set(vx * L * 0.33, e * (rk * 0.6 + ly * vy), -rk + tp);
      g.add(v);
    }
  }
  /* yuvalar: A ve B sırayla; boşluk 0,4 mm — dönebildiğini söyleyen çizgi */
  for (let i = 0; i < nk; i++) {
    const yuva = new THREE.Mesh(cylGeoX(rk, rk, kL - 0.0004 * s, 20), i % 2 ? M.aluDark : M.alu);
    yuva.position.x = -L / 2 + kL * (i + 0.5);
    g.add(yuva);
    /* yuvayı yaprağa bağlayan boyun */
    const boyun = new THREE.Mesh(new THREE.BoxGeometry(kL - 0.0004 * s, rk * 0.9, tp), i % 2 ? M.aluDark : M.alu);
    boyun.position.set(-L / 2 + kL * (i + 0.5), (i % 2 ? 1 : -1) * rk * 0.75, -rk + tp / 2);
    g.add(boyun);
  }
  /* pim: başlı uç + karşı uçta kopilya deliği ve kopilya */
  const pimBas = new THREE.Mesh(cylGeoX(rk * 0.55, rk * 0.55, 0.002 * s, 16), M.metal);
  pimBas.position.x = -L / 2 - 0.001 * s;
  const pimUc = new THREE.Mesh(cylGeoX(rk * 0.32, rk * 0.32, 0.006 * s, 12), M.metal);
  pimUc.position.x = L / 2 + 0.003 * s;
  const kopilya = new THREE.Mesh(new THREE.TorusGeometry(rk * 0.38, 0.0005 * s, 6, 16), M.metal);
  kopilya.position.x = L / 2 + 0.004 * s;
  kopilya.rotation.y = Math.PI / 2;
  g.add(pimBas, pimUc, kopilya);
  /* mandal: B yaprağına vidalı yuva, yaylı kanca, A yaprağında karşılık (kilit dili) */
  const yuva = new THREE.Mesh(pahliKutuGeo(0.022 * s, 0.014 * s, 0.012 * s, 0.001 * s), M.koyuMetal);
  yuva.position.set(0, rk * 0.6 + ly * 0.55, -rk + tp + 0.006 * s);
  const kanca = new THREE.Mesh(pahliKutuGeo(0.006 * s, 0.026 * s, 0.005 * s, 0.0008 * s), M.metal);
  kanca.position.set(0, rk * 0.6 + ly * 0.3, -rk + tp + 0.009 * s);
  const yay = new THREE.Mesh(cylGeoX(0.003 * s, 0.003 * s, 0.016 * s, 10), M.gold);
  yay.position.set(0, rk * 0.6 + ly * 0.66, -rk + tp + 0.013 * s);
  const dil = new THREE.Mesh(pahliKutuGeo(0.01 * s, 0.008 * s, 0.006 * s, 0.0008 * s), M.koyuMetal);
  dil.position.set(0, -rk * 0.6 - 0.006 * s, -rk + tp + 0.003 * s);
  g.add(yuva, kanca, yay, dil);
  g.userData.notes = { why: 'Açılan bir yapının (panel, kapak) dönme ekseni ve kapalı konum kilidi. Yuvalar iki yaprak arasında sırayla dizilir, pim kopilyayla emniyete alınır; mandal açılmadan önce yükü taşır.' };
  return g;
}


/** CFRP facesheet: a 2x2 twill weave with the tow lines over it.
 *
 * The back of a solar wing is the largest single surface on a spacecraft of
 * this class - two wings at 5.11 x 1.70 m - and it was being drawn as one
 * flat grey fill, which is what made the whole vehicle read as cardboard from
 * the usual viewing angle. A weave reads as structure at a glance; the
 * diagonal is the part that makes carbon look like carbon rather than paint.
 */
export function cfrpTexture(THREE) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#4c515b'; g.fillRect(0, 0, 256, 256);
  const s = 16;
  for (let y = 0; y < 256; y += s) {
    for (let x = 0; x < 256; x += s) {
      /* 2x2 twill: two over, two under, stepped one each row. */
      const ust = ((x / s + y / s) % 4) < 2;
      g.fillStyle = ust ? 'rgba(255,255,255,.085)' : 'rgba(0,0,0,.12)';
      g.fillRect(x, y, s, s);
    }
  }
  g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = 1;
  for (let i = 0; i <= 256; i += s) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke();
    g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}


/**
 * Bir basınçlı kabın SEHPASI: kuşak halkası, çatal payandalar (uçlarında
 * çatal mafsal), guseler, gergi çubuklu çapraz bağ ve ankrajlı pabuçlar.
 *
 * Gerçek sehpa kabı EKVATORUNDAN kavrar: yük oradan geçer, çünkü kap
 * genleşip büzüldükçe merkez sabit kalır ve alt kapak serbest kalmalıdır.
 * Payandalar çatal (A) düzenindedir; tek payanda yanal yükte devrilir.
 * Kuşak artık dikdörtgen kesitli bir bilezik (eskisi boru gibi görünen torustu),
 * çapraz bağ zikzak çizgi değil, ortasında germe somunu olan çubuk.
 *
 * @param R    kabın yarıçapı
 * @param ykZ  kuşak halkasının yüksekliği (kabın ekvatoru, taban düzleminden)
 * @param opts n (bacak), disR (pabuç yarıçapı), acikAci (çatal açıklığı), capraz
 */
export function tankSehpasi(THREE, kit, R, ykZ, opts = {}) {
  const { n = 4, disR = R * 1.34, acikAci = 13 * Math.PI / 180, capraz = true } = opts;
  const g = new THREE.Group();
  const boru = R * 0.045;

  /* Kuşak: dikdörtgen kesitli bilezik, kabın ekvatoruna oturur. */
  const kusak = new THREE.Mesh(halkaGeo(THREE, R * 1.0, R * 1.0 + boru * 1.1, boru * 2.2, 64), kit.aluDark);
  kusak.position.z = ykZ - boru * 1.1;
  g.add(kusak);
  const kusakFl = new THREE.Mesh(halkaGeo(THREE, R * 1.0, R * 1.0 + boru * 2.0, boru * 0.45, 64), kit.alu);
  kusakFl.position.z = ykZ - boru * 1.1;
  g.add(kusakFl);

  const ayakNoktalari = [];
  for (let i = 0; i < n; i++) {
    const a = i * TAU / n + Math.PI / n;
    const pabucKon = new THREE.Vector3(Math.cos(a) * disR, Math.sin(a) * disR, 0);
    ayakNoktalari.push(pabucKon);
    for (const yan of [-1, 1]) {
      const b = a + yan * acikAci;
      const ust = new THREE.Vector3(Math.cos(b) * (R + boru * 1.6), Math.sin(b) * (R + boru * 1.6), ykZ - boru * 1.4);
      const alt = pabucKon.clone().setZ(boru * 2.4);
      /* payanda: boru + iki uçta çatal mafsal (clevis) */
      const yon = ust.clone().sub(alt).normalize();
      g.add(cubuk(THREE, alt.clone().addScaledVector(yon, boru * 1.6), ust.clone().addScaledVector(yon, -boru * 1.6), boru, kit.metal, 14));
      for (const [uc, k] of [[ust, -1], [alt, 1]]) {
        const cat = cubuk(THREE, uc.clone().addScaledVector(yon, k * boru * 1.8), uc, boru * 0.75, kit.koyuMetal, 10);
        g.add(cat);
        const pim = new THREE.Mesh(cylGeoZ(boru * 0.32, boru * 0.32, boru * 2.2, 10), kit.metal);
        pim.position.copy(uc);
        pim.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(-Math.sin(b), Math.cos(b), 0));
        g.add(pim);
      }
      /* kulak: kuşaktan sarkan çift plaka (pim buradan geçer) */
      for (const e of [-1, 1]) {
        const kl = new THREE.Mesh(pahliKutuGeo(boru * 2.4, boru * 0.35, boru * 3.0, boru * 0.1), kit.alu);
        kl.position.copy(ust).add(new THREE.Vector3(-Math.sin(b), Math.cos(b), 0).multiplyScalar(e * boru * 0.9));
        kl.position.z = ykZ - boru * 1.8;
        kl.rotation.z = b;
        g.add(kl);
      }
    }
    /* Pabuç: plaka, yükseltilmiş göbek, çatal kulak ve dört ankraj cıvatası. */
    const pabuc = new THREE.Mesh(pahliKutuGeo(R * 0.3, R * 0.3, boru * 0.9, boru * 0.15), kit.aluDark);
    pabuc.position.copy(pabucKon).setZ(boru * 0.45);
    pabuc.rotation.z = a;
    g.add(pabuc);
    const gobek = new THREE.Mesh(pahliKutuGeo(R * 0.12, R * 0.08, boru * 2.0, boru * 0.15), kit.metal);
    gobek.position.copy(pabucKon).setZ(boru * 0.9 + boru);
    gobek.rotation.z = a;
    g.add(gobek);
    for (let j = 0; j < 4; j++) {
      const c = j * TAU / 4 + Math.PI / 4;
      const civ = civataBasi(THREE, kit, R * 0.022);
      civ.position.set(pabucKon.x + Math.cos(c + a) * R * 0.1, pabucKon.y + Math.sin(c + a) * R * 0.1, boru * 0.9);
      g.add(civ);
    }
  }

  /* Çapraz bağ: gergi çubuğu + ortada germe somunu. Olmadan çerçeve yanal
     yükte paralelkenar olur. */
  if (capraz) {
    for (let i = 0; i < n; i++) {
      const a = ayakNoktalari[i], b = ayakNoktalari[(i + 1) % n];
      const ust = a.clone().lerp(b, 0.5).setZ(ykZ * 0.62);
      for (const uc of [a, b]) {
        const alt = uc.clone().setZ(boru * 2.6);
        g.add(cubuk(THREE, alt, ust, boru * 0.26, kit.aluDark, 8));
        const orta = alt.clone().lerp(ust, 0.5), yon = ust.clone().sub(alt).normalize();
        g.add(cubuk(THREE, orta.clone().addScaledVector(yon, -boru * 1.4), orta.clone().addScaledVector(yon, boru * 1.4), boru * 0.55, kit.koyuMetal, 6));
      }
      const plk = new THREE.Mesh(kureGeoZ(boru * 0.7, 10, 8), kit.metal);
      plk.position.copy(ust);
      g.add(plk);
    }
  }

  g.userData.notes = { regime: 'yapı',
    why: 'Yük kabın ekvatorundan geçer: kap soğuyup büzüldükçe merkezi sabit kalır, alt kapağı serbest kalmalıdır. Payandalar çatal, uçları pimli mafsaldır; çapraz bağ germe somunuyla ayarlanır, tek payanda yanal yükte devrilir.' };
  return g;
}


/**
 * Taşıyıcı KOLON: kare taban plakası (ankraj saplaması + somun), kaynaklı
 * üçgen guseler, boru gövde, kaynak bileziği ve cıvata delikli başlık plakası.
 *
 * @param boy  taban düzleminden başlık üstüne
 * @param kal  gövde yarıçapı
 */
export function tasiyiciKolon(THREE, kit, boy, kal, opts = {}) {
  const { guse = 4, civata = 4, baslik = true } = opts;
  const g = new THREE.Group();
  const tb = Math.max(boy * 0.03, kal * 0.3), ta = kal * 2.9;

  /* Taban plakası: kare, pahlı; yükü zemine yayar. */
  const taban = new THREE.Mesh(pahliKutuGeo(ta * 2, ta * 2, tb, tb * 0.15), kit.aluDark);
  taban.position.z = tb / 2;
  g.add(taban);
  /* ankraj saplamaları: rondela + kilitli somun, köşelerde */
  for (let i = 0; i < civata; i++) {
    const a = i * TAU / civata + Math.PI / civata;
    const s = kilitliSomun(THREE, kit, kal * 0.28);
    s.position.set(Math.cos(a) * ta * 1.15, Math.sin(a) * ta * 1.15, tb);
    g.add(s);
  }
  /* Gövde: boru (et kalınlığı uçlarda görünür) */
  const hG = boy - tb - (baslik ? tb : 0);
  const govde = new THREE.Mesh(halkaGeo(THREE, kal * 0.86, kal, hG, 28), kit.metal);
  govde.position.z = tb;
  g.add(govde);
  /* kaynak bileziği: gövdenin plakaya kaynaklandığı dikiş */
  const kaynak = new THREE.Mesh(new THREE.TorusGeometry(kal, kal * 0.07, 6, 32), kit.koyuMetal);
  kaynak.position.z = tb + kal * 0.02;
  g.add(kaynak);
  /* Guse: üçgen plaka (ExtrudeGeometry), gövdeden plakanın kenarına */
  const gy = Math.min(boy * 0.22, kal * 3.2), gx = ta - kal;
  const sekil = new THREE.Shape(_V2(THREE, [[0, 0], [gx, 0], [gx, tb * 0.8], [gx * 0.15, gy], [0, gy]]));
  const gGeo = new THREE.ExtrudeGeometry(sekil, { depth: kal * 0.14, bevelEnabled: false });
  gGeo.translate(0, 0, -kal * 0.07);
  for (let i = 0; i < guse; i++) {
    const a = i * TAU / guse;
    const gs = new THREE.Mesh(gGeo, kit.alu);
    /* şekil-x → radyal, şekil-y → +Z, kalınlık → teğet (det = +1) */
    gs.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(
      new THREE.Vector3(Math.cos(a), Math.sin(a), 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(Math.sin(a), -Math.cos(a), 0)));
    gs.position.set(Math.cos(a) * kal * 0.98, Math.sin(a) * kal * 0.98, tb);
    g.add(gs);
  }
  /* Başlık: taşınan şeyin oturduğu plaka + bileziği + dört cıvata */
  if (baslik) {
    const bs = new THREE.Mesh(pahliKutuGeo(kal * 3.6, kal * 3.6, tb, tb * 0.15), kit.aluDark);
    bs.position.z = boy - tb / 2;
    g.add(bs);
    const bk = new THREE.Mesh(new THREE.TorusGeometry(kal, kal * 0.07, 6, 32), kit.koyuMetal);
    bk.position.z = boy - tb - kal * 0.02;
    g.add(bk);
    for (let i = 0; i < 4; i++) {
      const a = i * TAU / 4 + Math.PI / 4;
      const v = civataBasi(THREE, kit, kal * 0.22);
      v.position.set(Math.cos(a) * kal * 1.75, Math.sin(a) * kal * 1.75, boy);
      g.add(v);
    }
  }
  g.userData.notes = { regime: 'yapı',
    why: 'Taban plakası yükü zemine yayar ve ankraj saplamalarıyla tutulur, guseler eğilmeyi tabana aktarır; boru gövde aynı ağırlıkta dolu çubuktan rijittir. Başlık plakası taşınan yapının cıvatalandığı yüzeydir.' };
  return g;
}

/**
 * Küresel tank kelepçesi: ekvator halkası, dört iki ayaklı payanda, tepeden
 * geçen iki çapraz kuşak ve kuşakları halkaya geren cıvatalar.
 *
 * Köken tankın merkezi (r yarıçap); ayak plakaları z = −1,2r'de. Eski sürümde
 * kuşaklar ile alt bilezik birbirine dokunmuyordu — tank çizilmeyince parça
 * havada duran yaylara dönüşüyordu. Yük artık halkadan payandalara iner.
 * `tank: true` (katalog) tankı yarı saydam bağlam olarak çizer.
 */
export function tankSaddle(THREE, M, r, { tank = false } = {}) {
  const g = new THREE.Group();
  const bant = r * 0.09, kal = r * 0.035;
  /* ekvator halkası: tanka kaynaklı montaj bileziği + çevre flanşı */
  const halka = new THREE.Mesh(halkaGeo(THREE, r * 1.0, r * 1.0 + kal, bant, 64), M.alu);
  halka.position.z = -bant / 2;
  const flans = new THREE.Mesh(halkaGeo(THREE, r * 1.0, r * 1.12, kal * 0.8, 64), M.aluDark);
  flans.position.z = -kal * 0.4;
  g.add(halka, flans);
  /* çapraz kuşaklar (keçe astarlı): iki yarım yay, tepeden kesişir */
  const yukari = new THREE.Vector3(0, 0, 1);
  for (let i = 0; i < 2; i++) {
    const kusak = new THREE.Mesh(new THREE.TorusGeometry(r * 1.012, r * 0.012, 6, 48, Math.PI), M.metal);
    kusak.rotation.x = Math.PI / 2;
    kusak.rotateOnWorldAxis(yukari, i * Math.PI / 2 + Math.PI / 4);
    kusak.scale.set(1, 1, 2.6);                              // yassı şerit: genişlik kalınlığın ~5 katı
    g.add(kusak);
    const astar = new THREE.Mesh(new THREE.TorusGeometry(r * 1.002, r * 0.006, 4, 48, Math.PI), M.conta);
    astar.rotation.x = Math.PI / 2;
    astar.rotateOnWorldAxis(yukari, i * Math.PI / 2 + Math.PI / 4);
    astar.scale.set(1, 1, 3.2);
    g.add(astar);
  }
  /* kuşak uçlarında gergi cıvatası: kuşak halkaya buradan bağlanır */
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2 + Math.PI / 4;
    const c = new THREE.Vector3(Math.cos(a) * r * 1.07, Math.sin(a) * r * 1.07, kal * 0.4);
    const blok = new THREE.Mesh(pahliKutuGeo(r * 0.07, r * 0.07, r * 0.05, r * 0.006), M.koyuMetal);
    blok.position.copy(c).setZ(kal * 0.4 + r * 0.025);
    blok.rotation.z = a;
    g.add(blok);
    const civ = new THREE.Mesh(cylGeoZ(r * 0.011, r * 0.011, r * 0.12, 10), M.metal);
    civ.position.copy(c).setZ(kal * 0.4 + r * 0.06);
    g.add(civ);
    const som = new THREE.Mesh(cylGeoZ(r * 0.02, r * 0.02, r * 0.016, 6), M.koyuMetal);
    som.position.copy(c).setZ(kal * 0.4 + r * 0.09);
    g.add(som);
  }
  /* iki ayaklı payandalar: halkadaki çatal kulaktan deck plakasına */
  const zAlt = -r * 1.2;
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2;
    const kulak = new THREE.Vector3(Math.cos(a) * r * 1.1, Math.sin(a) * r * 1.1, -kal * 0.4);
    const kb = new THREE.Mesh(pahliKutuGeo(r * 0.06, r * 0.08, r * 0.09, r * 0.006), M.aluDark);
    kb.position.copy(kulak).setZ(-r * 0.05);
    kb.rotation.z = a;
    g.add(kb);
    for (const yan of [-1, 1]) {
      const b = a + yan * 0.42;
      const ayak = new THREE.Vector3(Math.cos(b) * r * 0.86, Math.sin(b) * r * 0.86, zAlt + r * 0.06);
      g.add(cubuk(THREE, kulak.clone().setZ(-r * 0.09), ayak, r * 0.022, M.metal, 12));
      /* çubuk ucu (rod-end): küresel mafsal topuzu */
      const top = new THREE.Mesh(kureGeoZ(r * 0.03, 12, 8), M.koyuMetal);
      top.position.copy(ayak);
      g.add(top);
      /* ayak plakası + iki cıvata */
      const pl = new THREE.Mesh(pahliKutuGeo(r * 0.16, r * 0.11, r * 0.025, r * 0.006), M.aluDark);
      pl.position.set(ayak.x, ayak.y, zAlt + r * 0.0125);
      pl.rotation.z = b;
      g.add(pl);
      const ust = new THREE.Mesh(pahliKutuGeo(r * 0.05, r * 0.06, r * 0.05, r * 0.005), M.alu);
      ust.position.set(ayak.x, ayak.y, zAlt + r * 0.05);
      ust.rotation.z = b;
      g.add(ust);
      for (const e of [-1, 1]) {
        const v = civataBasi(THREE, M, r * 0.018);
        v.position.set(ayak.x + Math.cos(b) * e * r * 0.055, ayak.y + Math.sin(b) * e * r * 0.055, zAlt + r * 0.025);
        g.add(v);
      }
    }
  }
  if (tank) g.add(baglam(THREE, kureGeoZ(r * 0.998, 32, 16), { opaklik: 0.22 }));
  g.userData.notes = { why: 'Küresel tankı ekvatorundan taşır: kap basınçla genleşip soğuyunca büzülürken merkez sabit kalır. Çapraz kuşaklar tankı halkaya bastırır, iki ayaklı payandalar yükü panele indirir.' };
  return g;
}

/* ══ from the habitat kit ═════════════════════════════════════════ */

/* ── dokular ─────────────────────────────────────────────────────────── */

/** Uyarı/künye levhası: metin prosedürel çizilir, dosya çekilmez. */
export function levhaDokusu(THREE, satirlar, { zemin = '#d8d4cc', yazi = '#23262c', seritRenk = null } = {}) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 128;
  const g = c.getContext('2d');
  g.fillStyle = zemin; g.fillRect(0, 0, 256, 128);
  if (seritRenk) { g.fillStyle = seritRenk; g.fillRect(0, 0, 256, 16); g.fillRect(0, 112, 256, 16); }
  g.fillStyle = yazi;
  g.textAlign = 'center';
  const n = satirlar.length;
  satirlar.forEach((t, i) => {
    g.font = `${i === 0 ? 'bold ' : ''}${i === 0 ? 26 : 19}px "Segoe UI", sans-serif`;
    g.fillText(t, 128, 64 + (i - (n - 1) / 2) * 30 + 8);
  });
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/**
 * Regolit yüzey kabartması. Düz bir kutu yüzey gerçek toprağa benzemez;
 * bump haritası ışığı kırar ve yüzeyi taneli gösterir. Değer-gürültü
 * kullanılır: rastgele piksel çok keskin, iki ölçekli değer-gürültü
 * doğal taneyi verir.
 */
export function regolitKabartma(THREE, boyut = 256, seed = 11) {
  const c = document.createElement('canvas');
  c.width = c.height = boyut;
  const g = c.getContext('2d');
  const im = g.createImageData(boyut, boyut);
  let s = seed >>> 0;
  const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
  /* iki ölçek: kaba blok + ince tane */
  const kaba = 16, kabaN = new Float32Array(kaba * kaba);
  for (let i = 0; i < kabaN.length; i++) kabaN[i] = rnd();
  for (let y = 0; y < boyut; y++) {
    for (let x = 0; x < boyut; x++) {
      const gx = (x / boyut) * kaba, gy = (y / boyut) * kaba;
      const x0 = Math.floor(gx) % kaba, y0 = Math.floor(gy) % kaba;
      const x1 = (x0 + 1) % kaba, y1 = (y0 + 1) % kaba;
      const fx = gx - Math.floor(gx), fy = gy - Math.floor(gy);
      const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
      const a = kabaN[y0 * kaba + x0], b = kabaN[y0 * kaba + x1];
      const cc = kabaN[y1 * kaba + x0], d = kabaN[y1 * kaba + x1];
      const buyuk = (a + (b - a) * sx) + ((cc + (d - cc) * sx) - (a + (b - a) * sx)) * sy;
      const v = Math.round(255 * (0.55 * buyuk + 0.45 * rnd()));
      const i = (y * boyut + x) * 4;
      im.data[i] = im.data[i + 1] = im.data[i + 2] = v;
      im.data[i + 3] = 255;
    }
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/* ── parçalar ─────────────────────────────────────────────────────────
   Her işlev bir Group döndürür ve kendi orijininde oturur; çağıran yerine
   koyar. Ölçüler metre. */

/**
 * Tutunma korkuluğu (EVA el rayı): oval kesitli sarı bar (eldivenin kavradığı
 * yassı yüz), yuvarlak uç kapakları, taban plakalı ayaklar ve dört cıvata.
 * Bar ekseni yüzeyden 57 mm yukarıda: eldivenli el parmağını altından geçirebilsin.
 * Uzunluk +X, montaj yüzeyi z = 0 (habitat bu yerleşimle konumlar).
 */
export function korkuluk(THREE, M, uzunluk, { ayakSayisi = null } = {}) {
  const g = new THREE.Group();
  const ACIKLIK = 0.057, bw = 0.026, bh = 0.017, L = uzunluk;
  /* oval kesit: Y'de geniş, Z'de yassı; X boyunca çekilir */
  const kesit = yuvarlakDikdortgen(THREE, bw, bh, bh * 0.48);
  const barGeo = new THREE.ExtrudeGeometry(kesit, { depth: L - bh, bevelEnabled: false, curveSegments: 8 });
  barGeo.translate(0, 0, -(L - bh) / 2);
  barGeo.applyMatrix4(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0)));
  const bar = new THREE.Mesh(barGeo, M.korkuluk);
  bar.position.z = ACIKLIK;
  bar.castShadow = true;
  g.add(bar);
  for (const e of [-1, 1]) {
    const uc = new THREE.Mesh(kureGeoZ(bh * 0.5, 16, 10), M.korkuluk);
    uc.scale.set(1, bw / bh, 1);
    uc.position.set(e * (L - bh) / 2, 0, ACIKLIK);
    g.add(uc);
  }
  const n = ayakSayisi ?? Math.max(2, Math.round(L / 0.55));
  for (let i = 0; i < n; i++) {
    const t = n === 1 ? 0.5 : i / (n - 1), x = (t - 0.5) * (L - bh) * 0.9;
    /* ayak: konik dikme (barın altına kaynaklı) + taban plakası + 4 cıvata */
    const dik = new THREE.Mesh(cylGeoZ(0.0085, 0.012, ACIKLIK - bh / 2 - 0.004, 16), M.korkuluk);
    dik.position.set(x, 0, 0.004 + (ACIKLIK - bh / 2 - 0.004) / 2);
    const pl = new THREE.Mesh(pahliKutuGeo(0.05, 0.034, 0.004, 0.0008), M.korkuluk);
    pl.position.set(x, 0, 0.002);
    g.add(dik, pl);
    for (const [vx, vy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      const v = civataBasi(THREE, M, 0.0035, { mat: M.metal });
      v.position.set(x + vx * 0.018, vy * 0.011, 0.004);
      g.add(v);
    }
  }
  g.userData.notes = { regime: 'EVA', why: 'Oval el rayı, yüzeyden 57 mm açıklık: eldivenli el parmağını altından geçirebilsin. Sarı renk standarttır — el onu aramaz, bulur. Ayaklar dört cıvatayla bağlanır: tek cıvata dönmeye izin verir.' };
  return g;
}

/**
 * Basınç kapağı (giriş kapısı): kabuğa cıvatalı çerçeve, contalı bombeli kapı,
 * yanda menteşe, çevrede sekiz kilit dili (bağlantı çubuklu), ortada dişli
 * kutusu ve el çarkı, gözetleme camı ve basınç eşitleme vanası.
 * Merkez kökende, dış yüz +Z (habitat kapağı kabuk normaline bu yerleşimle çevirir).
 */
export function kapak(THREE, M, r, { cark = true, pencere = true } = {}) {
  const g = new THREE.Group();
  /* çerçeve: kabuğa oturan flanş + iç kenar + cıvata çemberi */
  const cer = new THREE.Mesh(keskinLathe(THREE, [[r * 0.9, -r * 0.06], [r * 1.2, -r * 0.06], [r * 1.2, r * 0.02], [r * 1.02, r * 0.02], [r * 1.0, r * 0.08], [r * 0.9, r * 0.08], [r * 0.9, -r * 0.06]], 64), M.metal);
  g.add(cer);
  for (let i = 0; i < 24; i++) {
    const a = i * TAU / 24;
    const v = civataBasi(THREE, M, r * 0.025, { mat: M.koyuMetal });
    v.position.set(Math.cos(a) * r * 1.11, Math.sin(a) * r * 1.11, r * 0.02);
    g.add(v);
  }
  const conta = new THREE.Mesh(new THREE.TorusGeometry(r * 0.885, r * 0.02, 8, 64), M.conta);
  conta.position.z = r * 0.075;
  g.add(conta);
  /* kapı: bombeli disk (dış yüz hafif dışbükey) */
  const kapi = latheZ([new THREE.Vector2(0, r * 0.13), new THREE.Vector2(r * 0.45, r * 0.125), new THREE.Vector2(r * 0.78, r * 0.11), new THREE.Vector2(r * 0.88, r * 0.1), new THREE.Vector2(r * 0.88, r * 0.07), new THREE.Vector2(0, r * 0.07)].reverse(), 64, M.koyuMetal);
  kapi.castShadow = true;
  g.add(kapi);
  /* menteşe (−X): iki kulak çerçevede, bir kulak kapıda, pim */
  for (const y of [-1, 0, 1]) {
    const k = new THREE.Mesh(pahliKutuGeo(r * 0.14, r * 0.12, r * 0.12, r * 0.01), y ? M.metal : M.koyuMetal);
    k.position.set(-r * 0.98, y * r * 0.13, r * 0.11);
    g.add(k);
  }
  const pim = new THREE.Mesh(cylGeoY(r * 0.025, r * 0.025, r * 0.46, 12), M.metal);
  pim.position.set(-r * 1.02, 0, r * 0.13);
  g.add(pim);
  /* kilit dilleri: kapı kenarında, çerçevenin altına kayar; merkeze bağlantı çubukları */
  for (let i = 0; i < 8; i++) {
    const a = i * TAU / 8 + TAU / 16;
    const dil = new THREE.Mesh(pahliKutuGeo(r * 0.16, r * 0.08, r * 0.05, r * 0.008), M.metal);
    dil.position.set(Math.cos(a) * r * 0.86, Math.sin(a) * r * 0.86, r * 0.1);
    dil.rotation.z = a;
    g.add(dil);
    g.add(cubuk(THREE, new THREE.Vector3(Math.cos(a) * r * 0.2, Math.sin(a) * r * 0.2, r * 0.138), new THREE.Vector3(Math.cos(a) * r * 0.78, Math.sin(a) * r * 0.78, r * 0.12), r * 0.012, M.aluDark, 8));
  }
  /* dişli kutusu + el çarkı (sarı, eldivenle çevrilir) */
  const dk = new THREE.Mesh(cylGeoZ(r * 0.17, r * 0.19, r * 0.08, 32), M.aluDark);
  dk.position.z = r * 0.16;
  g.add(dk);
  if (cark) {
    const c = new THREE.Mesh(new THREE.TorusGeometry(r * 0.4, r * 0.032, 10, 48), M.korkuluk);
    c.position.z = r * 0.21;
    g.add(c);
    for (let i = 0; i < 3; i++) {
      const a = i * TAU / 3 + Math.PI / 6;
      g.add(cubuk(THREE, new THREE.Vector3(Math.cos(a) * r * 0.12, Math.sin(a) * r * 0.12, r * 0.2), new THREE.Vector3(Math.cos(a) * r * 0.39, Math.sin(a) * r * 0.39, r * 0.21), r * 0.022, M.korkuluk, 10));
    }
    const top = new THREE.Mesh(cylGeoZ(r * 0.13, r * 0.13, r * 0.05, 24), M.korkuluk);
    top.position.z = r * 0.2;
    /* çevirme kolu: çarkın üstünde dik tutamak */
    const kolT = new THREE.Mesh(cylGeoZ(r * 0.025, r * 0.025, r * 0.05, 12), M.korkuluk);
    kolT.position.set(r * 0.4, 0, r * 0.25);
    g.add(top, kolT);
  }
  if (pencere) {
    const pr = new THREE.Mesh(halkaGeo(THREE, r * 0.09, r * 0.13, r * 0.03, 32), M.metal);
    pr.position.set(0, r * 0.55, r * 0.11);
    const cm = new THREE.Mesh(cylGeoZ(r * 0.09, r * 0.09, r * 0.01, 32), M.cam);
    cm.position.set(0, r * 0.55, r * 0.12);
    g.add(pr, cm);
  }
  /* basınç eşitleme vanası: küçük gövde + kol (açmadan önce basınç dengelenir) */
  const ev = new THREE.Mesh(cylGeoZ(r * 0.05, r * 0.05, r * 0.06, 16), M.metal);
  ev.position.set(r * 0.5, -r * 0.45, r * 0.13);
  const evKol = new THREE.Mesh(pahliKutuGeo(r * 0.14, r * 0.025, r * 0.015, r * 0.004), M.ikaz);
  evKol.position.set(r * 0.55, -r * 0.45, r * 0.165);
  g.add(ev, evKol);
  g.userData.notes = { regime: 'basınçlı', why: 'Kapak İÇE açılır: basınç onu contaya bastırır. Dışa açsaydı Ø0,8 m\'de 51 kN onu koparırdı. Kilit dilleri el çarkıyla birlikte çekilir; açmadan önce eşitleme vanası iki taraftaki basıncı dengeler.' };
  return g;
}

/**
 * Pencere: kabuğa cıvatalı kademeli çerçeve, çift basınç camı ve dıştaki
 * çizilme camı (aralarında contalar), çerçevenin yanında ray üstünde sürgülü
 * koruma kapağı (açık konumda, tutamaklı). Merkez kökende, dış yüz +Z.
 */
export function pencere(THREE, M, r) {
  const g = new THREE.Group();
  /* kademeli çerçeve: dış flanş → iç bilezik → cam yuvası */
  const cer = new THREE.Mesh(keskinLathe(THREE, [[r * 0.84, -r * 0.08], [r * 1.32, -r * 0.08], [r * 1.32, r * 0.02], [r * 1.05, r * 0.02], [r * 1.0, r * 0.12], [r * 0.9, r * 0.12], [r * 0.86, r * 0.06], [r * 0.84, r * 0.06], [r * 0.84, -r * 0.08]], 64), M.metal);
  g.add(cer);
  for (let i = 0; i < 16; i++) {
    const a = i * TAU / 16;
    const v = civataBasi(THREE, M, r * 0.035, { mat: M.koyuMetal });
    v.position.set(Math.cos(a) * r * 1.19, Math.sin(a) * r * 1.19, r * 0.02);
    g.add(v);
  }
  /* camlar: dış (çizilme), iki basınç camı; her birinin kenarında conta */
  const cm = new THREE.MeshStandardMaterial({ color: 0x9cc3d8, roughness: .04, metalness: 0, transparent: true, opacity: .28, depthWrite: false });
  for (const [z, k] of [[r * 0.055, 1], [-r * 0.0, 0.98], [-r * 0.06, 0.96]]) {
    const c = new THREE.Mesh(cylGeoZ(r * 0.86 * k, r * 0.86 * k, r * 0.025, 48), cm);
    c.position.z = z;
    const ct = new THREE.Mesh(new THREE.TorusGeometry(r * 0.86 * k, r * 0.012, 6, 48), M.conta);
    ct.position.z = z;
    g.add(c, ct);
  }
  /* iç karanlık: camın arkasındaki kabin (pencereden bakınca derinlik okunur) */
  const ic = new THREE.Mesh(cylGeoZ(r * 0.84, r * 0.84, r * 0.02, 48), new THREE.MeshStandardMaterial({ color: 0x0b0d12, roughness: .9 }));
  ic.position.z = -r * 0.1;
  g.add(ic);
  /* sürgülü kapak: çerçevenin +X yanında iki ray, üstünde açık konumda plaka + tutamak */
  for (const y of [-1, 1]) {
    const ray = new THREE.Mesh(pahliKutuGeo(r * 2.4, r * 0.06, r * 0.05, r * 0.01), M.aluDark);
    ray.position.set(r * 1.6, y * r * 0.95, r * 0.045);
    g.add(ray);
  }
  const plaka = new THREE.Mesh(cekGeo(THREE, yuvarlakDikdortgen(THREE, r * 1.9, r * 1.95, r * 0.25), r * 0.04, r * 0.008), M.metal);
  plaka.position.set(r * 2.05, 0, r * 0.07);
  const kol = new THREE.Mesh(cylGeoY(r * 0.04, r * 0.04, r * 0.5, 10), M.korkuluk);
  kol.position.set(r * 1.25, 0, r * 0.17);
  g.add(plaka, kol);
  for (const y of [-1, 1]) {
    const ay = new THREE.Mesh(cylGeoZ(r * 0.035, r * 0.035, r * 0.06, 10), M.korkuluk);
    ay.position.set(r * 1.25, y * r * 0.22, r * 0.13);
    g.add(ay);
  }
  g.userData.notes = { regime: 'basınçlı', why: 'Üç cam: iki basınç camı yedekli, dıştaki çizilme kurbanıdır. Sürgülü kapak mikrometeorit ve güneşe karşı kapanır; menteşeli kapak açıkken toz tutar ve EVA yolunu keserdi.' };
  return g;
}

/**
 * Konnektör paneli: perdeye vidalı panel, farklı çapta ve anahtarlı MIL-DTL-38999
 * yuvalar (kullanılmayanlar iple bağlı toz kapaklı), her yuvanın altında J
 * numaralı etiket, topraklama saplaması ve alt kenarda ayak koruma çubuğu.
 * Merkez kökende (panel kalınlığı ±0,0175), yuvalar +Z yüzünde — habitat bu yerleşimle konumlar.
 */
export function konnektorPaneli(THREE, M, w = 0.42, h = 0.3) {
  const g = new THREE.Group();
  const t = 0.035, zf = t / 2;
  const taban = new THREE.Mesh(pahliKutuGeo(w, h, t, 0.003), M.koyuMetal);
  g.add(taban);
  /* panel çevre vidaları */
  const nv = 5;
  for (let i = 0; i < nv; i++) for (const e of [-1, 1]) {
    const v1 = civataBasi(THREE, M, 0.005, { rondela: false, mat: M.metal });
    v1.position.set((i / (nv - 1) - 0.5) * w * 0.9, e * h * 0.45, zf);
    g.add(v1);
  }
  const capi = [0.042, 0.034, 0.034, 0.026, 0.026, 0.026];
  const kapakli = [false, false, true, false, true, false];
  capi.forEach((r, i) => {
    const cx = (-0.5 + ((i % 3) + 0.5) / 3) * w * 0.84;
    const cy = (i < 3 ? 0.17 : -0.17) * h;
    /* flanşlar hizalı; ana anahtarın açısı yuvadan yuvaya farklı: yanlış fiş girmez */
    const k = yuvaKonnektor(THREE, M, r, { kapak: kapakli[i], iyne: i < 3 ? 9 : 5, anahtarAci: Math.PI / 2 + i * 0.6 });
    k.position.set(cx, cy, zf);
    g.add(k);
    const etk = new THREE.Mesh(new THREE.BoxGeometry(r * 1.6, 0.012, 0.0008), M.white);
    etk.position.set(cx, cy - r * 1.55, zf + 0.0004);
    g.add(etk);
    const no = new THREE.Mesh(new THREE.BoxGeometry(r * 0.5, 0.005, 0.0009), M.black);
    no.position.set(cx - r * 0.35, cy - r * 1.55, zf + 0.0006);
    g.add(no);
  });
  /* topraklama saplaması: saplama + somun + pabuç */
  const sap = new THREE.Mesh(cylGeoZ(0.004, 0.004, 0.025, 12), M.metal);
  sap.position.set(w * 0.44, 0, zf + 0.0125);
  const som = new THREE.Mesh(cylGeoZ(0.0075, 0.0075, 0.006, 6), M.koyuMetal);
  som.position.set(w * 0.44, 0, zf + 0.012);
  const isa = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.016, 0.0008), M.korkuluk);
  isa.position.set(w * 0.44, -0.02, zf + 0.0004);
  g.add(sap, som, isa);
  /* ayak koruma çubuğu: iki dikmeli boru, alt kenarın önünde */
  const zc = zf + 0.05;
  g.add(cubuk(THREE, new THREE.Vector3(-w * 0.48, -h * 0.52, zc), new THREE.Vector3(w * 0.48, -h * 0.52, zc), 0.008, M.korkuluk, 16));
  for (const e of [-1, 1]) {
    g.add(cubuk(THREE, new THREE.Vector3(e * w * 0.46, -h * 0.47, zf), new THREE.Vector3(e * w * 0.46, -h * 0.52, zc), 0.007, M.korkuluk, 12));
    const ay = new THREE.Mesh(pahliKutuGeo(0.03, 0.03, 0.005, 0.001), M.korkuluk);
    ay.position.set(e * w * 0.46, -h * 0.47, zf + 0.0025);
    g.add(ay);
  }
  g.userData.notes = { regime: 'arayüz', why: 'Konnektörler farklı çapta ve farklı anahtar açısında: yanlış hat yanlış yuvaya FİZİKSEL olarak girmez. Kullanılmayan yuvalar kapaklıdır, koruma çubuğu eldivenli ayağı fişlerden uzak tutar.' };
  return g;
}

/**
 * Kablo tavası (merdiven tipi): iki C-kanal yan ray, aralıklı basamaklar,
 * basamaklara bağlı kablolar ve bağ kayışları. Uzunluk +X, taban z ≈ 0.
 */
export function kabloTavasi(THREE, M, uzunluk, { kablo = 3 } = {}) {
  const g = new THREE.Group();
  const L = uzunluk, w = 0.13, hy = 0.05, ty = 0.003;
  /* yan ray: C kesit (y, z düzleminde) X boyunca */
  const cK = new THREE.Shape(_V2(THREE, [[0, 0], [0.014, 0], [0.014, ty], [ty, ty], [ty, hy - ty], [0.014, hy - ty], [0.014, hy], [0, hy]]));
  for (const s of [-1, 1]) {
    const geo = new THREE.ExtrudeGeometry(cK, { depth: L, bevelEnabled: false });
    geo.translate(0, 0, -L / 2);
    geo.applyMatrix4(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, -s, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-s, 0, 0)));   // det = +1 (iki yanda da)
    const ray = new THREE.Mesh(geo, M.metal);
    ray.position.set(0, s * w / 2, -0.006);
    g.add(ray);
  }
  const nb = Math.max(2, Math.round(L / 0.15));
  for (let i = 0; i < nb; i++) {
    const x = (i / (nb - 1) - 0.5) * L * 0.96;
    const bas = new THREE.Mesh(pahliKutuGeo(0.024, w - 0.004, 0.008, 0.001), M.alu);
    bas.position.set(x, 0, -0.002);
    g.add(bas);
  }
  const yarR = [];
  for (let i = 0; i < kablo; i++) {
    const r = 0.012 - i * 0.002, y = (i - (kablo - 1) / 2) * 0.034;
    yarR.push([r, y]);
    const k = new THREE.Mesh(cylGeoX(r, r, L * 0.995, 16), M.kablo);
    k.position.set(0, y, 0.002 + r);
    g.add(k);
  }
  /* bağ kayışları: her ikinci basamakta kabloları basamağa bağlar */
  for (let i = 0; i < nb; i += 2) {
    const x = (i / (nb - 1) - 0.5) * L * 0.96;
    for (const [r, y] of yarR) {
      const bag = new THREE.Mesh(new THREE.TorusGeometry(r * 1.06, 0.0012, 4, 16), M.black);
      bag.position.set(x + 0.01, y, 0.002 + r);
      bag.rotation.y = Math.PI / 2;
      g.add(bag);
    }
  }
  g.userData.notes = { regime: 'kablaj', why: 'Tava kabloyu tozdan, ayaktan ve ısıl daralmadan korur; merdiven basamakları kabloyu havalandırır ve bağlama noktası verir, basamaklar arasında sarkma payı kalır.' };
  return g;
}

/**
 * Tanıtım levhası: pahlı alüminyum plaka, ön yüzde baskı (metin dokusu, 0–1
 * UV'li ayrı yüz), köşelerde dört kör perçin. Merkez kökende, yazı +Z yüzünde.
 * Eski sürümde doku, metre cinsinden UV'li pahlı kutuya giydiriliyordu: 0,3 m'lik
 * levha dokunun yazısız bir köşesini gösteriyor, yazı hiç görünmüyordu.
 */
export function levha(THREE, M, satirlar, { w = 0.3, h = 0.15, seritRenk = null, zemin, yazi } = {}) {
  const g = new THREE.Group();
  const t = levhaDokusu(THREE, satirlar, { seritRenk, zemin, yazi });
  const kal = 0.004;
  const plaka = new THREE.Mesh(pahliKutuGeo(w, h, kal, Math.min(0.001, kal * 0.3)), M.aluDark);
  g.add(plaka);
  const yuz = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.94, h * 0.9), new THREE.MeshStandardMaterial({ map: t, roughness: .7, metalness: .05 }));
  yuz.position.z = kal / 2 + 0.0002;
  g.add(yuz);
  const per = paylas(`levPer:${w}`, () => kureGeoZ(Math.min(w, h) * 0.022, 12, 6, 0, TAU, 0, Math.PI / 2));
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const p = new THREE.Mesh(per, M.metal);
    p.position.set(x * (w / 2 - Math.min(w, h) * 0.06), y * (h / 2 - Math.min(w, h) * 0.06), kal / 2 + 0.0003);
    g.add(p);
  }
  g.userData.notes = { regime: 'işletme', why: 'Levha bir süs değil: bakımcı hangi hattın ne taşıdığını gövdenin üstünden okur. Perçinle tutturulur — yapıştırıcı vakumda gaz salar ve ısıl döngüde bırakır.' };
  return g;
}

/**
 * Merdiven (EVA): kutu profil dikmeler, kaymaz oluklu basamaklar (0,30 m adım),
 * dikmelerin tepesinde tutunma kemerleri, alt ve üstte duvara cıvatalı L
 * braketler (+Y yönünde duvara). Taban z = 0, yükseklik +Z, genişlik X.
 */
export function merdiven(THREE, M, yukseklik, { genislik = 0.46 } = {}) {
  const g = new THREE.Group();
  const H = yukseklik, W = genislik, a = 0.032;
  for (const s of [-1, 1]) {
    const dikme = new THREE.Mesh(pahliKutuGeo(a, a * 0.7, H, 0.003), M.korkuluk);
    dikme.position.set(s * W / 2, 0, H / 2);
    dikme.castShadow = true;
    g.add(dikme);
    /* tepe kemeri: dikmeden yukarı ve dışa kıvrılan tutunma borusu */
    const kemer = new THREE.CatmullRomCurve3([new THREE.Vector3(s * W / 2, 0, H - 0.01), new THREE.Vector3(s * W / 2, -0.02, H + 0.06), new THREE.Vector3(s * W / 2, 0.02, H + 0.1)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(kemer, 20, 0.013, 12, false), M.korkuluk));
    /* duvar braketleri: alt ve üstte, +Y'ye uzanan L + 2 cıvata */
    for (const z of [0.12, H - 0.12]) {
      const br = new THREE.Mesh(pahliKutuGeo(a * 1.2, 0.06, 0.03, 0.002), M.aluDark);
      br.position.set(s * W / 2, 0.035, z);
      const ay = new THREE.Mesh(pahliKutuGeo(a * 2.2, 0.006, 0.05, 0.001), M.aluDark);
      ay.position.set(s * W / 2, 0.065, z);
      g.add(br, ay);
      for (const ez of [-1, 1]) {
        const v = civataBasi(THREE, M, 0.006);
        v.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, -1, 0));
        v.position.set(s * W / 2, 0.062, z + ez * 0.015);
        g.add(v);
      }
    }
  }
  const n = Math.max(2, Math.round(H / 0.3));
  for (let i = 0; i < n; i++) {
    const z = (i + 0.5) * (H / n);
    const bas = new THREE.Mesh(pahliKutuGeo(W, 0.04, 0.022, 0.003), M.korkuluk);
    bas.position.set(0, 0, z);
    bas.castShadow = true;
    g.add(bas);
    /* kaymaz oluklar: basamak üstünde koyu çizgiler */
    for (let k = 0; k < 4; k++) {
      const o = new THREE.Mesh(paylas('merOluk', () => new THREE.BoxGeometry(1, 0.0025, 0.0012)), M.koyuMetal);
      o.scale.x = W * 0.92;
      o.position.set(0, -0.013 + k * 0.0087, z + 0.011);
      g.add(o);
    }
  }
  g.userData.notes = { regime: 'EVA', why: 'Basamak aralığı 0,30 m: basınçlı giyside diz açısı sınırlı, Dünya merdiveni tırmanılamaz. Basamaklar oluklu, tepede kemerler var: eşikten geçerken iki el de tutunur.' };
  return g;
}

/**
 * İniş ayağı pabucu: kenarı kalkık tabak (alt yüzü düz, yükü yayar), üstünde
 * ezilir petek bilezik, küresel mafsal yuvası ve topu, mafsaldan çıkan payanda
 * ucu. Taban z = 0. `regolitMat` verilirse çevresinde çöken regolit halkası.
 */
export function ayakPabucu(THREE, M, r = 0.3, { regolitMat = null } = {}) {
  const g = new THREE.Group();
  /* tabak: düz taban, kıvrık kenar (sürtünmeyle kaymasın, toprağa gömülürken kenar keser) */
  const tabak = latheZ([new THREE.Vector2(0, 0), new THREE.Vector2(r * 0.86, 0), new THREE.Vector2(r * 0.97, r * 0.04), new THREE.Vector2(r, r * 0.1), new THREE.Vector2(r * 0.94, r * 0.11), new THREE.Vector2(r * 0.86, r * 0.07), new THREE.Vector2(r * 0.4, r * 0.12), new THREE.Vector2(r * 0.2, r * 0.14), new THREE.Vector2(0, r * 0.14)], 48, M.metal);
  tabak.castShadow = true;
  g.add(tabak);
  /* ezilir petek bilezik: iniş darbesini emen kısım (kademeli, koyu) */
  const pet = new THREE.Mesh(cylGeoZ(r * 0.24, r * 0.28, r * 0.12, 32), M.aluDark);
  pet.position.z = r * 0.2;
  g.add(pet);
  for (let i = 0; i < 3; i++) {
    const b = new THREE.Mesh(new THREE.TorusGeometry(r * (0.27 - i * 0.012), r * 0.008, 6, 32), M.koyuMetal);
    b.position.z = r * (0.16 + i * 0.04);
    g.add(b);
  }
  /* küresel mafsal: yuva (kap) + top + payanda ucu (hafif eğik, ayağın açısı) */
  const yuva = latheZ(Array.from({ length: 9 }, (_, i) => { const a = (i / 8) * Math.PI / 2; return new THREE.Vector2(r * 0.17 * Math.cos(a) + 0.0001, r * 0.26 + r * 0.17 * Math.sin(a) * 0.6); }), 32, M.koyuMetal);
  const top = new THREE.Mesh(kureGeoZ(r * 0.12, 24, 16), M.metal);
  top.position.z = r * 0.36;
  g.add(yuva, top);
  const payanda = cubuk(THREE, new THREE.Vector3(0, 0, r * 0.4), new THREE.Vector3(r * 0.22, 0, r * 0.95), r * 0.075, M.alu, 20);
  const bilezik = cubuk(THREE, new THREE.Vector3(r * 0.03, 0, r * 0.46), new THREE.Vector3(r * 0.07, 0, r * 0.56), r * 0.095, M.koyuMetal, 20);
  g.add(payanda, bilezik);
  if (regolitMat) {
    const halka = new THREE.Mesh(new THREE.TorusGeometry(r * 1.12, r * 0.13, 8, 32), regolitMat);
    halka.position.z = r * 0.02;
    halka.scale.z = 0.35;
    halka.receiveShadow = true;
    g.add(halka);
  }
  g.userData.notes = { regime: 'yapı', why: 'Tabak yükü yayar ve kenarı toprağı keser, petek bilezik iniş darbesini ezilerek emer, küresel mafsal zemin eğimini yutar; etrafındaki halka çöken regolittir.' };
  return g;
}

/**
 * İşaret feneri: taban flanşı (4 cıvata), soğutma kanatçıklı gövde, Fresnel
 * halkalı ışıyan kubbe ve koruma kafesi. Gövde merkezi kökende (habitat
 * bu yerleşimle konumlar), ışık +Z.
 */
export function fener(THREE, M, { renk = 0xffc65a } = {}) {
  const g = new THREE.Group();
  const fl = new THREE.Mesh(halkaGeo(THREE, 0, 0.05, 0.006, 32), M.aluDark);
  fl.position.z = -0.035;
  g.add(fl);
  for (let i = 0; i < 4; i++) {
    const a = i * TAU / 4 + Math.PI / 4;
    const v = civataBasi(THREE, M, 0.004);
    v.position.set(Math.cos(a) * 0.042, Math.sin(a) * 0.042, -0.029);
    g.add(v);
  }
  const govde = new THREE.Mesh(cylGeoZ(0.032, 0.036, 0.055, 32), M.koyuMetal);
  govde.position.z = -0.0015;
  g.add(govde);
  /* kanatçıklar: LED sürücüsünün ısısını atar */
  for (let i = 0; i < 12; i++) {
    const a = i * TAU / 12;
    const k = new THREE.Mesh(paylas('fenerKanat', () => new THREE.BoxGeometry(0.008, 0.0015, 0.045)), M.aluDark);
    k.position.set(Math.cos(a) * 0.038, Math.sin(a) * 0.038, -0.003);
    k.rotation.z = a;
    g.add(k);
  }
  const bilezik = new THREE.Mesh(halkaGeo(THREE, 0.028, 0.037, 0.006, 32), M.metal);
  bilezik.position.z = 0.026;
  g.add(bilezik);
  /* kubbe: ışıyan yarım küre + Fresnel halkaları (ışığı yatay düzleme toplar) */
  const isik = new THREE.MeshStandardMaterial({ color: renk, emissive: renk, emissiveIntensity: 1.4, roughness: .25, transparent: true, opacity: .92 });
  const kubbe = new THREE.Mesh(kureGeoZ(0.03, 32, 16, 0, TAU, 0, Math.PI / 2), isik);
  kubbe.position.z = 0.032;
  g.add(kubbe);
  for (let i = 0; i < 4; i++) {
    const f = (i + 0.5) / 5 * Math.PI / 2;
    const h = new THREE.Mesh(new THREE.TorusGeometry(0.03 * Math.cos(f) + 0.0004, 0.0007, 4, 40), isik);
    h.position.z = 0.032 + 0.03 * Math.sin(f);
    g.add(h);
  }
  /* koruma kafesi: üç tel kemer + üst halka */
  for (let i = 0; i < 3; i++) {
    const a = i * TAU / 3;
    const p = [];
    for (let k = 0; k <= 12; k++) { const t = k / 12, ang = t * Math.PI / 2; p.push(new THREE.Vector3(Math.cos(a) * 0.036 * Math.cos(ang), Math.sin(a) * 0.036 * Math.cos(ang), 0.03 + 0.04 * Math.sin(ang))); }
    g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), 16, 0.0016, 6, false), M.metal));
  }
  const tepe = new THREE.Mesh(new THREE.TorusGeometry(0.008, 0.0018, 6, 16), M.metal);
  tepe.position.z = 0.069;
  g.add(tepe);
  g.userData.notes = { regime: 'işletme', why: 'Toz fırtınasında görüş metrelerle ölçülür; fener modülün nerede bittiğini söyler. Fresnel halkaları ışığı ufka toplar, kafes kubbeyi alet ve eldiven darbesinden korur.' };
  return g;
}

/**
 * MLI dikiş şeridi: iki battaniye kenarının buluştuğu yer — alt kanat, üstüne
 * binen kanat, cırt bant ve battaniyeyi kabuktan uzak tutan ayırıcı düğmeler
 * (yapışkan taban + naylon dikme + tutucu rondela). Battaniye kabuğa
 * yapışmaz: aradaki boşluk yalıtımın kendisidir, temas ısı köprüsü olur.
 * Uzunluk +X, battaniye yüzü z ≈ 0, dikmeler z < 0'a iner (habitat bu yerleşimle konumlar).
 */
export function mliSeridi(THREE, M, uzunluk, { n = null } = {}) {
  const g = new THREE.Group();
  const L = uzunluk, w = 0.05, t = 0.003, hD = 0.028;
  const mli = new THREE.MeshStandardMaterial({ color: M.mli.color, roughness: .6, metalness: .5 });
  /* alt kanat (−Y'den gelir) ve üst kanat (+Y'den gelir, bindirmede kabarık) */
  const alt = new THREE.Mesh(pahliKutuGeo(L, w * 1.3, t, t * 0.4), mli);
  alt.position.set(0, -w * 0.4, 0);
  const ust = new THREE.Mesh(pahliKutuGeo(L, w * 1.3, t, t * 0.4), mli);
  ust.position.set(0, w * 0.4, t * 0.9);
  ust.rotation.x = -0.04;                                  // bindirmede hafif kalkık kenar
  /* kenar bağlama bandı (beyaz Beta kumaşı) ve cırt bant */
  const bag = new THREE.Mesh(new THREE.BoxGeometry(L, 0.008, t * 1.4), M.white);
  bag.position.set(0, -w * 0.25, t * 1.5);
  const cirt = new THREE.Mesh(new THREE.BoxGeometry(L * 0.98, 0.016, 0.0012), M.mliSilver);
  cirt.position.set(0, -w * 0.05, t * 1.6);
  g.add(alt, ust, bag, cirt);
  const adet = n ?? Math.max(2, Math.round(L / 0.25));
  for (let i = 0; i < adet; i++) {
    const x = (i / (adet - 1) - 0.5) * L * 0.92;
    /* düğme: tutucu rondela + kubbe kapak (üstte), naylon dikme + yapışkan taban (altta) */
    const ron = new THREE.Mesh(paylas('mliRon', () => halkaGeo(THREE, 0.0022, 0.0085, 0.0008, 20)), M.white);
    ron.position.set(x, -w * 0.05, t * 2.4);
    const kap = new THREE.Mesh(paylas('mliKap', () => kureGeoZ(0.0034, 14, 8, 0, TAU, 0, Math.PI / 2)), M.white);
    kap.position.set(x, -w * 0.05, t * 2.4 + 0.0008);
    const dik = new THREE.Mesh(paylas('mliDik', () => cylGeoZ(0.0022, 0.0028, hD, 10)), M.white);
    dik.position.set(x, -w * 0.05, -hD / 2);
    const tab = new THREE.Mesh(paylas('mliTab', () => cylGeoZ(0.009, 0.009, 0.0012, 18)), M.conta);
    tab.position.set(x, -w * 0.05, -hD - 0.0006);
    g.add(ron, kap, dik, tab);
  }
  g.userData.notes = { regime: 'ısıl', why: 'İki battaniye kenarı bindirilir ve cırt bantla kapanır; ayırıcı düğmeler battaniyeyi kabuktan uzak tutar — temas eden yalıtım ısı köprüsüdür.' };
  return g;
}

/**
 * Tutamak: tek parça bükülmüş boru (iki ucu yüzeye iner), uçlarda taban
 * plakaları ve cıvatalar, ortada kaymaz kavrama bölgesi. Montaj z = 0, uzunluk +X.
 */
export function tutamak(THREE, M, { uzunluk = 0.22 } = {}) {
  const g = new THREE.Group();
  const L = uzunluk, H = 0.05, rb = 0.0095, rk = 0.02;
  const x0 = L * 0.42;
  /* yol: sol ayak → yukarı → bükümle yatay → bükümle aşağı → sağ ayak */
  const yol = new THREE.CurvePath();
  const yay = (cx, cz, a0, a1) => { const p = []; for (let i = 0; i <= 8; i++) { const a = a0 + (a1 - a0) * i / 8; p.push(new THREE.Vector3(cx + Math.cos(a) * rk, 0, cz + Math.sin(a) * rk)); } return new THREE.CatmullRomCurve3(p); };
  yol.add(new THREE.LineCurve3(new THREE.Vector3(-x0, 0, 0.004), new THREE.Vector3(-x0, 0, H - rk)));
  yol.add(yay(-x0 + rk, H - rk, Math.PI, Math.PI / 2));
  yol.add(new THREE.LineCurve3(new THREE.Vector3(-x0 + rk, 0, H), new THREE.Vector3(x0 - rk, 0, H)));
  yol.add(yay(x0 - rk, H - rk, Math.PI / 2, 0));
  yol.add(new THREE.LineCurve3(new THREE.Vector3(x0, 0, H - rk), new THREE.Vector3(x0, 0, 0.004)));
  g.add(new THREE.Mesh(new THREE.TubeGeometry(yol, 80, rb, 14, false), M.korkuluk));
  /* kavrama bölgesi: ortada ince oluklar (kaymaz) */
  for (let i = 0; i < 9; i++) {
    const o = new THREE.Mesh(paylas('tutOluk', () => new THREE.TorusGeometry(rb * 1.01, rb * 0.08, 4, 20)), M.koyuMetal);
    o.position.set((i - 4) * L * 0.035, 0, H); o.rotation.y = Math.PI / 2;
    g.add(o);
  }
  for (const e of [-1, 1]) {
    const pl = new THREE.Mesh(pahliKutuGeo(0.03, 0.03, 0.004, 0.0008), M.korkuluk);
    pl.position.set(e * x0, 0, 0.002);
    g.add(pl);
    for (const vy of [-1, 1]) {
      const v = civataBasi(THREE, M, 0.003, { mat: M.metal });
      v.position.set(e * x0, vy * 0.0105, 0.004);
      g.add(v);
    }
  }
  g.userData.notes = { regime: 'EVA', why: 'Eldivenli elin kavradığı kısa tutunma noktası; korkuluktan farklı olarak tek elle konum tutmak içindir. Tek bükülmüş boru: kaynak yeri yok, kırılma noktası yok.' };
  return g;
}

/* ══ propulsion and sensing, added for the electric-propulsion pod ══ */

/**
 * Hall-effect thruster — the annular discharge channel IS the thruster.
 *
 * This is not a small chemical engine and it has no bell. Xenon is ionised
 * inside a ceramic annulus; a radial magnetic field traps electrons so that
 * the axial field can accelerate ions out at 15-20 km/s. What the geometry
 * therefore has to show is the annulus, the inner and outer magnetic poles
 * that shape the field, the coils that make it, and the hollow cathode off
 * to one side that supplies neutralising electrons.
 *
 * Exit plane at +z, mounting flange at -z.
 */
export function hallThruster(THREE, kit, rOut, len, opts = {}) {
  const { coils = 4, bolts = 12, cathode = true, feed = true } = opts;
  const g = new THREE.Group();
  const rCh = rOut * 0.74;                 // channel outer wall
  const rIn = rOut * 0.40;                 // channel inner wall / inner pole
  const zEx = len / 2;

  /* Boron nitride: the channel walls are a pale ceramic, and they are the
     brightest thing on the unit. They erode - that is what ends the life. */
  /* DoubleSide is not cosmetic here: an open cylinder shows only its outer
     face, so with single-sided walls the channel interior - the one feature
     that makes this a Hall thruster - renders as nothing at all. */
  const bn = new THREE.MeshStandardMaterial({ color: 0xe9e3d2, roughness: 0.82, metalness: 0.04,
    side: THREE.DoubleSide });
  const disarge = new THREE.MeshStandardMaterial({ color: 0x3d5f86, roughness: 0.4, metalness: 0.2,
    emissive: 0x1b3557, emissiveIntensity: 0.6 });

  const housing = new THREE.Mesh(cylGeoZ(rOut, rOut, len * 0.58, 28, true), kit.aluDark);
  housing.position.z = -len * 0.14;
  g.add(housing);

  for (const r of [rCh, rIn]) {
    const wall = new THREE.Mesh(cylGeoZ(r, r, len * 0.4, 28, true), bn);
    wall.position.z = zEx - len * 0.2;
    g.add(wall);
  }
  /* The plasma itself, as a flattened annulus just inside the exit plane.
     Flattened rather than modelled: a torus scaled on z reads as a ring of
     glow without pretending to be a plume. */
  const plasma = new THREE.Mesh(
    new THREE.TorusGeometry((rCh + rIn) / 2, (rCh - rIn) / 2 * 0.34, 6, 28), disarge);
  plasma.scale.z = 0.2;
  plasma.position.z = zEx - len * 0.13;
  g.add(plasma);
  /* Channel floor, so the annulus reads as a groove with a bottom rather
     than a hole straight through the unit. */
  const taban = new THREE.Mesh(
    new THREE.RingGeometry(rIn, rCh, 26), new THREE.MeshStandardMaterial({
      color: 0x8d8778, roughness: 0.9, metalness: 0.05, side: THREE.DoubleSide }));
  taban.position.z = zEx - len * 0.4;
  g.add(taban);

  /* Anode / gas distributor closes the back of the annulus. */
  const anode = new THREE.Mesh(
    new THREE.TorusGeometry((rCh + rIn) / 2, (rCh - rIn) / 2, 6, 24), kit.bakir);
  anode.scale.z = 0.3;
  anode.position.z = zEx - len * 0.44;
  g.add(anode);

  /* Magnetic poles: the inner pole piece caps the centre column, the outer
     pole is the front ring. Without both there is no radial field and the
     device is a leaky gas valve. */
  const icKutup = new THREE.Mesh(cylGeoZ(rIn * 0.92, rIn * 0.92, len * 0.14, 20), kit.metal);
  icKutup.position.z = zEx - len * 0.06;
  g.add(icKutup);
  const disKutup = new THREE.Mesh(new THREE.TorusGeometry(rOut * 0.92, rOut * 0.065, 8, 30), kit.metal);
  disKutup.position.z = zEx - len * 0.04;
  g.add(disKutup);

  for (let i = 0; i < coils; i++) {
    const a = i * TAU / coils + Math.PI / coils;
    /* Outer solenoids sit in the gap between the channel and the housing,
       tucked just under the outer pole so the pole ring stays the top. */
    const coil = new THREE.Mesh(cylGeoZ(rOut * 0.12, rOut * 0.12, len * 0.3, 14), kit.bakir);
    coil.position.set(Math.cos(a) * (rCh + rOut) / 2, Math.sin(a) * (rCh + rOut) / 2, zEx - len * 0.42);
    g.add(coil);
    const cap = new THREE.Mesh(cylGeoZ(rOut * 0.14, rOut * 0.14, len * 0.04, 14), kit.koyuMetal);
    cap.position.set(Math.cos(a) * (rCh + rOut) / 2, Math.sin(a) * (rCh + rOut) / 2, zEx - len * 0.26);
    g.add(cap);
  }

  /* Hollow cathode: mounted outboard and canted in so its electron cloud
     reaches the beam. Built by tilting about a WORLD axis - rotation.set
     would apply z first and point it somewhere else entirely. */
  if (cathode) {
    const kat = new THREE.Group();
    const tube = new THREE.Mesh(cylGeoZ(rOut * 0.09, rOut * 0.09, len * 0.5, 14), kit.koyuMetal);
    kat.add(tube);
    const tip = new THREE.Mesh(cylGeoZ(rOut * 0.05, rOut * 0.05, len * 0.08, 12), kit.gold);
    tip.position.z = len * 0.28;
    kat.add(tip);
    kat.position.set(rOut * 1.02, 0, zEx - len * 0.3);
    kat.rotateOnWorldAxis(new THREE.Vector3(0, 1, 0), -0.22);
    g.add(kat);
  }

  const flange = new THREE.Mesh(cylGeoZ(rOut * 1.1, rOut * 1.1, len * 0.07, 26), kit.alu);
  flange.position.z = -zEx + len * 0.035;
  g.add(flange);
  const bc = boltCircle(THREE, kit, rOut * 0.98, bolts);
  bc.position.z = -zEx + len * 0.07;
  g.add(bc);

  /* Xenon feed: a thin line to the anode, with a clamp. If it is not drawn
     the unit looks self-contained, which is the one thing it is not. */
  if (feed) {
    const line = new THREE.Mesh(cylGeoX(rOut * 0.05, rOut * 0.05, rOut * 0.8, 10), kit.mliSilver);
    line.position.set(-rOut * 0.8, 0, -zEx + len * 0.16);
    g.add(line);
    const clamp = new THREE.Mesh(new THREE.TorusGeometry(rOut * 0.07, rOut * 0.02, 6, 12), kit.alu);
    clamp.position.set(-rOut * 0.9, 0, -zEx + len * 0.16);
    clamp.rotation.y = Math.PI / 2;
    g.add(clamp);
  }

  g.userData.notes = { regime: 'propulsion',
    why: 'Ions are accelerated out of a ceramic annulus by crossed E and B fields; the poles and coils that make that field are the hardware.' };
  return g;
}

/**
 * Fluxgate manyetometre başlığı: beyaz kompozit gövde (manyetik olmayan), üst
 * kapak + güneşlik, hizalama küpü, üç noktalı titanyum ayak (izostatik) ve
 * kuyruk kablosu. Merkez kökende, ayaklar −Z'de (biçim grameri bu yerleşimle kurar).
 * İçerideki halka çekirdekler görünmez — gerçek başlık da kapalıdır.
 */
export function magnetometerHead(THREE, kit, s, opts = {}) {
  const { shade = true, pigtail = true, cube = true, bolts = false } = opts;
  const g = new THREE.Group();
  const kompozit = new THREE.MeshStandardMaterial({ color: 0xe4e0d4, roughness: 0.7, metalness: 0.02 });
  const govde = new THREE.Mesh(pahliKutuGeo(s * 0.8, s * 0.8, s * 0.62, s * 0.06), kompozit);
  govde.position.z = -s * 0.08;
  g.add(govde);
  /* üst kapak: silindirik sensör kubbesi (çekirdekler burada) */
  const kubbe = new THREE.Mesh(cylGeoZ(s * 0.3, s * 0.32, s * 0.16, 40), kompozit);
  kubbe.position.z = s * 0.31;
  const kapakHalka = new THREE.Mesh(halkaGeo(THREE, s * 0.3, s * 0.34, s * 0.03, 40), kit.white);
  kapakHalka.position.z = s * 0.23;
  g.add(kubbe, kapakHalka);
  /* gövde dikiş çizgisi ve titanyum ekler (vida yuvaları) */
  const dikis = new THREE.Mesh(new THREE.BoxGeometry(s * 0.81, s * 0.81, s * 0.012), kit.koyuMetal);
  dikis.position.z = -s * 0.05;
  g.add(dikis);
  if (shade) {
    /* güneşlik: dikmeler üstünde ince beyaz plaka, kubbeyi doğrudan Güneş'ten korur */
    const plaka = new THREE.Mesh(pahliKutuGeo(s * 0.9, s * 0.9, s * 0.02, s * 0.01), kit.white);
    plaka.position.z = s * 0.5;
    g.add(plaka);
    for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      g.add(cubuk(THREE, new THREE.Vector3(x * s * 0.34, y * s * 0.34, s * 0.23), new THREE.Vector3(x * s * 0.38, y * s * 0.38, s * 0.49), s * 0.015, kit.white, 8));
    }
  }
  if (cube) {
    const kup = new THREE.Mesh(new THREE.BoxGeometry(s * 0.14, s * 0.14, s * 0.14), new THREE.MeshStandardMaterial({ color: 0xcfe0ee, roughness: .02, metalness: .95 }));
    kup.position.set(s * 0.26, -s * 0.26, s * 0.3);
    g.add(kup);
  }
  /* üç noktalı titanyum ayak: bıçak bipodlar + ayak plakası */
  for (let i = 0; i < 3; i++) {
    const a = i * TAU / 3 + Math.PI / 6;
    const ust = new THREE.Vector3(Math.cos(a) * s * 0.3, Math.sin(a) * s * 0.3, -s * 0.39);
    const alt = new THREE.Vector3(Math.cos(a) * s * 0.42, Math.sin(a) * s * 0.42, -s * 0.58);
    g.add(cubuk(THREE, alt, ust, s * 0.035, kit.koyuMetal, 10));
    const pl = new THREE.Mesh(pahliKutuGeo(s * 0.18, s * 0.12, s * 0.03, s * 0.006), kit.koyuMetal);
    pl.position.copy(alt).setZ(-s * 0.6);
    pl.rotation.z = a;
    g.add(pl);
    if (bolts) {
      const v = civataBasi(THREE, kit, s * 0.04);
      v.position.copy(alt).setZ(-s * 0.585);
      g.add(v);
    }
  }
  if (pigtail) {
    /* kuyruk kablosu: gövdenin yanından çıkar, kabartma ağzından aşağı kıvrılıp ayak
       düzlemine iner (yatay uzanan fiş uydu sahnesinde zarfı 0,08 m aşıyordu) */
    const agiz = new THREE.Mesh(cylGeoX(s * 0.05, s * 0.06, s * 0.05, 16), kit.koyuMetal);
    agiz.position.set(-s * 0.42, 0, -s * 0.2);
    g.add(agiz);
    const yol = new THREE.CatmullRomCurve3([new THREE.Vector3(-s * 0.44, 0, -s * 0.2), new THREE.Vector3(-s * 0.47, 0, -s * 0.28), new THREE.Vector3(-s * 0.47, s * 0.04, -s * 0.5), new THREE.Vector3(-s * 0.44, s * 0.12, -s * 0.6)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(yol, 20, s * 0.022, 8, false), kit.kablo));
  }
  g.userData.notes = { regime: 'sensing',
    why: 'Üç dik halka çekirdek alan vektörünü verir; gövde kompozittir ve ayaklar titanyumdur çünkü sensörün yakınındaki manyetik malzeme uçuşta ayıklanamayan bir sapmadır. Güneşlik sıcaklık değişimini, dolayısıyla ölçek kaymasını azaltır.' };
  return g;
}

/**
 * Sıvı yakıtlı roket motoru: çan lüle, boğaz, yanma odası, enjektör kubbesi,
 * turbopompa, besleme hatları, TVC eyleyicileri ve gimbal.
 *
 * Çıkış düzlemi z = −len/2, gimbal üstü z = +len/2 (zarf ±len/2). Eski sürümde
 * çan YUKARI açılıyor, oda boğazın altında kalıyordu: motor ters kuruluydu ve
 * halkalar çan yüzeyinden kopuk görünüyordu.
 * Çan konturu Rao tipi parabol: boğazda 32°, çıkışta 8° açıyla — akış eksenel çıkar.
 */
export function rocketEngine(THREE, kit, rExit, len, opts = {}) {
  const { hoops = 5, turbopump = true, gimbal = true, feedLines = 2, rThroat = null } = opts;
  const g = new THREE.Group();
  const rT = rThroat ?? rExit * 0.28, rC = rT * 1.7;
  const zE = -len / 2, Lb = len * 0.6, zT = zE + Lb;       // çıkış, boğaz
  const zC0 = zT + len * 0.07, zC1 = zC0 + len * 0.13, zI = zC1 + len * 0.05;   // oda başı/sonu, enjektör
  /* çan: ikinci derece Bézier (boğaz teğeti 32°, çıkış teğeti 8°) */
  const t1 = Math.tan(32 * Math.PI / 180), t2 = Math.tan(8 * Math.PI / 180);
  const sx = Math.min(Lb * 0.9, Math.max(Lb * 0.1, (rExit - rT - Lb * t2) / (t1 - t2)));
  const P0 = [0, rT], P1 = [sx, rT + sx * t1], P2 = [Lb, rExit];
  const cnt = [];
  /* yakınsak bölüm: odadan boğaza */
  for (let i = 0; i <= 8; i++) { const u = i / 8, a = Math.PI * u; cnt.push([zC0 - (zC0 - zT) * u, rT + (rC - rT) * (1 + Math.cos(a)) / 2]); }
  for (let i = 1; i <= 24; i++) {
    const u = i / 24;
    const s = (1 - u) ** 2 * P0[0] + 2 * (1 - u) * u * P1[0] + u * u * P2[0];
    const r = (1 - u) ** 2 * P0[1] + 2 * (1 - u) * u * P1[1] + u * u * P2[1];
    cnt.push([zT - s, r]);
  }
  /* kontur yukarıdan aşağı: latheZ profil sırasını kendi düzeltir */
  const dis = latheZ([[zC1, rC], ...cnt].map(([zz, r]) => new THREE.Vector2(r + rExit * 0.012, zz)), 48, kit.koyuMetal);
  dis.castShadow = true;
  const icMat = new THREE.MeshStandardMaterial({ color: 0x141619, roughness: .92, metalness: .15, side: THREE.BackSide });
  const ic = latheZ(cnt.map(([zz, r]) => new THREE.Vector2(r, zz)), 48, icMat);
  g.add(dis, ic);
  /* çan üstünde sertleştirme halkaları (çan yüzeyine oturur) + çıkış dudağı + soğutma toplayıcısı */
  /* çan yüzeyinin yarıçapı (boğazdan uzaklık sD): konturdan doğrusal ara değer */
  const rAt = sD => { const zz = zT - sD; for (let i = 1; i < cnt.length; i++) { const [za, ra] = cnt[i - 1], [zb, rb] = cnt[i]; if ((zz - za) * (zz - zb) <= 0) return ra + (rb - ra) * (zz - za) / ((zb - za) || 1); } return rExit; };
  for (let i = 1; i <= hoops; i++) {
    const sD = Lb * (0.25 + 0.7 * i / (hoops + 1));
    const hoop = new THREE.Mesh(new THREE.TorusGeometry(rAt(sD) + rExit * 0.02, rExit * 0.012, 6, 40), kit.metal);
    hoop.position.z = zT - sD;
    g.add(hoop);
  }
  const lip = new THREE.Mesh(new THREE.TorusGeometry(rExit + rExit * 0.012, rExit * 0.02, 8, 48), kit.alu);
  lip.position.z = zE;
  const manifold = new THREE.Mesh(new THREE.TorusGeometry(rAt(Lb * 0.18) + rExit * 0.05, rExit * 0.035, 10, 40), kit.alu);
  manifold.position.z = zT - Lb * 0.18;
  g.add(lip, manifold);
  /* yanma odası + enjektör kubbesi */
  const oda = new THREE.Mesh(cylGeoZ(rC * 1.02, rC * 1.02, zC1 - zC0 + len * 0.002, 32), kit.alu);
  oda.position.z = (zC0 + zC1) / 2;
  const kubbe = latheZ(Array.from({ length: 9 }, (_, i) => { const a = (i / 8) * Math.PI / 2; return new THREE.Vector2(rC * 1.04 * Math.cos(a), zC1 + (zI - zC1) * Math.sin(a)); }), 32, kit.metal);
  const fl = new THREE.Mesh(halkaGeo(THREE, rC * 1.0, rC * 1.18, len * 0.012, 40), kit.koyuMetal);
  fl.position.z = zC1 - len * 0.006;
  g.add(oda, kubbe, fl);
  if (turbopump) {
    /* turbopompa: odanın yanında, ortak milde iki volüt (yakıt / oksitleyici) ve türbin;
       türbin egzozu çan boyunca aşağı iner */
    const px = rC + rT * 1.4, pz = (zC0 + zC1) / 2;
    const mil = new THREE.Mesh(cylGeoZ(rT * 0.55, rT * 0.55, len * 0.2, 20), kit.metal);
    mil.position.set(px, 0, pz);
    g.add(mil);
    for (const [dz, mat, rr] of [[len * 0.06, kit.alu, 0.95], [-len * 0.02, kit.aluDark, 0.8]]) {
      const volut = new THREE.Mesh(new THREE.TorusGeometry(rT * rr, rT * 0.32 * rr, 10, 28), mat);
      volut.position.set(px, 0, pz + dz);
      const govde = new THREE.Mesh(cylGeoZ(rT * rr * 0.9, rT * rr * 0.9, rT * 0.5, 24), mat);
      govde.position.set(px, 0, pz + dz);
      g.add(volut, govde);
    }
    const turbin = new THREE.Mesh(cylGeoZ(rT * 0.8, rT * 0.7, len * 0.04, 24), kit.koyuMetal);
    turbin.position.set(px, 0, pz - len * 0.08);
    g.add(turbin);
    const egz = new THREE.CatmullRomCurve3([new THREE.Vector3(px, 0, pz - len * 0.1), new THREE.Vector3(px + rT * 0.3, 0, zT - Lb * 0.2), new THREE.Vector3(rAt(Lb * 0.75) + rT * 0.6, 0, zT - Lb * 0.75)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(egz, 24, rT * 0.28, 12, false), kit.metal));
  }
  for (let i = 0; i < feedLines; i++) {
    const a = i * Math.PI + Math.PI / 2;
    const yol = new THREE.CatmullRomCurve3([
      new THREE.Vector3(Math.cos(a) * rC * 0.6, Math.sin(a) * rC * 0.6, zI + len * 0.12),
      new THREE.Vector3(Math.cos(a) * rC * 1.4, Math.sin(a) * rC * 1.4, zI + len * 0.04),
      new THREE.Vector3(Math.cos(a) * rC * 1.2, Math.sin(a) * rC * 1.2, zC1 - len * 0.01)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(yol, 20, rT * 0.2, 10, false), kit.mliSilver));
  }
  if (gimbal) {
    /* gimbal bloğu: kardan çaprazı, iki muylu; üstte itme yapısına bağlanan plaka */
    const zG = len / 2 - len * 0.05;
    const boyun = new THREE.Mesh(cylGeoZ(rC * 0.55, rC * 0.75, zG - zI - len * 0.04, 24), kit.aluDark);
    boyun.position.z = (zI + zG - len * 0.04) / 2;
    const blok = new THREE.Mesh(pahliKutuGeo(rT * 1.6, rT * 1.6, len * 0.06, rT * 0.1), kit.alu);
    blok.position.z = zG;
    const plaka = new THREE.Mesh(halkaGeo(THREE, 0, rC * 1.1, len * 0.02, 32), kit.koyuMetal);
    plaka.position.z = len / 2 - len * 0.02;
    g.add(boyun, blok, plaka);
    for (const e of [-1, 1]) {
      const muy = new THREE.Mesh(cylGeoX(rT * 0.3, rT * 0.3, rT * 2.1, 14), kit.koyuMetal);
      muy.position.set(0, e * rT * 0.5, zG);
      g.add(muy);
    }
    /* iki TVC eyleyicisi: itme yapısından odaya, 90° arayla */
    for (const a of [0, Math.PI / 2]) {
      const ust = new THREE.Vector3(Math.cos(a) * rC * 1.6, Math.sin(a) * rC * 1.6, len / 2 - len * 0.03);
      const alt = new THREE.Vector3(Math.cos(a) * rC * 1.05, Math.sin(a) * rC * 1.05, zC0 + len * 0.02);
      const orta = ust.clone().lerp(alt, 0.45);
      g.add(cubuk(THREE, ust, orta, rT * 0.24, kit.aluDark, 14), cubuk(THREE, orta, alt, rT * 0.12, kit.metal, 10));
      for (const p of [ust, alt]) { const m = new THREE.Mesh(kureGeoZ(rT * 0.2, 10, 8), kit.koyuMetal); m.position.copy(p); g.add(m); }
    }
  }
  g.userData.notes = { regime: 'propulsion',
    why: 'Çan konturu akışı eksenel çıkacak biçimde döndürür; düz bir koni gazı yayar ve itkinin birkaç yüzdesini kaybeder. Turbopompa yakıtı odaya basar, gimbal ve iki eyleyici motoru yönlendirir.' };
  return g;
}

/* ══ attitude hardware and panel interfaces ═══════════════════════ */

/**
 * Reaction wheel assembly — a flywheel is the least of it.
 *
 * The wheel stores angular momentum, so the mass belongs at the RIM; the
 * centre of a reaction wheel is empty on purpose. Everything else exists
 * because the rotor spins at six thousand rpm a metre from an optical
 * bench: two bearing cartridges in a preloaded pair, a brushless stator
 * whose windings are the only thing that touches the rotor magnetically,
 * a hall sensor to know where it is, a launch lock so it does not brinell
 * its own bearings on the pad, and isolator feet so its residual imbalance
 * does not get written straight into the payload.
 *
 * Spin axis is +Z; the mounting feet are at -Z.
 */
export function reactionWheel(THREE, kit, r, h, opts = {}) {
  const { isolators = 3, bolts = 8, launchLock = true, cutaway = true } = opts;
  const g = new THREE.Group();

  /* Housing: also the vacuum enclosure, because a rotor spinning in air
     would cook its own bearings. Drawn as a 300-degree wall with the last
     60 cut away, NOT as a translucent shell: fogging the whole can made
     every internal part grey and unreadable, where an opened sector lets
     the rotor be seen sharply and still says "there is a wall here". */
  const acik = cutaway ? Math.PI * 1.68 : TAU;
  const kasa = new THREE.Mesh(cylGeoZ(r, r, h, 34, true, -acik / 2, acik), kit.alu.clone());
  kasa.material.side = THREE.DoubleSide;
  g.add(kasa);
  /* Stiffening ribs down the wall: a thin can this size would oil-can. */
  for (let i = 0; i < 8; i++) {
    const a = -acik / 2 + (i + 0.5) * acik / 8;
    const kaburga = new THREE.Mesh(new THREE.BoxGeometry(r * 0.05, r * 0.03, h * 0.88), kit.aluDark);
    kaburga.position.set(Math.cos(a) * r * 1.02, Math.sin(a) * r * 1.02, 0);
    kaburga.rotation.z = a;
    g.add(kaburga);
  }
  /* Top cover with its own fastener line, and the mounting face below. */
  const ust = new THREE.Mesh(cylGeoZ(r * 0.94, r * 0.94, h * 0.07, 30), kit.metal);
  ust.position.z = h * 0.47;
  g.add(ust);
  const ustVida = boltCircle(THREE, kit, r * 0.82, 12);
  ustVida.position.z = h * 0.52;
  g.add(ustVida);
  /* Mounting flange, proud of the can so the bolts have metal to sit on. */
  const flans = new THREE.Mesh(cylGeoZ(r * 1.16, r * 1.16, h * 0.07, 32), kit.aluDark);
  flans.position.z = -h * 0.5;
  g.add(flans);
  for (let i = 0; i < bolts; i++) {
    const a = i * TAU / bolts;
    const boss = new THREE.Mesh(cylGeoZ(r * 0.1, r * 0.11, h * 0.1, 10), kit.alu);
    boss.position.set(Math.cos(a) * r * 1.02, Math.sin(a) * r * 1.02, -h * 0.48);
    g.add(boss);
  }
  const bc = boltCircle(THREE, kit, r * 1.02, bolts);
  bc.position.z = -h * 0.42;
  g.add(bc);

  /* Rotor: a thin web carrying a heavy rim. Momentum goes as m*r^2, so
     the same mass out at the rim stores several times what it would at
     the hub - which is why the middle is empty. */
  /* The spinning parts go in their OWN group, exposed as userData.rotor, so a
     scene can turn them. A wheel drawn stationary is the one part of an
     attitude system whose whole job is visible motion, and the row declares a
     speed - 6000 rpm - that nothing on the page was using. */
  const rotor = new THREE.Group();
  g.add(rotor);
  g.userData.rotor = rotor;
  const web = new THREE.Mesh(cylGeoZ(r * 0.74, r * 0.74, h * 0.1, 26), kit.white);
  rotor.add(web);
  const jant = new THREE.Mesh(new THREE.TorusGeometry(r * 0.76, r * 0.13, 10, 34), kit.koyuMetal);
  jant.scale.z = 0.72;
  rotor.add(jant);
  /* Lightening holes in the web: mass that is not at the rim is wasted. They
     are also what makes the spin READABLE - a featureless disc turning about
     its own axis looks identical to a disc standing still. */
  for (let i = 0; i < 6; i++) {
    const a = i * TAU / 6;
    const delik = new THREE.Mesh(cylGeoZ(r * 0.13, r * 0.13, h * 0.12, 12), kit.black);
    delik.position.set(Math.cos(a) * r * 0.44, Math.sin(a) * r * 0.44, 0);
    rotor.add(delik);
  }
  /* A balance mark on the rim: how a spinning wheel shows its speed. */
  const isaret = new THREE.Mesh(new THREE.BoxGeometry(r * 0.1, r * 0.05, h * 0.16), kit.gold);
  isaret.position.set(r * 0.76, 0, h * 0.06);
  rotor.add(isaret);

  /* Shaft and a preloaded pair of bearing cartridges. A single bearing
     cannot take axial load in both directions; the pair is the reason the
     rotor stays where it is under launch. */
  const mil = new THREE.Mesh(cylGeoZ(r * 0.09, r * 0.09, h * 0.86, 16), kit.metal);
  g.add(mil);
  for (const e of [-1, 1]) {
    const yatak = new THREE.Mesh(cylGeoZ(r * 0.18, r * 0.18, h * 0.14, 18), kit.aluDark);
    yatak.position.z = e * h * 0.3;
    g.add(yatak);
    const bilezik = new THREE.Mesh(new THREE.TorusGeometry(r * 0.185, r * 0.022, 6, 18), kit.gold);
    bilezik.position.z = e * h * 0.3;
    g.add(bilezik);
  }

  /* Brushless stator: the windings are what actually turn the wheel. */
  for (let i = 0; i < 8; i++) {
    const a = i * TAU / 8;
    const sargi = new THREE.Mesh(new THREE.TorusGeometry(r * 0.055, r * 0.028, 5, 10), kit.bakir);
    sargi.position.set(Math.cos(a) * r * 0.26, Math.sin(a) * r * 0.26, -h * 0.08);
    sargi.rotation.y = Math.PI / 2;
    sargi.rotateOnWorldAxis(new THREE.Vector3(0, 0, 1), a);
    g.add(sargi);
  }
  /* Hall sensor: without it the drive does not know where the rotor is. */
  const hall = new THREE.Mesh(new THREE.BoxGeometry(r * 0.12, r * 0.08, h * 0.08), kit.black);
  hall.position.set(r * 0.42, 0, -h * 0.12);
  g.add(hall);

  if (launchLock) {
    /* Launch lock: it clamps the rotor for the ride up. A wheel free to
       rattle brinells its own races before it ever spins. */
    const kilit = new THREE.Mesh(cylGeoZ(r * 0.1, r * 0.1, h * 0.3, 10), kit.gold);
    kilit.position.set(-r * 0.5, 0, h * 0.28);
    g.add(kilit);
    const pim = new THREE.Mesh(cylGeoZ(r * 0.04, r * 0.04, h * 0.5, 8), kit.koyuMetal);
    pim.position.set(-r * 0.5, 0, h * 0.1);
    g.add(pim);
  }

  for (let i = 0; i < isolators; i++) {
    const a = i * TAU / isolators + 0.4;
    const iso = new THREE.Mesh(cylGeoZ(r * 0.1, r * 0.13, h * 0.34, 12), kit.black);
    iso.position.set(Math.cos(a) * r * 0.8, Math.sin(a) * r * 0.8, -h * 0.62);
    g.add(iso);
    const pabuc = new THREE.Mesh(new THREE.BoxGeometry(r * 0.26, r * 0.26, h * 0.06), kit.alu);
    pabuc.position.set(Math.cos(a) * r * 0.8, Math.sin(a) * r * 0.8, -h * 0.8);
    g.add(pabuc);
  }

  const kon = new THREE.Mesh(cylGeoX(r * 0.1, r * 0.09, r * 0.18, 10), kit.connector);
  kon.position.set(r * 1.05, 0, -h * 0.2);
  g.add(kon);

  g.userData.notes = { regime: 'attitude',
    why: 'Momentum goes as mass times radius squared, so the rotor is a heavy rim on a light web and the middle is deliberately empty.' };
  return g;
}

/**
 * Jiroskop bloğu (IMU): opak frezelenmiş gövde (yan yüzlerde hafifletme cepleri,
 * kapak vidaları), üç dik eksende fiber optik jiroskop bobin modülü (her biri bir
 * eksen), üstte aynalı hizalama küpü, arka kabuklu konnektörler ve cıvatalı ayaklar.
 * Merkez kökende, ayaklar −Z'de — satellite_integration bu yerleşimle konumlar.
 * (Eski çizim saydam bir kutu içinde mor bir yıldızdı: sembol, donanım değil.)
 */
export function gyroBlock(THREE, kit, sx, sy, sz, opts = {}) {
  const { cube = true, connectors = 2 } = opts;
  const g = new THREE.Group();
  const m = Math.min(sx, sy, sz);
  const govde = new THREE.Mesh(pahliKutuGeo(sx * 0.86, sy * 0.86, sz * 0.8, m * 0.03), kit.alu);
  govde.position.z = -sz * 0.05;
  g.add(govde);
  /* kapak + vida sırası */
  const kapak = new THREE.Mesh(pahliKutuGeo(sx * 0.8, sy * 0.8, sz * 0.05, m * 0.01), kit.metal);
  kapak.position.z = sz * 0.375;
  g.add(kapak);
  for (let i = 0; i < 12; i++) {
    const a = i / 12, k = Math.floor(a * 4), f = (a * 4) % 1;
    const [x, y] = [[-0.37 + f * 0.74, -0.37], [0.37, -0.37 + f * 0.74], [0.37 - f * 0.74, 0.37], [-0.37, 0.37 - f * 0.74]][k];
    const v = civataBasi(THREE, kit, m * 0.03, { rondela: false, mat: kit.koyuMetal });
    v.position.set(x * sx, y * sy, sz * 0.4);
    g.add(v);
  }
  /* hafifletme cepleri: ±Y yüzlerinde 3 × 2 */
  for (const e of [-1, 1]) for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) {
    const cep = new THREE.Mesh(new THREE.BoxGeometry(sx * 0.22, m * 0.02, sz * 0.28), kit.koyuMetal);
    cep.position.set((i - 1) * sx * 0.26, e * sy * 0.43, -sz * 0.05 + (j - 0.5) * sz * 0.34);
    g.add(cep);
  }
  /* üç FOG bobin modülü: +X, −Y ve üst yüzde silindirik kutular (eksenleri dik) */
  const rm = m * 0.2;
  /* modüller yüzeye yarı gömülü (cep içinde): kutunun zarfından taşmaz */
  for (const [yon, yer] of [[[1, 0, 0], [sx * 0.43 - m * 0.07, -sy * 0.12, -sz * 0.05]], [[0, -1, 0], [-sx * 0.12, -sy * 0.43 + m * 0.07, -sz * 0.05]], [[0, 0, 1], [-sx * 0.2, sy * 0.15, sz * 0.4 - m * 0.07]]]) {
    const n = new THREE.Vector3(...yon);
    const modul = new THREE.Group();
    const kab = new THREE.Mesh(cylGeoZ(rm, rm, m * 0.12, 32), kit.aluDark);
    kab.position.z = m * 0.06;
    const kap = new THREE.Mesh(cylGeoZ(rm * 0.82, rm, m * 0.025, 32), kit.metal);
    kap.position.z = m * 0.13;
    modul.add(kab, kap);
    for (let i = 0; i < 6; i++) {
      const a = i * TAU / 6;
      const v = civataBasi(THREE, kit, m * 0.018, { rondela: false, mat: kit.koyuMetal });
      v.position.set(Math.cos(a) * rm * 0.82, Math.sin(a) * rm * 0.82, m * 0.12);
      modul.add(v);
    }
    modul.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n);
    modul.position.set(...yer);
    g.add(modul);
  }
  if (cube) {
    /* hizalama küpü: dört yüzü ayna, kendi kaidesinde (teodolit bununla hizalanır) */
    const kaide = new THREE.Mesh(pahliKutuGeo(m * 0.18, m * 0.18, m * 0.04, m * 0.005), kit.aluDark);
    kaide.position.set(sx * 0.22, -sy * 0.2, sz * 0.42);
    const kup = new THREE.Mesh(new THREE.BoxGeometry(m * 0.12, m * 0.12, m * 0.12), new THREE.MeshStandardMaterial({ color: 0xcfe0ee, roughness: .02, metalness: .95 }));
    kup.position.set(sx * 0.22, -sy * 0.2, sz * 0.5);
    g.add(kaide, kup);
  }
  /* konnektör YUVALARI (−X yüzü): fiş ve kablo demetin işidir, kutunun zarfına girmez
     (fişli çizim uydu sahnesinde beyan edilen kutudan 0,1 m taşıyordu) */
  for (let i = 0; i < connectors; i++) {
    const kon = yuvaKonnektor(THREE, kit, m * 0.075, { iyne: 7 });
    kon.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0));
    kon.position.set(-sx * 0.43, (i - (connectors - 1) / 2) * sy * 0.4, -sz * 0.08);
    g.add(kon);
  }
  /* ayaklar: dört köşede kulak + cıvata */
  for (const ex of [-1, 1]) for (const ey of [-1, 1]) {
    const kulak = new THREE.Mesh(pahliKutuGeo(sx * 0.14, sy * 0.14, sz * 0.06, m * 0.01), kit.aluDark);
    kulak.position.set(ex * sx * 0.42, ey * sy * 0.42, -sz * 0.47);
    const v = civataBasi(THREE, kit, m * 0.035);
    v.position.set(ex * sx * 0.44, ey * sy * 0.44, -sz * 0.44);
    g.add(kulak, v);
  }
  g.userData.notes = { regime: 'attitude',
    why: 'Üç dik eksende birer fiber optik jiroskop: her biri kendi eksenindeki dönüş hızını ölçer. Hizalama küpü bloğun eksenlerini uydu eksenine bağlar; teodolit bu aynalarla ölçer.' };
  return g;
}

/**
 * Kızak rayı: panelin tezgâhta kurulup sonra kayarak takıldığı arayüz.
 * İki C-kanal kılavuz (gömme vidalı), aralarında kayan T-profil kızak ve her
 * kilit noktasında halka çekmeli yaylı kilit pimi.
 *
 * Uzunluk Z boyunca, kesit merkezi kökende (satellite_integration rayı x'te
 * çeyrek tur döndürüp panelin arkasına koyar — bu sözleşme değişmedi).
 */
export function slideRail(THREE, kit, uzunluk, opts = {}) {
  const { locks = 2, en = 0.05 } = opts;
  const g = new THREE.Group();
  const L = uzunluk, a = en;
  /* C kanal kesiti (XY), Z boyunca çekilir */
  const cKesit = () => {
    const s = new THREE.Shape(_V2(THREE, [[-a * 0.5, -a * 0.32], [a * 0.5, -a * 0.32], [a * 0.5, a * 0.32], [a * 0.3, a * 0.32], [a * 0.3, a * 0.2], [a * 0.38, a * 0.2], [a * 0.38, -a * 0.2], [-a * 0.38, -a * 0.2], [-a * 0.38, a * 0.2], [-a * 0.3, a * 0.2], [-a * 0.3, a * 0.32], [-a * 0.5, a * 0.32]]));
    return new THREE.ExtrudeGeometry(s, { depth: L, bevelEnabled: false });
  };
  for (const e of [-1, 1]) {
    const geo = cKesit(); geo.translate(0, 0, -L / 2);
    const kanal = new THREE.Mesh(geo, kit.metal);
    kanal.position.y = e * a * 0.9;
    kanal.rotation.z = e > 0 ? Math.PI : 0;                // açık ağızlar içe bakar
    g.add(kanal);
    /* gömme vidalar: kanal tabanında, 50 mm adımla */
    const nv = Math.max(2, Math.floor(L / 0.05));
    for (let i = 0; i < nv; i++) {
      const v = new THREE.Mesh(paylas(`rayVida:${a}`, () => cylGeoY(a * 0.07, a * 0.04, a * 0.02, 12)), kit.koyuMetal);
      v.position.set(0, e * (a * 0.9 + a * 0.33), -L / 2 + (i + 0.5) * L / nv);
      v.rotation.z = e > 0 ? 0 : Math.PI;
      g.add(v);
    }
  }
  /* T-profil kızak: iki kanalın içinde kayar */
  const tK = new THREE.Shape(_V2(THREE, [[-a * 0.26, -a * 1.1], [a * 0.26, -a * 1.1], [a * 0.26, a * 1.1], [-a * 0.26, a * 1.1]]));
  const tGeo = new THREE.ExtrudeGeometry(tK, { depth: L * 0.96, bevelEnabled: true, bevelThickness: a * 0.03, bevelSize: a * 0.03, bevelSegments: 1 });
  tGeo.translate(0, 0, -L * 0.48);
  g.add(new THREE.Mesh(tGeo, kit.aluDark));
  for (let i = 0; i < locks; i++) {
    const z = (i / Math.max(1, locks - 1) - 0.5) * L * 0.72;
    /* kilit gövdesi: kanal üstüne vidalı blok, içinde yaylı pim */
    const kilit = new THREE.Mesh(pahliKutuGeo(a * 0.9, a * 0.7, a * 1.4, a * 0.06), kit.koyuMetal);
    kilit.position.set(a * 0.75, 0, z);
    g.add(kilit);
    const pim = new THREE.Mesh(cylGeoX(a * 0.12, a * 0.12, a * 0.7, 12), kit.metal);
    pim.position.set(a * 1.4, 0, z);
    g.add(pim);
    const halka = new THREE.Mesh(new THREE.TorusGeometry(a * 0.28, a * 0.04, 8, 20), kit.gold);
    halka.position.set(a * 1.85, 0, z);
    halka.rotation.y = Math.PI / 2;
    g.add(halka);
  }
  g.userData.notes = { regime: 'mechanism',
    why: 'Panel tezgâhta kurulup test edilir, sonra kızakla kayarak takılır ve yaylı pimlerle kilitlenir; kapalı bir uydunun içinde çalışmak bununla önlenir.' };
  return g;
}

/* ══ detay seti (parça kataloğu) ══════════════════════════════════════
 *
 * presets/hardware_catalog sayfasında görünen boşluklar: gerçek bir aracın
 * yakın planında gözün aradığı ama kitte olmayan parçalar. Her biri aynı
 * sözleşmeyle: (THREE, M, ölçüler…, seçenekler) → kendi kökeninde Group,
 * userData.notes.why, yalnız geometry-axis yardımcıları. Uzun eksen +X,
 * yüzey normali +Z (montaj yüzeyi z = 0) — çağıran yerleştirir. */

const notla = (g, why) => { g.userData.notes = { why }; return g; };
/* paylaşılan küçük geometriler: yüz perçin yüz geometri değil, bir geometri */
const ortakGeo = new Map();
const paylas = (anahtar, yap) => { if (!ortakGeo.has(anahtar)) ortakGeo.set(anahtar, yap()); return ortakGeo.get(anahtar); };

/**
 * Perçin dizisi: bindirmeli iki sac, MS20470 yuvarlak başlı perçinler ve
 * bindirme kenarında sızdırmazlık macunu.
 *
 * Perçin çapı D = r/1 (baş yarıçapı r = D): baş çapı 2D, yüksekliği 0,43D;
 * kenar mesafesi 2D, adım `aralik`. Çift sıra şaşırtmalı. Montaj yüzeyi z = 0.
 * Başlar tek geometriyi paylaşır (yüz perçin yüz geometri değil).
 */
export function percinDizisi(THREE, M, uzunluk, { aralik = 0.025, r = 0.0035, sira = 1, serit = true } = {}) {
  const g = new THREE.Group();
  const D = r, hb = 0.43 * D, t = Math.max(0.0012, D * 0.35);
  const bas = paylas(`percinU:${r}`, () => latheZ(_V2(THREE, [[0, hb], [D * 0.45, hb * 0.96], [D * 0.78, hb * 0.78], [D * 0.95, hb * 0.42], [D, 0.0001], [0, 0.0001]]), 20, null).geometry);
  const n = Math.max(2, Math.floor(uzunluk / aralik) + 1);
  const adim = uzunluk / (n - 1);
  const sAr = aralik * 0.9;                                 // sıra aralığı
  const wS = 4 * D + (sira - 1) * sAr;                      // bindirme genişliği: 2D kenar mesafesi × 2
  if (serit) {
    /* alt sac (yapı) geniş, üst sac (bindirme) bir kenarda biter — sac kenarı görünür */
    const alt = new THREE.Mesh(new THREE.BoxGeometry(uzunluk + aralik, wS * 2.4, t), M.aluDark);
    alt.position.set(0, -wS * 0.5, t / 2);
    const ust = new THREE.Mesh(new THREE.BoxGeometry(uzunluk + aralik, wS * 2.0, t), M.alu);
    ust.position.set(0, wS * 0.3, t * 1.5);
    /* sızdırmazlık macunu: üst sacın kenarı boyunca ince fitil */
    const macun = new THREE.Mesh(new THREE.BoxGeometry(uzunluk + aralik, t * 0.9, t * 0.7), M.conta);
    macun.position.set(0, wS * 0.3 - wS + t * 0.2, t + t * 0.35);
    g.add(alt, ust, macun);
  }
  const zB = serit ? 2 * t : 0;
  for (let s = 0; s < sira; s++) {
    /* çift sırada ikinci sıra yarım adım kaydırılır (şaşırtmalı): yük iki sıraya dağılır */
    const kay = s % 2 ? adim / 2 : 0, y = (s - (sira - 1) / 2) * sAr - (serit ? wS * 0.2 : 0);
    for (let i = 0; i < n - (s % 2); i++) {
      const m = new THREE.Mesh(bas, M.alu);
      m.position.set(-uzunluk / 2 + i * adim + kay, y, zB);
      g.add(m);
    }
  }
  return notla(g, 'İki sacı kaynaksız birleştirir; adım yük ve sızdırmazlıkla, kenar mesafesi (2D) sacın yırtılmamasıyla seçilir. Çift sıra şaşırtmalıdır, yükü paylaştırır; bindirme kenarındaki macun suyu ve korozyonu keser.');
}

/**
 * Isı borusu: tek parça ekstrüde alüminyum profil (yuvarlak buhar kanalı +
 * montaj flanşı, "omega" kesit), flanşta vida sırası, kaynaklı uç kapakları,
 * bir uçta dolum borusu (sıkıştırılıp kaynakla kapatılmış) ve araya konan
 * kelepçe eyerleri. Isıyı hareketli parça olmadan taşır. Montaj yüzeyi z = 0.
 */
export function isiBorusu(THREE, M, uzunluk, { r = 0.006, flans = 0.022, kelepce = 0.2 } = {}) {
  const g = new THREE.Group();
  const L = uzunluk, tf = Math.max(0.0012, r * 0.25), c = r + tf * 0.6, fw = flans / 2;
  /* kesit: flanş + boyun + yuvarlak kanal; içte buhar deliği */
  const s = new THREE.Shape();
  const x0 = r * 0.62, yb = c - Math.sqrt(r * r - x0 * x0), a0 = Math.atan2(yb - c, x0);
  s.moveTo(-fw, 0); s.lineTo(fw, 0); s.lineTo(fw, tf); s.lineTo(x0 + tf, tf);
  s.quadraticCurveTo(x0, tf, x0, yb); s.absarc(0, c, r, a0, Math.PI - a0, false);
  s.quadraticCurveTo(-x0, tf, -x0 - tf, tf); s.lineTo(-fw, tf); s.lineTo(-fw, 0);
  const del = new THREE.Path(); del.absarc(0, c, r * 0.62, 0, TAU, false); s.holes.push(del);
  const geo = new THREE.ExtrudeGeometry(s, { depth: L, bevelEnabled: false, curveSegments: 14 });
  geo.translate(0, 0, -L / 2);
  geo.applyMatrix4(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0)));
  g.add(new THREE.Mesh(geo, M.alu));
  /* uç kapakları: kaynaklı tıpa + kaynak dikişi */
  for (const e of [-1, 1]) {
    const kp = new THREE.Mesh(cylGeoX(r * 1.0, r * 1.0, 0.004, 18), M.aluDark);
    kp.position.set(e * (L / 2 + 0.002), 0, c);
    const dk = new THREE.Mesh(new THREE.TorusGeometry(r * 0.98, r * 0.09, 6, 22), M.koyuMetal);
    dk.position.set(e * L / 2, 0, c); dk.rotation.y = Math.PI / 2;
    g.add(kp, dk);
  }
  /* dolum borusu: bir kez doldurulur, ucu yassılaştırılıp (sıkıştırma) kaynakla kapatılır */
  const dol = new THREE.Mesh(cylGeoX(r * 0.28, r * 0.28, 0.024, 10), M.metal);
  dol.position.set(L / 2 + 0.016, 0, c);
  const sik = new THREE.Mesh(pahliKutuGeo(0.008, r * 0.9, r * 0.16, r * 0.04), M.metal);
  sik.position.set(L / 2 + 0.031, 0, c);
  g.add(dol, sik);
  /* flanş vidaları: iki sıra, 40 mm adım */
  const nv = Math.max(2, Math.floor(L / 0.04));
  for (let i = 0; i < nv; i++) for (const e of [-1, 1]) {
    const v = civataBasi(THREE, M, 0.0025, { rondela: false, mat: M.koyuMetal });
    v.position.set(-L / 2 + (i + 0.5) * L / nv, e * (x0 + (fw - x0) * 0.6), tf);
    g.add(v);
  }
  /* kelepçe eyerleri: kanalın üstünden geçen omega şerit, iki yanda vidalı */
  const n = Math.max(0, Math.floor(L / kelepce) - 1);
  for (let i = 1; i <= n; i++) {
    const x = -L / 2 + i * L / (n + 1);
    const ey = new THREE.Mesh(cylGeoX(r * 1.18, r * 1.18, 0.008, 18, true, -Math.PI / 2, Math.PI), M.aluDark);
    ey.position.set(x, 0, c);
    ey.material = M.aluDark;
    g.add(ey);
  }
  return notla(g, 'Buharlaşma-yoğuşma çevrimiyle ısıyı pompasız taşır. Kanal ve flanş tek ekstrüzyondur: flanş ısıyı panele yayan temas yüzeyidir ve vidalanır; uçtaki sıkıştırılmış dolum borusu borunun bir kez doldurulup kapatıldığını söyler.');
}

/**
 * Radyatör paneli: petek panel, ön yüzde tek tek yapıştırılmış OSR karoları
 * (her karo biraz farklı yansır), kenar kanalı, arkada gömülü ısı boruları ve
 * toplayıcı, NH₃ giriş/çıkış bağlantıları, köşelerde titanyum esnek ayaklar.
 * Isı yalnız ışınımla atılır: yüzeyin beyaz/ayna olması bu yüzdendir.
 * Montaj yüzeyi z = 0 (esnek ayakların tabanı), ışınım yüzü +Z.
 */
export function radyatorPaneli(THREE, M, w, h, { boru = 4, kalinlik = 0.014, osrMap = null } = {}) {
  const g = new THREE.Group();
  const k = kalinlik, z0 = 0.045;                          // ayak yüksekliği: panel tabanı
  /* panel gövdesi + kenar kanalı */
  const govde = new THREE.Mesh(new THREE.BoxGeometry(w - 0.002, h - 0.002, k), M.aluDark);   // kenar kanalıyla aynı düzlemde z-çakışmasın
  govde.position.z = z0 + k / 2;
  g.add(govde);
  /* OSR karoları: 40 × 40 mm, 1 mm derz; tek InstancedMesh, karo başına ton farkı */
  const kr = 0.04, derz = 0.001, nx = Math.floor((w - 0.02) / kr), ny = Math.floor((h - 0.02) / kr);
  const karoMat = osrMap
    ? new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .08, metalness: .35 })
    : new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .08, metalness: .35 });
  const karo = new THREE.InstancedMesh(new THREE.BoxGeometry(kr - derz, kr - derz, 0.0006), karoMat, nx * ny);
  const mt = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), renk = new THREE.Color();
  let i = 0, hsh = 2166136261 >>> 0;
  for (let a = 0; a < nx; a++) for (let b = 0; b < ny; b++) {
    hsh ^= a * 31 + b * 977; hsh = Math.imul(hsh, 16777619) >>> 0;
    const t = (hsh % 1000) / 1000;
    /* yapıştırma eğimi: karolar tam düzlemsel değildir, yansıma karodan karoya oynar */
    e.set((t - 0.5) * 0.012, (((hsh >>> 10) % 1000) / 1000 - 0.5) * 0.012, 0); q.setFromEuler(e);   // euler-ok: küçük açılı rastgele eğim, sıra önemsiz
    mt.compose(new THREE.Vector3(-nx * kr / 2 + (a + 0.5) * kr, -ny * kr / 2 + (b + 0.5) * kr, z0 + k + 0.0003), q, new THREE.Vector3(1, 1, 1));
    karo.setMatrixAt(i, mt);
    karo.setColorAt(i, renk.setRGB(0.86 + t * 0.1, 0.89 + t * 0.08, 0.93 + t * 0.06));
    i++;
  }
  g.add(karo);
  for (const [dx, dy, ew, eh] of [[0, h / 2 - 0.004, w, 0.008], [0, -h / 2 + 0.004, w, 0.008], [w / 2 - 0.004, 0, 0.008, h], [-w / 2 + 0.004, 0, 0.008, h]]) {
    const kn = new THREE.Mesh(new THREE.BoxGeometry(ew, eh, k * 1.1), M.alu);
    kn.position.set(dx, dy, z0 + k / 2);
    g.add(kn);
  }
  /* arkada ısı boruları (X boyunca) ve bir uçta toplayıcı boru (Y boyunca) */
  for (let j = 0; j < boru; j++) {
    const b = isiBorusu(THREE, M, w * 0.84, { r: 0.0045, flans: 0.016, kelepce: w });
    b.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 0, -1));
    b.rotateZ(Math.PI);
    b.position.set(0, -h / 2 + (j + 0.5) * h / boru, z0);
    g.add(b);
  }
  const top = new THREE.Mesh(cylGeoY(0.007, 0.007, h * 0.92, 16), M.metal);
  top.position.set(-w * 0.45, 0, z0 - 0.009);
  g.add(top);
  /* NH₃ giriş/çıkış: toplayıcının iki ucunda B somunlu bağlantılar */
  for (const e2 of [-1, 1]) {
    const bs = new THREE.Mesh(cylGeoY(0.009, 0.009, 0.012, 6), M.koyuMetal);
    bs.position.set(-w * 0.45, e2 * (h * 0.46 + 0.006), z0 - 0.009);
    const uc = new THREE.Mesh(cylGeoY(0.0045, 0.0045, 0.03, 12), M.metal);
    uc.position.set(-w * 0.45, e2 * (h * 0.46 + 0.026), z0 - 0.009);
    g.add(bs, uc);
  }
  /* titanyum esnek ayaklar: ince bıçak + taban plakası + iki cıvata (ısıl genleşmeyi yutar) */
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const x = sx * w * 0.4, y = sy * h * 0.4;
    const bicak = new THREE.Mesh(pahliKutuGeo(0.03, 0.0025, z0 - 0.004, 0.0006), M.koyuMetal);
    bicak.position.set(x, y, 0.004 + (z0 - 0.004) / 2);
    const taban = new THREE.Mesh(pahliKutuGeo(0.04, 0.024, 0.004, 0.0008), M.metal);
    taban.position.set(x, y, 0.002);
    g.add(bicak, taban);
    for (const e2 of [-1, 1]) {
      const v = civataBasi(THREE, M, 0.004);
      v.position.set(x + e2 * 0.014, y, 0.004);
      g.add(v);
    }
  }
  return notla(g, 'Fazla ısıyı uzaya ışınımla atar; OSR karoları düşük soğurma–yüksek salım verir ve tek tek yapıştırılır. Arkadaki ısı boruları ısıyı yüzeye yayar, titanyum esnek ayaklar panelin ısıl genleşmesini yapıya aktarmadan yutar.');
}

/**
 * Isıtıcı yaması: yuvarlak köşeli Kapton folyo, içinde yılan iz (gölge
 * görünür), uçta lehim pabuçları, Kapton bantla sabitlenmiş termistör ve
 * yapıya bantlanarak kıvrılan iki kablo. Montaj yüzeyi z = 0.
 */
export function isiticiYamasi(THREE, M, w = 0.08, h = 0.05, { iz = 5 } = {}) {
  const g = new THREE.Group();
  const kapton = new THREE.MeshStandardMaterial({ color: 0xc98a2e, roughness: .35, metalness: .15 });
  const folyo = new THREE.Mesh(cekGeo(THREE, yuvarlakDikdortgen(THREE, w, h, Math.min(w, h) * 0.12), 0.0006), kapton);
  g.add(folyo);
  /* yılan iz: paralel kollar + uç dönüşler (folyonun altından gölge gibi görünür) */
  const kol = h * 0.78 / iz;
  for (let i = 0; i < iz; i++) {
    const y = -h * 0.39 + (i + 0.5) * kol;
    const s = new THREE.Mesh(new THREE.BoxGeometry(w * 0.78, kol * 0.3, 0.00012), M.bakir);
    s.position.set(-w * 0.03, y, 0.00066);
    g.add(s);
    if (i < iz - 1) {
      const d = new THREE.Mesh(new THREE.BoxGeometry(kol * 0.3, kol, 0.00012), M.bakir);
      d.position.set(-w * 0.03 + (i % 2 ? -1 : 1) * w * 0.39, y + kol / 2, 0.00066);
      g.add(d);
    }
  }
  /* lehim pabuçları + kablolar: yumuşak eğriyle yapı yüzeyinde kıvrılır */
  for (const e of [-1, 1]) {
    const p = new THREE.Mesh(new THREE.BoxGeometry(0.006, 0.004, 0.0005), M.metal);
    p.position.set(w / 2 - 0.004, e * 0.004, 0.0008);
    g.add(p);
    const yol = new THREE.CatmullRomCurve3([
      new THREE.Vector3(w / 2 - 0.004, e * 0.004, 0.0012), new THREE.Vector3(w / 2 + 0.012, e * 0.005, 0.0012),
      new THREE.Vector3(w / 2 + 0.03, e * 0.004 + 0.008, 0.0012), new THREE.Vector3(w / 2 + 0.055, e * 0.004 + 0.02, 0.0012)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(yol, 24, 0.0007, 8, false), e < 0 ? M.ikaz : M.black));
  }
  /* kablo bağlama bandı: kabloları yüzeye tutturan Kapton bant */
  const bant = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.016, 0.0003), kapton);
  bant.position.set(w / 2 + 0.03, 0.008, 0.002);
  bant.rotation.z = -0.5;
  /* termistör + üstünde Kapton bant kare */
  const termistor = new THREE.Mesh(cylGeoX(0.0012, 0.0012, 0.004, 10), M.black);
  termistor.position.set(-w * 0.18, h * 0.1, 0.0018);
  const tBant = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.01, 0.0003), new THREE.MeshStandardMaterial({ color: 0xd59a3c, roughness: .3, metalness: .1, transparent: true, opacity: .8 }));
  tBant.position.set(-w * 0.18, h * 0.1, 0.0032);
  g.add(bant, termistor, tBant);
  return notla(g, 'Ekipmanı alt sıcaklık sınırının üstünde tutar; termistör ısıtıcıyı açıp kapatan geri beslemedir. Kapton folyo yapıya yapıştırılır, kablolar bantla tutturulur — titreşimde lehim pabucuna yük binmez.');
}

/**
 * Akışkan hattı: noktalar boyunca yumuşak bükülmüş boru, iki uçta 37° havşalı
 * bağlantı (kovan + B somunu + nipel), aralıklı yastıklı P-kelepçeler (kulakçığı
 * −Z'ye, yani montaj yüzeyine bakar). noktalar: [[x, y, z], …] (en az iki).
 */
export function akiskanHatti(THREE, M, noktalar, { r = 0.004, rakor = true, kelepce = 0.18 } = {}) {
  const g = new THREE.Group();
  const p = (noktalar && noktalar.length >= 2 ? noktalar : [[0, 0, 0], [0.3, 0, 0]]).map(q => new THREE.Vector3(...q));
  const egri = new THREE.CatmullRomCurve3(p, false, 'centripetal', 0.2);
  const boy = egri.getLength();
  g.add(new THREE.Mesh(new THREE.TubeGeometry(egri, Math.max(24, Math.round(boy * 160)), r, 14, false), M.metal));
  const z = new THREE.Vector3(0, 0, 1);
  if (rakor) {
    for (const [u, isaret] of [[0, -1], [1, 1]]) {
      const t = egri.getTangentAt(u).multiplyScalar(isaret);
      const b = bSomunu(THREE, M, r);
      b.position.copy(egri.getPointAt(u));
      b.quaternion.setFromUnitVectors(z, t.normalize());
      g.add(b);
    }
  }
  const n = Math.max(0, Math.floor(boy / kelepce));
  for (let i = 1; i <= n; i++) {
    const u = i / (n + 1);
    const t = egri.getTangentAt(u).normalize();
    const k = new THREE.Group();
    /* yastık (lastik) + metal bant + iki kulakçık ve vida: borunun altına (−Z) iner */
    k.add(new THREE.Mesh(new THREE.TorusGeometry(r * 1.45, r * 0.42, 8, 20), M.conta));
    const bant = new THREE.Mesh(new THREE.TorusGeometry(r * 1.95, r * 0.14, 6, 20), M.metal);
    k.add(bant);
    const kul = new THREE.Mesh(new THREE.BoxGeometry(r * 1.2, r * 0.3, r * 2.6), M.metal);
    kul.position.set(0, -r * 1.95 - r * 1.2, 0);
    const vida = new THREE.Mesh(cylGeoZ(r * 0.55, r * 0.55, r * 1.4, 6), M.koyuMetal);
    vida.quaternion.setFromUnitVectors(z, new THREE.Vector3(0, -1, 0));
    vida.position.set(0, -r * 2.6, 0);
    k.add(kul, vida);
    /* yerel: halka düzlemi XY, kulakçık −Y. Dünyada: halka normali = teğet, kulakçık aşağı */
    const asagi = new THREE.Vector3(0, 0, -1).addScaledVector(t, t.z).normalize();
    if (asagi.lengthSq() < 1e-6) asagi.set(0, -1, 0);
    const yanY = asagi.clone().negate();
    const yanX = yanY.clone().cross(t).normalize();
    k.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(yanX, yanY, t));
    k.position.copy(egri.getPointAt(u));
    g.add(k);
  }
  return notla(g, 'İtki ya da soğutma akışkanını taşır; bükümler yumuşaktır (keskin köşe akışı keser ve boruyu inceltir). Uçlar 37° havşalı bağlantıyla birleşir, yastıklı P-kelepçeler titreşimde boruyu yapıya tutar.');
}

/**
 * Vana: işlenmiş gövde, montaj ayağı (4 cıvata), iki yanda kaynaklı boru ucu ve
 * havşalı bağlantı. tip 'kilit': çift bobinli solenoid (aç / kapa) ve konnektör.
 * tip 'dolum': dolum ağzı, emniyet telli kapak ve "uçuş öncesi sök" flaması.
 * Montaj yüzeyi z = 0, akış ekseni +X.
 */
export function vana(THREE, M, s = 1, { tip = 'kilit' } = {}) {
  const g = new THREE.Group();
  const zc = 0.02 * s;                                      // akış ekseni yüksekliği
  /* montaj ayağı */
  const ayak = new THREE.Mesh(pahliKutuGeo(0.058 * s, 0.04 * s, 0.004 * s, 0.0008 * s), M.aluDark);
  ayak.position.z = 0.002 * s;
  g.add(ayak);
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const v = civataBasi(THREE, M, 0.003 * s);
    v.position.set(x * 0.0235 * s, y * 0.0145 * s, 0.004 * s);
    g.add(v);
  }
  /* gövde: pahlı blok */
  const govde = new THREE.Mesh(pahliKutuGeo(0.036 * s, 0.028 * s, 0.03 * s, 0.003 * s), M.alu);
  govde.position.z = 0.004 * s + 0.015 * s;
  g.add(govde);
  /* boru uçları: kaynak boncuğu + boru + havşalı bağlantı */
  const r = 0.0032 * s;
  for (const e of [-1, 1]) {
    const boyun = new THREE.Mesh(cylGeoX(r * 1.8, r * 2.2, 0.006 * s, 16), M.alu);
    boyun.position.set(e * 0.021 * s, 0, zc);
    const boru = new THREE.Mesh(cylGeoX(r, r, 0.02 * s, 14), M.metal);
    boru.position.set(e * 0.034 * s, 0, zc);
    const kaynak = new THREE.Mesh(new THREE.TorusGeometry(r * 1.05, r * 0.25, 6, 16), M.koyuMetal);
    kaynak.position.set(e * 0.025 * s, 0, zc); kaynak.rotation.y = Math.PI / 2;
    const b = bSomunu(THREE, M, r);
    b.position.set(e * 0.044 * s, 0, zc);
    b.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(e, 0, 0));
    g.add(boyun, boru, kaynak, b);
  }
  if (tip === 'dolum') {
    /* dolum ağzı + kapak (tırtıllı) + emniyet teli + flama */
    const agiz = new THREE.Mesh(cylGeoZ(0.006 * s, 0.007 * s, 0.01 * s, 16), M.metal);
    agiz.position.z = 0.034 * s + 0.005 * s;
    const kapak = new THREE.Mesh(cylGeoZ(0.0095 * s, 0.0095 * s, 0.014 * s, 24), M.ikaz);
    kapak.position.z = 0.044 * s + 0.007 * s;
    const altigen = new THREE.Mesh(cylGeoZ(0.009 * s, 0.009 * s, 0.004 * s, 6), M.koyuMetal);
    altigen.position.z = 0.044 * s + 0.002 * s;
    g.add(agiz, kapak, altigen);
    /* emniyet teli: kapaktan gövdedeki deliğe çapraz giden ince tel */
    const tel = new THREE.CatmullRomCurve3([new THREE.Vector3(0.0095 * s, 0, 0.05 * s), new THREE.Vector3(0.016 * s, 0.006 * s, 0.04 * s), new THREE.Vector3(0.018 * s, 0.01 * s, 0.03 * s)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(tel, 12, 0.0004 * s, 5, false), M.metal));
    /* flama: kapağın kulağından ip, halka (kuşgözü) ve sarkan kırmızı kumaş şerit */
    /* ip gövdenin −Y yanına iner: flama rakorlara değmeden yan tarafta sarkar */
    const ip = new THREE.CatmullRomCurve3([new THREE.Vector3(0, -0.0095 * s, 0.056 * s), new THREE.Vector3(0, -0.02 * s, 0.06 * s), new THREE.Vector3(0.002 * s, -0.03 * s, 0.054 * s)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(ip, 12, 0.0006 * s, 6, false), M.white));
    const gozu = new THREE.Mesh(new THREE.TorusGeometry(0.0026 * s, 0.0007 * s, 6, 14), M.metal);
    gozu.position.set(0.002 * s, -0.031 * s, 0.051 * s);
    g.add(gozu);
    /* kumaş: iki parça, aşağı sarkarken hafif kıvrılır */
    const flama1 = new THREE.Mesh(new THREE.BoxGeometry(0.014 * s, 0.0006 * s, 0.03 * s), M.ikaz);
    flama1.position.set(0.004 * s, -0.032 * s, 0.035 * s); flama1.rotation.y = 0.12;
    const flama2 = new THREE.Mesh(new THREE.BoxGeometry(0.014 * s, 0.0006 * s, 0.015 * s), M.ikaz);
    flama2.position.set(0.0072 * s, -0.0335 * s, 0.0128 * s); flama2.rotation.set(0, -0.1, 0);
    const yazi = new THREE.Mesh(new THREE.BoxGeometry(0.009 * s, 0.0008 * s, 0.002 * s), M.white);
    yazi.position.set(0.0045 * s, -0.0328 * s, 0.042 * s);
    g.add(flama1, flama2, yazi);
  } else {
    /* çift bobin (aç / kapa): iki silindir gövde üstünde, ara bilezikle */
    for (let i = 0; i < 2; i++) {
      const bob = new THREE.Mesh(cylGeoZ(0.0125 * s, 0.0125 * s, 0.013 * s, 24), M.aluDark);
      bob.position.z = 0.034 * s + 0.0065 * s + i * 0.0145 * s;
      g.add(bob);
    }
    const bil = new THREE.Mesh(cylGeoZ(0.0132 * s, 0.0132 * s, 0.0015 * s, 24), M.metal);
    bil.position.z = 0.034 * s + 0.0138 * s;
    const kapak = new THREE.Mesh(cylGeoZ(0.009 * s, 0.0125 * s, 0.004 * s, 24), M.metal);
    kapak.position.z = 0.034 * s + 0.0292 * s;
    g.add(bil, kapak);
    /* konnektör: bobinin yanında, gövdeye dik */
    const kon = konnektorFisi(THREE, M, 0.006 * s, { kuyruk: 0.03 * s });
    kon.position.set(0, 0.019 * s, 0.045 * s);
    kon.rotation.z = -Math.PI / 2;                          // takma yüzü −Y (bobine), kablo +Y
    g.add(kon);
  }
  return notla(g, tip === 'dolum'
    ? 'Tankı yerde doldurup boşaltır; uçuşta kapalıdır. Kapak emniyet teliyle kilitlenir, kırmızı flama "uçuş öncesi sök" işaretidir.'
    : 'Hattı açıp kapatan kilit vanası: iki bobinden biri darbeyle açar, öteki kapatır; güç kesilince konumunu korur. Uçlar kaynaklı borudur, sızıntı yolu sayısını azaltır.');
}

/**
 * Dairesel konnektör fişi: kilitleme halkası (tırtıllı), arka kabuk, gerilim giderici, kablo.
 * Eşleşme yüzü +X'e bakar ve kökende durur; kablo -X yönünde çıkar.
 */
export function konnektorFisi(THREE, M, r = 0.012, { kuyruk = 0.08 } = {}) {
  const g = new THREE.Group();
  const halka = new THREE.Mesh(cylGeoX(r, r, r * 1.3, 24), M.connector);
  halka.position.x = -r * 0.65;
  g.add(halka);
  /* tırtıl: kilitleme halkasının kavranan yüzü */
  for (let i = 0; i < 12; i++) {
    const a = i * TAU / 12;
    const t = new THREE.Mesh(new THREE.BoxGeometry(r * 1.1, r * 0.12, r * 0.12), M.connector);
    t.position.set(-r * 0.65, Math.cos(a) * r, Math.sin(a) * r);
    t.rotation.x = a;
    g.add(t);
  }
  const kabuk = new THREE.Mesh(cylGeoX(r * 0.82, r * 0.6, r * 2.2, 18), M.aluDark);
  kabuk.position.x = -r * 2.4;
  g.add(kabuk);
  const cizme = new THREE.Mesh(cylGeoX(r * 0.55, r * 0.32, r * 2.4, 14), M.black);
  cizme.position.x = -r * 4.7;
  g.add(cizme);
  const kablo = new THREE.Mesh(cylGeoX(r * 0.3, r * 0.3, kuyruk, 10), M.kablo);
  kablo.position.x = -r * 5.9 - kuyruk / 2;
  g.add(kablo);
  return notla(g, 'Güç ve veriyi söküp takılabilir bağlar; kilitleme halkası titreşimde gevşemez, arka kabuk kablo ekranını gövdeye topraklar.');
}

/**
 * Topraklama örgüsü: kalaylı bakır yassı örgü (sarkan, yumuşak eğri), örgü
 * deseni, iki uçta kıvrık yüksük, halka pabuç ve rondelalı cıvata. Montaj z = 0.
 */
export function topraklamaOrgusu(THREE, M, uzunluk = 0.15, { en = 0.012, sarkma = 0.012 } = {}) {
  const g = new THREE.Group();
  const L = uzunluk, xA = -L / 2 + en * 1.2, xB = L / 2 - en * 1.2;
  /* sarkma: uçlar z ≈ 0,003, ortası yukarı kabarır (gevşek bırakılır: ısıl genleşme ve titreşim payı) */
  const yol = new THREE.CatmullRomCurve3([
    new THREE.Vector3(xA, 0, 0.003), new THREE.Vector3(xA + (xB - xA) * 0.25, 0, 0.003 + sarkma * 0.7),
    new THREE.Vector3(0, 0, 0.003 + sarkma), new THREE.Vector3(xA + (xB - xA) * 0.75, 0, 0.003 + sarkma * 0.7), new THREE.Vector3(xB, 0, 0.003)]);
  /* şerit: genişlik HEP Y'de, kalınlık eğrinin dik yönünde. ExtrudeGeometry'nin Frenet
     çatısı eğriliği sıfır olan uçlarda döner ve şerit dikleşip yüzeyin altına iniyordu. */
  const serit = (() => {
    const N = 60, poz = [], idx = [], kal = 0.0008;
    for (let i = 0; i <= N; i++) {
      const u = i / N, p = yol.getPointAt(u), tg = yol.getTangentAt(u);
      const dik = new THREE.Vector3(-tg.z, 0, tg.x).normalize();   // XZ düzleminde teğete dik, yukarı
      if (dik.z < 0) dik.negate();
      for (const [sy, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        poz.push(p.x + dik.x * kal * sz, sy * en / 2, p.z + dik.z * kal * sz);
      }
    }
    for (let i = 0; i < N; i++) for (let k = 0; k < 4; k++) {
      const a = i * 4 + k, b = i * 4 + (k + 1) % 4, c = a + 4, d = b + 4;
      idx.push(a, b, d, a, d, c);
    }
    idx.push(0, 2, 1, 0, 3, 2, N * 4, N * 4 + 1, N * 4 + 2, N * 4, N * 4 + 2, N * 4 + 3);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(poz, 3));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    return geo;
  })();
  const kalay = new THREE.MeshStandardMaterial({ color: 0xb8bcc2, roughness: .45, metalness: .85, side: THREE.DoubleSide });
  g.add(new THREE.Mesh(serit, kalay));
  /* örgü deseni: yüzeyde iki yöne eğik ince teller (tek InstancedMesh) */
  const n = Math.round(yol.getLength() / (en * 0.42));
  const tel = new THREE.InstancedMesh(new THREE.BoxGeometry(en * 0.48, en * 0.08, 0.0003), new THREE.MeshStandardMaterial({ color: 0x8e9399, roughness: .5, metalness: .8 }), n * 4);
  const mt = new THREE.Matrix4(), q = new THREE.Quaternion(), ust = new THREE.Vector3(), yan = new THREE.Vector3(0, 1, 0);
  let k = 0;
  for (let i = 0; i < n; i++) {
    const u = (i + 0.5) / n, p = yol.getPointAt(u), tg = yol.getTangentAt(u);
    ust.crossVectors(tg, yan).normalize().negate();
    if (ust.z < 0) ust.negate();
    for (const [dy, aci] of [[-en * 0.22, 0.6], [en * 0.22, -0.6], [-en * 0.22, -0.6], [en * 0.22, 0.6]]) {
      const yon = tg.clone().applyAxisAngle(ust, aci);
      const sag = ust.clone().cross(yon).normalize();
      q.setFromRotationMatrix(new THREE.Matrix4().makeBasis(yon, sag, ust));
      mt.compose(p.clone().addScaledVector(yan, dy).addScaledVector(ust, 0.00085 + (aci > 0 ? 0.0002 : 0)), q, new THREE.Vector3(1, 1, 1));
      tel.setMatrixAt(k++, mt);
    }
  }
  g.add(tel);
  for (const e of [-1, 1]) {
    const x = e > 0 ? xB : xA;
    /* kıvrık yüksük: örgü ucunu toplar */
    const yuk = new THREE.Mesh(pahliKutuGeo(en * 0.9, en * 1.1, 0.004, 0.0008), M.metal);
    yuk.position.set(x + e * en * 0.2, 0, 0.003);
    /* halka pabuç: dil + delikli halka, yüzeye oturur */
    const pab = new THREE.Mesh(halkaGeo(THREE, en * 0.32, en * 0.62, 0.0012, 24), M.bakir);
    pab.position.set(x + e * en * 1.0, 0, 0);
    const dil = new THREE.Mesh(new THREE.BoxGeometry(en * 0.6, en * 0.7, 0.0012), M.bakir);
    dil.position.set(x + e * en * 0.55, 0, 0.0006);
    const v = civataBasi(THREE, M, en * 0.4);
    v.position.set(x + e * en * 1.0, 0, 0.0012);
    g.add(yuk, pab, dil, v);
  }
  return notla(g, 'Yapı parçaları arasında elektrik sürekliliği sağlar: yük birikimini boşaltır, EMC için ortak referans verir. Örgü gevşek bırakılır (ısıl genleşme, titreşim), uçlar kıvrık yüksük ve halka pabuçla cıvatalanır.');
}

/**
 * L braketi: tek parçadan işlenmiş açılı profil (iç köşede radyüs), iki guse,
 * her kanatta rondelalı altıgen cıvatalar. Montaj yüzeyi z = 0, dikey kanat +Y.
 */
export function lBraket(THREE, M, w = 0.06, h = 0.05, t = 0.004, { vida = 2, guse = true } = {}) {
  const g = new THREE.Group();
  const rf = t * 1.5;
  /* L kesit (y, z düzleminde): şekil-x → Y, şekil-y → Z, çekme → X */
  const s = new THREE.Shape();
  s.moveTo(-h / 2, 0); s.lineTo(h / 2, 0); s.lineTo(h / 2, h); s.lineTo(h / 2 - t, h);
  s.lineTo(h / 2 - t, t + rf); s.absarc(h / 2 - t - rf, t + rf, rf, 0, -Math.PI / 2, true);
  s.lineTo(-h / 2, t); s.lineTo(-h / 2, 0);
  const geo = new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: true, bevelThickness: t * 0.12, bevelSize: t * 0.12, bevelSegments: 1, curveSegments: 8 });
  geo.translate(0, 0, -w / 2);
  geo.applyMatrix4(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0)));
  const profil = new THREE.Mesh(geo, M.alu);
  profil.position.z = t * 0.12;                             // pah kalınlığı: alt yüz z = 0
  g.add(profil);
  if (guse) {
    /* üçgen guse: tabana ve dikey kanada kaynaklı; kalınlık X boyunca */
    /* düz hipotenüslü üçgen; dik köşe, profilin iç radyüsüne yer açmak için kesik */
    const a = Math.min(h, w) * 0.62, kr = rf * 1.3;
    const sekil = new THREE.Shape(_V2(THREE, [[kr, 0], [a, 0], [0, a], [0, kr]]));
    const gGeo = new THREE.ExtrudeGeometry(sekil, { depth: t, bevelEnabled: false });
    gGeo.applyMatrix4(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0)));
    for (const x0 of [-w / 2 + t * 1.2, w / 2]) {
      const gs = new THREE.Mesh(gGeo, M.aluDark);
      gs.position.set(x0, h / 2 - t, t);
      g.add(gs);
    }
  }
  const d = Math.max(0.003, t * 0.9);
  for (let i = 0; i < vida; i++) {
    const x = -w / 2 + (i + 0.5) * w / vida;
    const v1 = civataBasi(THREE, M, d);
    v1.position.set(x, -h * 0.12, t + t * 0.12);
    g.add(v1);
    const v2 = civataBasi(THREE, M, d);
    v2.position.set(x, h / 2 - t, h * 0.62);
    v2.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, -1, 0));
    g.add(v2);
  }
  return notla(g, 'Ekipmanı panele dik bağlar. Tek parçadan işlenir: iç köşedeki radyüs gerilme yığılmasını keser, guseler fırlatma titreşiminde dikey kanadın eğilmesini önler.');
}

/**
 * Erişim paneli: yuvarlak köşeli takviye çerçevesi, contalı ve pahlı kapak,
 * çeyrek tur (Dzus) bağlantılar ve gömme çekme halkası.
 * Entegrasyonda içeriye ulaşmak için açılan yer — uçuşta açılmaz. Montaj z = 0.
 */
export function erisimPaneli(THREE, M, w = 0.2, h = 0.14, { vida = 12, tutamak: tut = true } = {}) {
  const g = new THREE.Group();
  const kc = 0.012, cer = 0.014;
  /* takviye çerçevesi: kapağın oturduğu dublör (ortası boş) */
  const dis = yuvarlakDikdortgen(THREE, w + 2 * cer, h + 2 * cer, kc + cer);
  dis.holes.push(yuvarlakDikdortgen(THREE, w - 0.006, h - 0.006, kc - 0.003));
  g.add(new THREE.Mesh(cekGeo(THREE, dis, 0.0018, 0.0004), M.aluDark));
  /* conta: kapak ile çerçeve arasındaki koyu fitil (gölge çizgisi) */
  const conta = yuvarlakDikdortgen(THREE, w + 0.003, h + 0.003, kc + 0.0015);
  conta.holes.push(yuvarlakDikdortgen(THREE, w - 0.004, h - 0.004, kc - 0.002));
  const ct = new THREE.Mesh(cekGeo(THREE, conta, 0.0021), M.conta);
  g.add(ct);
  /* kapak: pahlı plaka, çerçeveden 0,6 mm yüksek */
  const kapak = new THREE.Mesh(cekGeo(THREE, yuvarlakDikdortgen(THREE, w, h, kc), 0.0024, 0.0005), M.alu);
  kapak.position.z = 0.0002;
  g.add(kapak);
  /* çeyrek tur bağlantı: kubbeli baş + tornavida yarığı; çevrede eşit aralık */
  const bas = paylas('dzusBas', () => latheZ(_V2(THREE, [[0, 0.0016], [0.0028, 0.0012], [0.0042, 0.0004], [0.0045, 0], [0, 0]]), 20, null).geometry);
  const yarik = paylas('dzusYarik', () => new THREE.BoxGeometry(0.0062, 0.0009, 0.0008));
  const iw = w - 0.016, ih = h - 0.016, cevre = 2 * (iw + ih), adim = cevre / vida;
  for (let i = 0; i < vida; i++) {
    let d = i * adim + adim / 2, x, y;
    if (d < iw) { x = -iw / 2 + d; y = ih / 2; } else if ((d -= iw) < ih) { x = iw / 2; y = ih / 2 - d; }
    else if ((d -= ih) < iw) { x = iw / 2 - d; y = -ih / 2; } else { d -= iw; x = -iw / 2; y = -ih / 2 + d; }
    const b = new THREE.Mesh(bas, M.metal); b.position.set(x, y, 0.0026); g.add(b);
    const y2 = new THREE.Mesh(yarik, M.black); y2.position.set(x, y, 0.0026 + 0.0013); y2.rotation.z = (i * 0.7) % Math.PI; g.add(y2);
  }
  if (tut) {
    /* gömme çekme halkası: kapağa açılmış cep + menteşeli D halka */
    const cep = new THREE.Mesh(cekGeo(THREE, yuvarlakDikdortgen(THREE, w * 0.3, 0.018, 0.006), 0.0006), M.black);
    cep.position.set(0, -h * 0.2, 0.0024);
    const dHalka = new THREE.Mesh(new THREE.TorusGeometry(w * 0.11, 0.0014, 8, 24, Math.PI), M.metal);
    dHalka.position.set(0, -h * 0.2 + 0.004, 0.0034);
    dHalka.rotation.z = Math.PI;
    dHalka.scale.set(1, 0.45, 1);
    g.add(cep, dHalka);
  }
  /* uyarı etiketi: kapağın neden açılmayacağını söyleyen küçük plaka */
  const etk = new THREE.Mesh(new THREE.BoxGeometry(w * 0.34, 0.012, 0.0003), M.ikaz);
  etk.position.set(0, h * 0.25, 0.00255);
  g.add(etk);
  return notla(g, 'Entegrasyonda içeriye ulaşmak için sökülen kapak. Çeyrek tur bağlantılar takımsız sökülür, conta toz ve ışık sızmasını keser; çerçeve (dublör) kesilen sacın kaybettiği dayanımı geri verir.');
}

/**
 * Güneş sensörü: iki kulaklı montaj flanşı (rondelalı cıvatalar), siyah
 * anodize gövde, örtü camı ve üstünde yarık maskesi, cam çevresinde ışık
 * kenarı, yan konnektör. Montaj yüzeyi z = 0.
 */
export function gunesSensoru(THREE, M, s = 1) {
  const g = new THREE.Group();
  const fl = new THREE.Mesh(pahliKutuGeo(0.07 * s, 0.044 * s, 0.004 * s, 0.001 * s), M.aluDark);
  fl.position.z = 0.002 * s;
  g.add(fl);
  for (const x of [-1, 1]) {
    const v = civataBasi(THREE, M, 0.003 * s);
    v.position.set(x * 0.03 * s, 0, 0.004 * s);
    g.add(v);
  }
  const govde = new THREE.Mesh(pahliKutuGeo(0.044 * s, 0.044 * s, 0.022 * s, 0.003 * s), M.black);
  govde.position.z = 0.004 * s + 0.011 * s;
  g.add(govde);
  /* ışık kenarı: camın çevresinde ince yükseltilmiş çerçeve (eğik ışığı keser) */
  const ker = yuvarlakDikdortgen(THREE, 0.038 * s, 0.038 * s, 0.003 * s);
  ker.holes.push(yuvarlakDikdortgen(THREE, 0.031 * s, 0.031 * s, 0.002 * s));
  const kenar = new THREE.Mesh(cekGeo(THREE, ker, 0.003 * s), M.koyuMetal);
  kenar.position.z = 0.026 * s;
  g.add(kenar);
  const cam = new THREE.Mesh(new THREE.BoxGeometry(0.03 * s, 0.03 * s, 0.0015 * s), new THREE.MeshStandardMaterial({ color: 0x24394d, roughness: .03, metalness: .6 }));
  cam.position.z = 0.0265 * s;
  g.add(cam);
  /* yarık maskesi: altın kaplı ince plaka, ortasında yarık (iki parça) */
  for (const e of [-1, 1]) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(0.028 * s, 0.0125 * s, 0.0004 * s), M.gold);
    m.position.set(0, e * 0.0075 * s, 0.0275 * s);
    g.add(m);
  }
  const kon = konnektorFisi(THREE, M, 0.005 * s, { kuyruk: 0.04 * s });
  kon.rotation.z = -Math.PI / 2;                            // takma yüzü −Y (gövdeye), kablo +Y
  kon.position.set(0, 0.022 * s + 0.003 * s, 0.013 * s);
  g.add(kon);
  return notla(g, 'Güneş yönünü ölçer: yarık maskesi gelen ışığı dedektör üzerinde bir konuma çevirir. Güvenli kipte yönelimin dayanağıdır; ışık kenarı eğik gelen yansımayı keser.');
}

/* ══ detay seti 2 (2026-10-01): yönelim, ayırma, RF, basınç ══════════════
 * Hepsi aynı sözleşme: montaj yüzeyi z = 0, uzun eksen +X, notes.why. */

/** Dört köşesinde vida başı olan taban plakası (z = 0 … t). */
function tabanPlakasi(THREE, M, w, h, t, mat = M.aluDark, kenar = 0.006) {
  const g = new THREE.Group();
  const p = new THREE.Mesh(pahliKutuGeo(w, h, t, Math.min(t * 0.4, 0.0015)), mat);
  p.position.z = t / 2;
  g.add(p);
  const bas = paylas(`tabanVida:${t}`, () => cylGeoZ(0.0028, 0.0028, 0.0016, 8));
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const v = new THREE.Mesh(bas, M.metal);
    v.position.set(x * (w / 2 - kenar), y * (h / 2 - kenar), t + 0.0008);
    g.add(v);
  }
  return g;
}

/**
 * Yıldız izleyici: izostatik üç ayak üstünde optik başlık (frezelenmiş gövde,
 * kapak vidaları), mercek tüpü, konik perde (kanatçıklı, `baffle`) ve konnektör.
 * Montaj yüzeyi z = 0, görüş ekseni +Z.
 */
export function yildizIzleyici(THREE, M, s = 1) {
  const g = new THREE.Group();
  /* izostatik ayaklar: üç bıçak + taban plakaları */
  for (let i = 0; i < 3; i++) {
    const a = i * TAU / 3 + Math.PI / 2;
    const p = new THREE.Vector3(Math.cos(a) * 0.046 * s, Math.sin(a) * 0.046 * s, 0);
    const pl = new THREE.Mesh(pahliKutuGeo(0.024 * s, 0.016 * s, 0.003 * s, 0.0006 * s), M.koyuMetal);
    pl.position.copy(p).setZ(0.0015 * s); pl.rotation.z = a;
    const bicak = new THREE.Mesh(pahliKutuGeo(0.018 * s, 0.003 * s, 0.014 * s, 0.0005 * s), M.koyuMetal);
    bicak.position.copy(p).multiplyScalar(0.88).setZ(0.003 * s + 0.007 * s); bicak.rotation.z = a + Math.PI / 2;
    const v = civataBasi(THREE, M, 0.003 * s);
    v.position.copy(p).addScaledVector(new THREE.Vector3(Math.cos(a), Math.sin(a), 0), 0.006 * s).setZ(0.003 * s);
    g.add(pl, bicak, v);
  }
  /* optik başlık */
  const z0 = 0.017 * s;
  const govde = new THREE.Mesh(pahliKutuGeo(0.085 * s, 0.085 * s, 0.045 * s, 0.004 * s), M.koyuMetal);
  govde.position.z = z0 + 0.0225 * s;
  g.add(govde);
  const kapak = new THREE.Mesh(pahliKutuGeo(0.078 * s, 0.078 * s, 0.004 * s, 0.001 * s), M.aluDark);
  kapak.position.z = z0 + 0.047 * s;
  g.add(kapak);
  for (let i = 0; i < 8; i++) {
    const a = i * TAU / 8 + Math.PI / 8;
    const v = civataBasi(THREE, M, 0.0025 * s, { rondela: false, mat: M.metal });
    v.position.set(Math.cos(a) * 0.034 * s, Math.sin(a) * 0.034 * s, z0 + 0.049 * s);
    g.add(v);
  }
  /* mercek tüpü + ön mercek (koyu cam) */
  const tup = new THREE.Mesh(cylGeoZ(0.022 * s, 0.024 * s, 0.018 * s, 40), M.black);
  tup.position.z = z0 + 0.049 * s + 0.009 * s;
  const mercek = new THREE.Mesh(cylGeoZ(0.018 * s, 0.018 * s, 0.0015 * s, 40), new THREE.MeshStandardMaterial({ color: 0x1f3446, roughness: .03, metalness: .6 }));
  mercek.position.z = z0 + 0.067 * s;
  g.add(tup, mercek);
  /* perde */
  const L = 0.09 * s;
  const prd = baffle(THREE, M, 0.028 * s, L);
  prd.position.z = z0 + 0.067 * s + L / 2;
  g.add(prd);
  /* konnektör: başlığın yanından çıkar */
  const kon = konnektorFisi(THREE, M, 0.006 * s, { kuyruk: 0.05 * s });
  kon.position.set(-0.043 * s - 0.002 * s, 0, z0 + 0.02 * s);
  g.add(kon);
  return notla(g, 'Yıldız alanını görüntüleyip kataloğa eşler; ark-saniye düzeyinde yönelim verir. Perde Güneş ve Dünya ışığının optiğe sızmasını önler, izostatik ayaklar yapının ısıl gerilmesini optiğe geçirmez.');
}

/**
 * Manyetik tork çubuğu: ferromanyetik çekirdek, bakır sargı (sarım halkaları), uç kapakları,
 * iki montaj eyeri. Uzun eksen +X, montaj yüzeyi z = 0.
 */
export function torkCubugu(THREE, M, L = 0.3, r = 0.011) {
  const g = new THREE.Group(), z = r + 0.006;
  const cekirdek = new THREE.Mesh(cylGeoX(r * 0.5, r * 0.5, L, 16), M.koyuMetal);
  cekirdek.position.z = z;
  g.add(cekirdek);
  const sargiL = L * 0.72;
  const sargi = new THREE.Mesh(cylGeoX(r, r, sargiL, 24), M.bakir);
  sargi.position.z = z;
  g.add(sargi);
  /* sarım katmanları: sargının üstünde ince halkalar — düz bakır silindirden ayırır */
  const halka = paylas(`sarim:${r}`, () => cylGeoX(r * 1.04, r * 1.04, sargiL / 60, 20));
  for (let i = 0; i < 24; i++) {
    const h = new THREE.Mesh(halka, M.connector);
    h.position.set(-sargiL / 2 + (i + 0.5) * sargiL / 24, 0, z);
    g.add(h);
  }
  for (const e of [-1, 1]) {
    const kapak = new THREE.Mesh(cylGeoX(r * 1.15, r * 1.15, 0.008, 24), M.aluDark);
    kapak.position.set(e * sargiL / 2, 0, z);
    g.add(kapak);
    const eyer = new THREE.Mesh(new THREE.BoxGeometry(0.018, r * 2.6, z), M.alu);
    eyer.position.set(e * (L / 2 - 0.02), 0, z / 2);
    g.add(eyer);
  }
  return notla(g, 'Sargıdan geçen akım manyetik dipol üretir; Dünya alanıyla tork verir. Reaksiyon tekerleklerinde biriken momentumu itici yakmadan boşaltır.');
}

/**
 * Marman kelepçe bandı: iki arayüz halkası (konik flanşlı), aralarını saran
 * V pabuçlar (segmentli), dıştaki çelik bant, iki birleşim noktasında T-cıvata,
 * muylu blokları, ayırma yayları ve birinde piroteknik cıvata kesici.
 * Montaj yüzeyi z = 0 (alt arayüz halkasının tabanı).
 */
export function marmanKelepcesi(THREE, M, R = 0.3, { yukseklik = 0.03 } = {}) {
  const g = new THREE.Group(), h = yukseklik, V = THREE.Vector2;
  const zJ = h * 1.2;                                     // birleşim düzlemi (iki halkanın buluştuğu yer)
  /* arayüz halkaları: alttaki fırlatıcı adaptörü, üstteki uydu adaptörü; uçta konik flanş */
  const altK = [new V(R - 0.03, 0), new V(R - 0.006, 0), new V(R - 0.006, zJ - h * 0.42), new V(R + 0.004, zJ - h * 0.08), new V(R + 0.004, zJ), new V(R - 0.03, zJ), new V(R - 0.03, 0)];
  g.add(new THREE.Mesh(keskinLathe(THREE, altK.map(v => [v.x, v.y]), 96), M.aluDark));
  const ustK = [new V(R - 0.03, zJ), new V(R + 0.004, zJ), new V(R + 0.004, zJ + h * 0.08), new V(R - 0.006, zJ + h * 0.42), new V(R - 0.006, zJ + h * 1.6), new V(R - 0.03, zJ + h * 1.6), new V(R - 0.03, zJ)];
  g.add(new THREE.Mesh(keskinLathe(THREE, ustK.map(v => [v.x, v.y]), 96), M.alu));
  /* V pabuçlar: 24 segment, her biri halkaların iki konik yüzünü kavrar */
  const bosluk = 0.11, ns = 12;                            // her yarıda 12 pabuç
  const pK = [new V(R + 0.004, zJ - h * 0.5), new V(R + 0.014, zJ - h * 0.5), new V(R + 0.014, zJ + h * 0.5), new V(R + 0.004, zJ + h * 0.5), new V(R + 0.0, zJ + h * 0.12), new V(R + 0.0, zJ - h * 0.12), new V(R + 0.004, zJ - h * 0.5)];
  const pAci = (Math.PI - bosluk) / ns;
  const pabuc = latheZYonlu(pK, 4, M.metal, PHI_Z.sag, pAci * 0.72).geometry;   // pabuçlar arası açıklık görünür
  for (const yari of [0, Math.PI]) {
    for (let i = 0; i < ns; i++) {
      const m = new THREE.Mesh(pabuc, M.metal);
      /* PHI_Z.sag = −Y yönü; pabuç dizisi yarının ortasından çevrilir */
      m.rotation.z = yari + (i - (ns - 1) / 2) * pAci;
      g.add(m);
    }
  }
  /* çelik bant: pabuçların dışında, iki yarım şerit */
  /* bant pabuçlardan dar: pabuçların üst ve alt kenarı bandın iki yanından taşar */
  const bK = [new V(R + 0.014, zJ - h * 0.22), new V(R + 0.0162, zJ - h * 0.22), new V(R + 0.0162, zJ + h * 0.22), new V(R + 0.014, zJ + h * 0.22), new V(R + 0.014, zJ - h * 0.22)];
  for (const yon of [PHI_Z.sag, PHI_Z.sol]) g.add(latheZYonlu(bK, 96, M.koyuMetal, yon, Math.PI - bosluk * 0.7));
  /* birleşimler (±X): bant uçlarında muylu blokları, T-cıvata, somun, ayırma yayı */
  for (const a of [0, Math.PI]) {
    const p = new THREE.Group();
    p.position.set(Math.cos(a) * (R + 0.026), Math.sin(a) * (R + 0.026), zJ);
    p.rotation.z = a + Math.PI / 2;                         // yerel X = teğet
    const civata = new THREE.Mesh(cylGeoX(0.005, 0.005, 0.085, 12), M.metal);
    p.add(civata);
    for (const e of [-1, 1]) {
      const blok = new THREE.Mesh(pahliKutuGeo(0.016, 0.022, h * 0.9, 0.002), M.aluDark);
      blok.position.x = e * 0.02;
      const muylu = new THREE.Mesh(cylGeoZ(0.006, 0.006, h * 1.1, 14), M.metal);
      muylu.position.x = e * 0.02;
      const somun = new THREE.Mesh(cylGeoX(0.0085, 0.0085, 0.008, 6), M.koyuMetal);
      somun.position.x = e * 0.033;
      const yay = new THREE.Mesh(cylGeoX(0.0075, 0.0075, 0.006, 14), M.gold);
      yay.position.x = e * 0.042;
      p.add(blok, muylu, somun, yay);
    }
    if (a === 0) {
      /* piroteknik cıvata kesici: gövde + iki başlatıcı (NSI) + kablo */
      const kesici = new THREE.Mesh(pahliKutuGeo(0.014, 0.018, 0.02, 0.0015), M.koyuMetal);
      kesici.position.set(0, -0.012, 0);
      const nsi = new THREE.Mesh(cylGeoY(0.004, 0.004, 0.012, 12), M.ikaz);
      nsi.position.set(0, -0.026, 0);
      p.add(kesici, nsi);
    }
    g.add(p);
  }
  return notla(g, 'Uyduyu fırlatıcıya bağlayan V kesitli kelepçe: pabuçlar iki arayüz halkasının konik yüzlerini kavrar, çelik bant onları T-cıvatayla sıkar. Piroteknik kesici cıvatayı kesince yaylar bandı açar ve halkalar ayrılır.');
}

/**
 * Piroteknik ayırma somunu: üç cıvatalı flanş, altıgen düzlüklü gövde, üstten
 * giren ayırma cıvatası (dişli uç + cıvata yakalayıcı kap), gövdenin iki yanında
 * çift başlatıcı (NSI: dişli gövde + altıgen + konnektör) ve kıvrılan kabloları.
 * Montaj yüzeyi z = 0.
 */
export function ayirmaSomunu(THREE, M, s = 1) {
  const g = new THREE.Group();
  const flans = new THREE.Mesh(cylGeoZ(0.032 * s, 0.032 * s, 0.006 * s, 3), M.aluDark);
  flans.position.z = 0.003 * s;                             // üç kenarlı: köşeler −90°, 30°, 150°
  g.add(flans);
  for (let i = 0; i < 3; i++) {
    const a = i * TAU / 3 + Math.PI / 6;
    const v = civataBasi(THREE, M, 0.004 * s);
    v.position.set(Math.cos(a) * 0.019 * s, Math.sin(a) * 0.019 * s, 0.006 * s);
    g.add(v);
  }
  /* gövde: alt silindir + altıgen anahtar yüzü + üst boyun */
  const alt = new THREE.Mesh(cylGeoZ(0.017 * s, 0.018 * s, 0.022 * s, 32), M.alu);
  alt.position.z = 0.006 * s + 0.011 * s;
  const hex = new THREE.Mesh(cylGeoZ(0.02 * s, 0.02 * s, 0.012 * s, 6), M.alu);
  hex.position.z = 0.028 * s + 0.006 * s;
  const boyun = new THREE.Mesh(cylGeoZ(0.011 * s, 0.014 * s, 0.008 * s, 32), M.metal);
  boyun.position.z = 0.04 * s + 0.004 * s;
  g.add(alt, hex, boyun);
  /* ayırma cıvatası: dişli uç (diş halkaları) + cıvata yakalayıcı kap */
  const civ = new THREE.Mesh(cylGeoZ(0.006 * s, 0.006 * s, 0.022 * s, 16), M.metal);
  civ.position.z = 0.048 * s + 0.011 * s;
  g.add(civ);
  for (let i = 0; i < 8; i++) {
    const d = new THREE.Mesh(paylas(`ayrDis:${s}`, () => halkaGeo(THREE, 0.0058 * s, 0.0066 * s, 0.0006 * s, 16)), M.aluDark);
    d.position.z = (0.05 + i * 0.0018) * s;
    g.add(d);
  }
  const kap = new THREE.Mesh(cylGeoZ(0.013 * s, 0.013 * s, 0.014 * s, 32), M.koyuMetal);
  kap.position.z = 0.07 * s + 0.007 * s;
  const kapUst = new THREE.Mesh(kureGeoZ(0.013 * s, 24, 10, 0, TAU, 0, Math.PI / 2), M.koyuMetal);
  kapUst.position.z = 0.084 * s;
  g.add(kap, kapUst);
  /* çift NSI: gövdenin iki yanında, hafif aşağı eğik */
  for (const e of [-1, 1]) {
    const nsi = new THREE.Group();
    const govdeN = new THREE.Mesh(cylGeoX(0.0055 * s, 0.0055 * s, 0.012 * s, 16), M.metal);
    govdeN.position.x = 0.006 * s;
    const hexN = new THREE.Mesh(cylGeoX(0.0075 * s, 0.0075 * s, 0.005 * s, 6), M.metal);
    hexN.position.x = 0.014 * s;
    const kon = new THREE.Mesh(cylGeoX(0.0065 * s, 0.0065 * s, 0.012 * s, 20), M.ikaz);
    kon.position.x = 0.0225 * s;
    nsi.add(govdeN, hexN, kon);
    nsi.position.set(e * 0.016 * s, 0, 0.018 * s);
    nsi.rotation.z = e > 0 ? 0 : Math.PI;
    g.add(nsi);
    const yol = new THREE.CatmullRomCurve3([new THREE.Vector3(e * 0.044 * s, 0, 0.018 * s), new THREE.Vector3(e * 0.056 * s, 0, 0.014 * s), new THREE.Vector3(e * 0.064 * s, 0.01 * s, 0.006 * s), new THREE.Vector3(e * 0.07 * s, 0.03 * s, 0.004 * s)]);
    g.add(new THREE.Mesh(new THREE.TubeGeometry(yol, 20, 0.0022 * s, 8, false), M.kablo));
  }
  return notla(g, 'Ateşleme sinyaliyle somun segmentleri açılır ve cıvata serbest kalır; yakalayıcı kap fırlayan cıvatayı tutar. İki başlatıcı (NSI) tek arızaya karşı yedektir; kırmızı konnektör kapağı piroteknik hattı işaretler.');
}

/**
 * Yaylı açılma menteşesi (güneş paneli): sabit yaprak (z = 0'a vidalı) ve
 * `aci` kadar açık hareketli yaprak, iç içe geçen yuvalar ve mil, mile geçmiş
 * burulma yayı (iki bacağı yapraklara basar), bir uçta dönel sönümleyici,
 * diğer uçta son konum durdurucusu ve kilit mandalı. Eksen +X.
 */
export function yayliMentese(THREE, M, w = 0.08, { aci = 0.6 } = {}) {
  const g = new THREE.Group(), t = 0.004, d = 0.05, rm = 0.007, zE = rm * 1.5 + 0.0006;   // sönümleyici (1,5·rm) yüzeyin altına inmesin
  const nk = 4, kL = (w * 0.62) / nk, x0 = -w * 0.31;
  /* sabit yaprak (−Y) + vidaları */
  const taban = new THREE.Mesh(pahliKutuGeo(w, d, t, 0.0008), M.alu);
  taban.position.set(0, -d / 2 - rm * 0.4, t / 2);
  g.add(taban);
  for (const x of [-w / 3, 0, w / 3]) {
    const v = civataBasi(THREE, M, 0.003);
    v.position.set(x, -d * 0.62, t);
    g.add(v);
  }
  /* hareketli yaprak: eksen etrafında `aci` kadar kalkık (+Y yönüne uzanır) */
  const kol = new THREE.Group();
  kol.position.set(0, 0, zE);
  kol.rotation.x = aci;                                     // açılma açısı (rad); 0 = düz açık
  const yaprak = new THREE.Mesh(pahliKutuGeo(w, d, t, 0.0008), M.aluDark);
  yaprak.position.set(0, d / 2 + rm * 0.4, -zE + t / 2);
  kol.add(yaprak);
  for (const x of [-w / 3, 0, w / 3]) {
    const v = civataBasi(THREE, M, 0.003);
    v.position.set(x, d * 0.62, -zE + t);
    kol.add(v);
  }
  g.add(kol);
  /* yuvalar: sırayla sabit / hareketli */
  for (let i = 0; i < nk; i++) {
    const y = new THREE.Mesh(cylGeoX(rm, rm, kL - 0.0006, 24), i % 2 ? M.aluDark : M.alu);
    y.position.set(x0 + kL * (i + 0.5), 0, zE);
    g.add(y);
  }
  const mil = new THREE.Mesh(cylGeoX(rm * 0.35, rm * 0.35, w * 0.98, 12), M.metal);
  mil.position.z = zE;
  g.add(mil);
  /* burulma yayı: yuvaların yanında mil üstünde sargı + iki düz bacak */
  const xs0 = x0 + w * 0.64, n = 6, r = rm * 0.95, pts = [];
  for (let i = 0; i <= n * 24; i++) { const a = i / 24 * TAU; pts.push(new THREE.Vector3(xs0 + i / (n * 24) * 0.012, Math.cos(a) * r, zE + Math.sin(a) * r)); }
  g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n * 24, 0.0009, 6), M.metal));
  g.add(cubuk(THREE, new THREE.Vector3(xs0, -r, zE), new THREE.Vector3(xs0, -d * 0.5, t + 0.001), 0.0009, M.metal, 6));
  const bacak2 = cubuk(THREE, new THREE.Vector3(0, -r * 0, -r), new THREE.Vector3(0, d * 0.5, -zE + t + 0.001), 0.0009, M.metal, 6);
  bacak2.position.x += xs0 + 0.012;
  kol.add(bacak2);
  /* dönel sönümleyici: hareketli uçta kanatlı silindir */
  const son = new THREE.Mesh(cylGeoX(rm * 1.5, rm * 1.5, 0.012, 24), M.koyuMetal);
  son.position.set(-w / 2 + 0.002, 0, zE);
  const sonKapak = new THREE.Mesh(cylGeoX(rm * 1.1, rm * 1.5, 0.003, 24), M.metal);
  sonKapak.position.set(-w / 2 - 0.006, 0, zE);
  g.add(son, sonKapak);
  /* son konum durdurucusu + kilit mandalı (sabit yaprak üzerinde) */
  const dur = new THREE.Mesh(pahliKutuGeo(0.01, 0.012, 0.012, 0.001), M.koyuMetal);
  dur.position.set(w / 2 - 0.008, -0.012, t + 0.006);
  const mandal = new THREE.Mesh(pahliKutuGeo(0.004, 0.016, 0.008, 0.0006), M.gold);
  mandal.position.set(w / 2 - 0.016, -0.01, t + 0.004);
  g.add(dur, mandal);
  return notla(g, 'Güneş paneli açılma menteşesi: burulma yayı paneli açar, dönel sönümleyici açılma hızını keser (uç darbesi yapıyı yormaz), son konumda durdurucuya dayanır ve mandal kilitler.');
}

/**
 * P kelepçe: alüminyum bant (P biçimi), içinde lastik yastık, kulakçık ve
 * rondelalı cıvata; kelepçenin tuttuğu kısa kablo demeti. Montaj yüzeyi z = 0.
 */
export function pKelepce(THREE, M, r = 0.01, { kablo = true } = {}) {
  const g = new THREE.Group(), t = 0.0012, z = r + t + 0.002;
  /* bant: 315°'lik halka; açık uçlar kulakçığa iner. Geometri döndürülür (nesne değil):
     nesne döndürülürse sınır kutusu kabaca hesaplanır ve halka yüzeyin altına taşmış görünür */
  const halkaG = new THREE.TorusGeometry(r + t * 1.6, t, 8, 48, Math.PI * 1.75);
  halkaG.rotateZ(Math.PI * 0.625); halkaG.rotateY(Math.PI / 2);
  halkaG.scale(4.5, 1, 1);                                   // bant genişliği (X) ≈ 11 mm
  const halka = new THREE.Mesh(halkaG, M.alu);
  halka.position.z = z;
  g.add(halka);
  const yastik = new THREE.Mesh(cylGeoX(r + 0.0004, r + 0.0004, 0.013, 32, true), M.conta);
  yastik.material = yastik.material.clone(); yastik.material.side = THREE.DoubleSide;
  yastik.position.z = z;
  g.add(yastik);
  for (const e of [-1, 1]) {
    const dudak = new THREE.Mesh(new THREE.TorusGeometry(r + 0.0006, 0.0008, 6, 32), M.conta);
    dudak.position.set(e * 0.0068, 0, z); dudak.rotation.y = Math.PI / 2;
    g.add(dudak);
  }
  /* kulakçık: iki kat bant (üst üste) + delik + cıvata */
  const dil = new THREE.Mesh(pahliKutuGeo(0.011, r * 2.2, t * 2, t * 0.4), M.alu);
  dil.position.set(0, r * 1.25, t);
  g.add(dil);
  const v = civataBasi(THREE, M, 0.004);
  v.position.set(0, r * 1.7, 2 * t);
  g.add(v);
  if (kablo) {
    const demet = new THREE.Mesh(cylGeoX(r * 0.92, r * 0.92, 0.05, 24), M.kablo);
    demet.position.z = z;
    g.add(demet);
  }
  return notla(g, 'Kablo demetini ya da boruyu yapıya sabitler; lastik yastık titreşimde yalıtımın aşınmasını önler. Aralık, demetin fırlatma yükünde salınmayacağı uzunluktan seçilir.');
}

/**
 * SMA koaksiyel bağlantı: 4 delikli flanşlı panel jakı, üstüne takılı fiş
 * (altıgen bağlantı somunu, 8 mm), fişten çıkıp 90° bükülen yarı-rijit bakır
 * kablo. Montaj yüzeyi z = 0.
 */
export function smaKonnektor(THREE, M, s = 1) {
  const g = new THREE.Group(), a = 0.0127 * s;
  const flans = new THREE.Mesh(pahliKutuGeo(a, a, 0.0016 * s, 0.0004 * s), M.gold);
  flans.position.z = 0.0008 * s;
  g.add(flans);
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const v = civataBasi(THREE, M, 0.0018 * s, { rondela: false, mat: M.metal });
    v.position.set(x * a * 0.34, y * a * 0.34, 0.0016 * s);
    g.add(v);
  }
  /* jak gövdesi + dış diş */
  const govde = new THREE.Mesh(cylGeoZ(0.0032 * s, 0.0032 * s, 0.006 * s, 20), M.gold);
  govde.position.z = 0.0016 * s + 0.003 * s;
  g.add(govde);
  const dis = paylas(`smaDis:${s}`, () => halkaGeo(THREE, 0.003 * s, 0.0035 * s, 0.0004 * s, 20));
  for (let i = 0; i < 5; i++) { const r = new THREE.Mesh(dis, M.gold); r.position.z = (0.0022 + i * 0.0009) * s; g.add(r); }
  /* takılı fiş: altıgen bağlantı somunu + gövde */
  const somun = new THREE.Mesh(cylGeoZ(0.0046 * s, 0.0046 * s, 0.0045 * s, 6), M.gold);
  somun.position.z = 0.0076 * s + 0.0022 * s;
  const fgovde = new THREE.Mesh(cylGeoZ(0.0026 * s, 0.003 * s, 0.006 * s, 18), M.gold);
  fgovde.position.z = 0.0076 * s + 0.0045 * s + 0.003 * s;
  g.add(somun, fgovde);
  /* yarı-rijit kablo: fişten yukarı çıkar, 90° bükülür, +X boyunca uzanır */
  const z0 = 0.0076 * s + 0.0045 * s + 0.006 * s, rb = 0.006 * s;
  const yol = new THREE.CurvePath();
  yol.add(new THREE.LineCurve3(new THREE.Vector3(0, 0, z0), new THREE.Vector3(0, 0, z0 + 0.004 * s)));
  const bk = [];
  for (let i = 0; i <= 8; i++) { const f = (i / 8) * Math.PI / 2; bk.push(new THREE.Vector3(rb - Math.cos(f) * rb, 0, z0 + 0.004 * s + Math.sin(f) * rb)); }
  yol.add(new THREE.CatmullRomCurve3(bk));
  yol.add(new THREE.LineCurve3(new THREE.Vector3(rb, 0, z0 + 0.004 * s + rb), new THREE.Vector3(rb + 0.032 * s, 0, z0 + 0.004 * s + rb)));
  g.add(new THREE.Mesh(new THREE.TubeGeometry(yol, 48, 0.0018 * s, 12, false), M.bakir));
  return notla(g, 'RF sinyalini koaksiyel kabloya geçirir: dişli bağlantı titreşimde gevşemez, 50 Ω empedans geçişte korunur. Yarı-rijit kablo bükülerek döşenir, bükülme yarıçapı kablo çapının birkaç katıdır.');
}

/**
 * Yama anten: toprak düzlemi, dielektrik taban, bakır yama, besleme noktası, kenar vidaları.
 * Yama kenarı ≈ yarım dalga boyu / √εr (boyutlar parametre).
 */
export function yamaAnten(THREE, M, L = 0.06, { taban = 0.12, h = 0.003 } = {}) {
  const g = tabanPlakasi(THREE, M, taban, taban, 0.0015, M.alu, 0.007);
  const dielektrik = new THREE.Mesh(new THREE.BoxGeometry(taban - 0.04, taban - 0.04, h), M.white);
  dielektrik.position.z = 0.0015 + h / 2;
  g.add(dielektrik);
  const yama = new THREE.Mesh(new THREE.BoxGeometry(L, L, 0.0004), M.bakir);
  yama.position.z = 0.0015 + h + 0.0002;
  g.add(yama);
  const besleme = new THREE.Mesh(cylGeoZ(0.0012, 0.0012, 0.0008, 10), M.gold);
  besleme.position.set(-L * 0.18, 0, 0.0015 + h + 0.0006);
  g.add(besleme);
  /* besleme konnektörü toprak düzleminin kenar payında, dik; kablo +X'e çıkar (montaj yüzeyinin altına inmez) */
  const kon = smaKonnektor(THREE, M, 0.8);
  kon.position.set(taban / 2 - 0.0105, 0, 0.0015);
  g.add(kon);
  return notla(g, 'Düz, hafif anten: yama kenarı yaklaşık yarım dalga boyu (dielektrikte kısalır). GNSS ve S-bandı telemetride gövde yüzeyine gömülebilir.');
}

/**
 * Dört kollu sarmal anten (QFH): taban, dört bakır sarmal kol, saydam radom.
 * Eksen Z; dairesel kutuplanma ve geniş hüzme.
 */
export function helisAnten(THREE, M, h = 0.12, r = 0.022) {
  const g = new THREE.Group();
  const taban = new THREE.Mesh(cylGeoZ(r * 1.6, r * 1.6, 0.008, 32), M.aluDark);
  taban.position.z = 0.004;
  g.add(taban);
  const govde = new THREE.Mesh(cylGeoZ(r * 0.25, r * 0.25, h, 12), M.white);
  govde.position.z = 0.008 + h / 2;
  g.add(govde);
  for (let k = 0; k < 4; k++) {
    const nokta = [];
    for (let i = 0; i <= 64; i++) { const u = i / 64, a = k * TAU / 4 + u * Math.PI; nokta.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, 0.01 + u * h * 0.94)); }
    g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(nokta), 64, 0.0011, 6), M.bakir));
  }
  const radom = new THREE.Mesh(cylGeoZ(r * 1.25, r * 1.25, h * 1.02, 32), M.cam);
  radom.position.z = 0.008 + h * 0.51;
  g.add(radom);
  const tepe = new THREE.Mesh(kureGeoZ(r * 1.25, 24, 12, 0, TAU, 0, Math.PI / 2), M.cam);
  tepe.position.z = 0.008 + h * 1.02;
  g.add(tepe);
  return notla(g, 'Dört kollu sarmal (QFH): dairesel kutuplanma ve yarım küreyi kaplayan hüzme — yönelimden bağımsız telemetri ya da GNSS alımı için.');
}

/**
 * Basınç sensörü: montaj kelepçesi, gövde, altıgen anahtar yüzü, rakor (B-somun) ve hat ucu, konnektör.
 * Eksen +X yatay.
 */
export function basincSensoru(THREE, M, s = 1) {
  const g = new THREE.Group(), z = 0.014 * s;
  const kelepce = new THREE.Mesh(new THREE.BoxGeometry(0.03 * s, 0.03 * s, 0.004 * s), M.aluDark);
  kelepce.position.z = 0.002 * s;
  g.add(kelepce);
  const kemer = new THREE.Mesh(new THREE.TorusGeometry(0.0115 * s, 0.0015 * s, 6, 24, Math.PI), M.aluDark);
  kemer.rotation.y = Math.PI / 2;
  kemer.position.set(0, 0, z);
  g.add(kemer);
  const govde = new THREE.Mesh(cylGeoX(0.01 * s, 0.01 * s, 0.05 * s, 24), M.metal);
  govde.position.set(0.005 * s, 0, z);
  g.add(govde);
  const altigen = new THREE.Mesh(cylGeoX(0.011 * s, 0.011 * s, 0.01 * s, 6), M.alu);
  altigen.position.set(-0.025 * s, 0, z);
  g.add(altigen);
  const rakor = new THREE.Mesh(cylGeoX(0.0075 * s, 0.0075 * s, 0.01 * s, 6), M.koyuMetal);
  rakor.position.set(-0.035 * s, 0, z);
  g.add(rakor);
  const hat = new THREE.Mesh(cylGeoX(0.0032 * s, 0.0032 * s, 0.03 * s, 12), M.metal);
  hat.position.set(-0.054 * s, 0, z);
  g.add(hat);
  const kon = konnektorFisi(THREE, M, 0.006 * s, { kuyruk: 0.04 * s });
  kon.position.set(0.034 * s, 0, z);
  g.add(kon);
  return notla(g, 'Tank ve hat basıncını ölçer: yakıt kalanı, kaçak ve regülatör arızası telemetride bundan izlenir. Rakor hattı sızdırmaz bağlar.');
}

/**
 * Kompozit sargılı basınçlı kap (COPV): silindir + yarım küre uçlar, karbon
 * sargının helisel ve çember katmanlarının izleri, iki uçta polar boss ve port
 * bağlantısı, iki beşik eyer + kayış ve gergi cıvatası. Eksen +X, montaj z = 0.
 */
export function copvTank(THREE, M, L = 0.5, r = 0.12, { doku = null } = {}) {
  const g = new THREE.Group(), z = r + 0.022;
  const sarim = new THREE.MeshStandardMaterial({ color: 0x2b2f36, roughness: 0.42, metalness: 0.3, map: doku ?? null, side: THREE.DoubleSide });
  const Lc = L - 2 * r;
  const silindir = new THREE.Mesh(cylGeoX(r, r, Lc, 64), sarim);
  silindir.position.z = z;
  g.add(silindir);
  for (const e of [-1, 1]) {
    const profil = Array.from({ length: 17 }, (_, i) => { const a = (i / 16) * Math.PI / 2; return new THREE.Vector2(r * Math.cos(a), e * r * Math.sin(a)); });
    const kubbe = latheX(profil, 64, sarim);
    kubbe.position.set(e * Lc / 2, 0, z);
    g.add(kubbe);
    /* polar boss: titanyum flanş + port + havşalı bağlantı */
    const boss = new THREE.Mesh(cylGeoX(r * 0.26, r * 0.32, r * 0.12, 24), M.alu);
    boss.position.set(e * (L / 2 - r * 0.02), 0, z);
    const port = new THREE.Mesh(cylGeoX(r * 0.09, r * 0.09, r * 0.2, 16), M.metal);
    port.position.set(e * (L / 2 + r * 0.12), 0, z);
    const b = bSomunu(THREE, M, r * 0.06);
    b.position.set(e * (L / 2 + r * 0.2), 0, z);
    b.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(e, 0, 0));
    g.add(boss, port, b);
    /* beşik eyer: tankın altını saran yay biçimli blok + kayış + gergi */
    const xe = e * Lc * 0.32;
    const s = new THREE.Shape();
    s.moveTo(-r * 0.95, 0); s.lineTo(r * 0.95, 0); s.lineTo(r * 0.95, z - r * 0.32);
    s.absarc(0, z, r * 1.003, -Math.asin(0.32 / 1.003) - 0.0, Math.PI + Math.asin(0.32 / 1.003), true);
    s.lineTo(-r * 0.95, 0);
    const eyerGeo = new THREE.ExtrudeGeometry(s, { depth: 0.024, bevelEnabled: true, bevelSize: 0.0015, bevelThickness: 0.0015, bevelSegments: 1, curveSegments: 24 });
    eyerGeo.translate(0, 0, -0.012);
    eyerGeo.applyMatrix4(new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0)));
    const eyer = new THREE.Mesh(eyerGeo, M.aluDark);
    eyer.position.z = 0.0015;                               // pah payı: taban z = 0
    eyer.position.x = xe;
    const kayis = new THREE.Mesh(cylGeoX(r * 1.018, r * 1.018, 0.018, 48, true, -Math.PI / 2 - 0.35, Math.PI + 0.7), M.metal);
    kayis.position.set(xe, 0, z);
    kayis.material = M.metal;
    const keceLik = new THREE.Mesh(cylGeoX(r * 1.006, r * 1.006, 0.02, 48, true), M.conta);
    keceLik.position.set(xe, 0, z);
    g.add(eyer, kayis, keceLik);
    for (const y of [-1, 1]) {
      const v = civataBasi(THREE, M, 0.006);
      v.position.set(xe, y * r * 0.98, z - r * 0.32 + 0.002);
      g.add(v);
    }
  }
  /* sargı izleri: helisel katman (± açılı ince şeritler) ve silindirde çember katmanı sınırları */
  const helisAci = 0.42;
  for (const yon of [-1, 1]) for (let k = 0; k < 6; k++) {
    const pts = [];
    for (let i = 0; i <= 80; i++) {
      const x = -Lc / 2 + (i / 80) * Lc, f = k * TAU / 6 + yon * (x / r) * Math.tan(helisAci);
      pts.push(new THREE.Vector3(x, Math.cos(f) * r * 1.002, z + Math.sin(f) * r * 1.002));
    }
    g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 80, r * 0.004, 4, false), M.koyuMetal));
  }
  const cember = paylas(`copvC:${r}`, () => cylGeoX(r * 1.003, r * 1.003, 0.004, 64, true));
  for (const x of [-Lc * 0.46, Lc * 0.46]) {
    const c = new THREE.Mesh(cember, M.black);
    c.position.set(x, 0, z);
    g.add(c);
  }
  return notla(g, 'İnce metal astar sızdırmazlığı, karbon lif sargı mukavemeti verir: helyum ya da ksenonu yüksek basınçta düşük kütleyle taşır. Helisel katman eksenel, çember katmanı çevresel yükü alır; beşik ve kayış kabı sıkıştırmadan tutar.');
}

/**
 * Cıvata ve kilitli somun: iki levhalı bir bağlantı. Solda cıvata başı (+rondela)
 * altta perçinli somun plakasına girer; sağda saplamanın üstüne rondela + naylon
 * bilezikli kilitli somun ve somundan taşan diş ucu, somundan levhaya tork işareti.
 * Eski sürümde somun levhanın kenarının dışında, havada duruyordu. Montaj z = 0.
 */
export function civataGrubu(THREE, M, d = 0.008, { levha = 0.006 } = {}) {
  const g = new THREE.Group(), t = levha;
  const L = d * 8, W = d * 4.2;
  const alt = new THREE.Mesh(pahliKutuGeo(L * 1.15, W * 1.2, t, 0.0006), M.aluDark);
  alt.position.set(0, 0, t / 2);
  const ust = new THREE.Mesh(pahliKutuGeo(L, W, t, 0.0006), M.alu);
  ust.position.set(0, 0, t * 1.5);
  g.add(alt, ust);
  /* sol: cıvata başı + rondela */
  const cb = civataBasi(THREE, M, d);
  cb.position.set(-L * 0.28, 0, 2 * t);
  g.add(cb);
  /* sağ: kilitli somun + taşan diş */
  const ks = kilitliSomun(THREE, M, d, { tasma: 3 });
  ks.position.set(L * 0.28, 0, 2 * t);
  g.add(ks);
  /* tork işareti: somundan rondelaya ve levhaya kesintisiz çizgi — gevşeme gözle görülür */
  const rc = 1.6 * d / Math.sqrt(3);
  const izS = new THREE.Mesh(new THREE.BoxGeometry(d * 0.22, d * 0.06, d * 1.0), M.ikaz);
  izS.position.set(L * 0.28, -rc * 0.86, 2 * t + 0.18 * d + d * 0.45);
  const izL = new THREE.Mesh(new THREE.BoxGeometry(d * 0.22, d * 0.9, d * 0.04), M.ikaz);
  izL.position.set(L * 0.28, -rc * 0.86 - d * 0.45, 2 * t + d * 0.02);
  g.add(izS, izL);
  return notla(g, 'Cıvata başı ve kilitli somun: rondela yükü levhaya yayar, naylon bilezikli somun titreşimde gevşemeyi önler; diş ucu somundan en az iki diş taşar. Tork işareti somun döndüğünde kırılır ve gevşeme gözle görülür.');
}

export { TAU };
