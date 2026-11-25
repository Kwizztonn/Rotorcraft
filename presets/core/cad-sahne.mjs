/* cad-sahne.mjs — CAD preset'lerinin ortak stüdyosu (three): ışık, zemin gölgesi, kamera çerçeveleme,
 * eksen sözleşmesi, ekran etiketleri, deterministik zaman ve dosya bırakma.
 *
 * Beş preset (cad_turntable, topology_morph, fea_overlay, load_glyphs, tradeoff_lifecycle) aynı sözleşmeyi
 * paylaşır; film hattı bunları blok olarak takar:
 *
 *   const s = cadStudyo(THREE, host, { disa, azalt, yukari: 'y' });
 *   s.icerik.add(mesh); s.cercevele();               // sınır küresine göre 3/4 kamera
 *   s.etiket('120 mm', [x, y, z]);                  // dünya noktasına bağlı HTML etiket
 *   s.ciz();                                         // bir kare (etiketler de güncellenir)
 *
 * Eksen: dosyanın "yukarı" ekseni (y | z | x, ?up= ile) three'nin +Y'sine döndürülür; ölçü etiketleri
 * dosya çerçevesinde kalır (X/Y/Z dosyadaki gibi yazılır). Işık: studyo-ortami ortam haritası + tek anahtar
 * ışık + gölge yakalayan zemin. Kamera ve tabla açısı zamanın saf fonksiyonudur (export karesi aynı çıkar).
 */
import { studyoOrtami } from './studyo-ortami.mjs';

/** URL seçenekleri: export, t, azaltılmış hareket, eksen, birim. */
export function sayfaSecenekleri(search = location.search) {
  const q = new URLSearchParams(search);
  const disa = q.get('export') === '1';
  const azalt = disa || q.get('azalt') === '1' || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches);
  const t = q.has('t') ? Number(q.get('t')) : null;
  return { q, disa, azalt, t: Number.isFinite(t) ? t : null };
}

/** Eksen: dosyanın yukarı ekseni → three +Y dönüşü (Euler, radyan). */
export const YUKARI = { y: [0, 0, 0], z: [-Math.PI / 2, 0, 0], x: [0, 0, Math.PI / 2] };

export function cadStudyo(THREE, host, { disa = false, yukari = 'y', pozlama = 1.05, arka = '#0b0e13' } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: disa });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = pozlama;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.localClippingEnabled = true;
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(arka);
  scene.environment = studyoOrtami(THREE, renderer, { yukari: 'y', guc: 0.9 });
  scene.environmentIntensity = 1.0;
  /* Gök–yer dolgusu: metalik CAD yüzeyi yalnız koyu odayı yansıtınca geniş düz yüzler siyaha düşüyordu (ilk karede kol görünmedi). */
  scene.add(new THREE.HemisphereLight(0xe2e8f0, 0x1a1d22, 1.1));
  const kamera = new THREE.PerspectiveCamera(30, 1, 0.1, 1e6);

  /* Anahtar ışık (sol üst önden) ve gölge; dolgu ortam haritasından gelir. */
  const anahtar = new THREE.DirectionalLight(0xfff4e6, 2.2);
  anahtar.castShadow = true;
  anahtar.shadow.mapSize.set(2048, 2048);
  anahtar.shadow.bias = -0.0004;
  scene.add(anahtar, anahtar.target);
  const zemin = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({ opacity: 0.28 }));
  zemin.rotation.x = -Math.PI / 2;
  zemin.receiveShadow = true;
  scene.add(zemin);

  /* tabla (Y etrafında döner) → eksen (dosyanın yukarısını +Y'ye çevirir) → icerik (dosya koordinatı) */
  const tabla = new THREE.Group(), eksen = new THREE.Group(), icerik = new THREE.Group();
  eksen.add(icerik); tabla.add(eksen); scene.add(tabla);
  const eksenAyarla = (y) => { eksen.rotation.set(...(YUKARI[y] || YUKARI.y)); };
  eksenAyarla(yukari);

  /* Ekran etiketleri: dünya noktası (icerik koordinatında) → piksel; arkada kalan gizlenir. */
  const katman = document.createElement('div');
  katman.className = 'cad-etiketler';
  host.appendChild(katman);
  const etiketler = [];
  const etiket = (metin, nokta, { sinif = '', hiza = 'orta' } = {}) => {
    const el = document.createElement('div');
    el.className = `cad-etiket ${sinif}`.trim();
    el.dataset.hiza = hiza;
    el.innerHTML = metin;
    katman.appendChild(el);
    const kayit = { el, nokta: new THREE.Vector3(...nokta), gorunur: true };
    etiketler.push(kayit);
    return kayit;
  };
  const etiketleriTemizle = () => { for (const e of etiketler) e.el.remove(); etiketler.length = 0; };

  let merkez = new THREE.Vector3(), yaricap = 1;
  const boyut = { w: 1, h: 1 };
  function olcekle() {
    const w = host.clientWidth || 1, h = host.clientHeight || 1;
    boyut.w = w; boyut.h = h;
    renderer.setSize(w, h, false);
    renderer.domElement.style.width = '100%'; renderer.domElement.style.height = '100%';
    kamera.aspect = w / h; kamera.updateProjectionMatrix();
  }
  olcekle();
  /* boyut değişince kamera yeniden kurulur: ilk kurulumda kap henüz yerleşmemiş olabilir (en-boy oranı 1/500 → kamera 100 kat uzakta kaldı) */
  let cercevelendi = false;
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(() => { olcekle(); if (cercevelendi) kameraKur(); ciz(); }) : null;
  ro?.observe(host);

  /** Kamera yörüngesi: azimut (°), yükseklik (°), uzaklık çarpanı. Saf: aynı girdi aynı kare. */
  const yorunge = { az: 35, el: 22, uzak: 1, kayX: 0 };
  function kameraKur() {
    if (boyut.w < 8 || boyut.h < 8) return;
    const fov = kamera.fov * Math.PI / 180, yatayFov = 2 * Math.atan(Math.tan(fov / 2) * kamera.aspect);
    const d = yaricap / Math.sin(Math.min(fov, yatayFov) / 2) * 1.08 * yorunge.uzak;
    const a = yorunge.az * Math.PI / 180, e = yorunge.el * Math.PI / 180;
    const hedef = merkez.clone().add(new THREE.Vector3(yorunge.kayX * yaricap, 0, 0));
    kamera.position.set(hedef.x + d * Math.cos(e) * Math.sin(a), hedef.y + d * Math.sin(e), hedef.z + d * Math.cos(e) * Math.cos(a));
    kamera.near = d / 100; kamera.far = d * 20; kamera.updateProjectionMatrix();
    kamera.lookAt(hedef);
  }

  /** İçeriğin dünya sınır kutusu → kamera, zemin, gölge kutusu. */
  function cercevele() {
    tabla.updateMatrixWorld(true);
    const kutu = new THREE.Box3().setFromObject(icerik);
    if (kutu.isEmpty()) return;
    const kure = kutu.getBoundingSphere(new THREE.Sphere());
    merkez = kure.center.clone(); yaricap = kure.radius || 1;
    zemin.position.set(merkez.x, kutu.min.y - yaricap * 0.002, merkez.z);
    zemin.scale.setScalar(yaricap * 8);
    anahtar.position.set(merkez.x - yaricap * 1.6, merkez.y + yaricap * 3, merkez.z + yaricap * 2.2);
    anahtar.target.position.copy(merkez);
    const c = anahtar.shadow.camera;
    c.left = c.bottom = -yaricap * 1.6; c.right = c.top = yaricap * 1.6; c.near = yaricap * 0.5; c.far = yaricap * 8;
    c.updateProjectionMatrix();
    cercevelendi = true;
    kameraKur();
  }

  const v = new THREE.Vector3();
  function etiketleriYerlestir() {
    const kameraYonu = kamera.getWorldDirection(new THREE.Vector3());
    for (const e of etiketler) {
      v.copy(e.nokta); icerik.localToWorld(v);
      const onde = v.clone().sub(kamera.position).dot(kameraYonu) > 0;
      v.project(kamera);
      const x = (v.x * 0.5 + 0.5) * boyut.w, y = (-v.y * 0.5 + 0.5) * boyut.h;
      const goster = e.gorunur && onde && x > -40 && x < boyut.w + 40 && y > -20 && y < boyut.h + 20;
      e.el.style.display = goster ? '' : 'none';
      e.ekran = goster ? [x, y] : null;
    }
    /* çakışma: yukarıdan aşağı, öncekine binen etiket altına itilir (ölçülen kutu yüksekliği + 4 px) */
    const acik = etiketler.filter(e => e.ekran).sort((a, b) => a.ekran[1] - b.ekran[1]), yerlesik = [];
    for (const e of acik) {
      const r = e.el.getBoundingClientRect(), w = r.width || 80, h = r.height || 20;
      let [x, y] = e.ekran;
      for (let tur = 0; tur < 8; tur++) {
        const cak = yerlesik.find(o => Math.abs(o.x - x) < (o.w + w) / 2 + 4 && Math.abs(o.y - y) < (o.h + h) / 2 + 2);
        if (!cak) break;
        y = cak.y + (cak.h + h) / 2 + 4;
      }
      yerlesik.push({ x, y, w, h });
      e.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    }
  }
  function ciz() { renderer.render(scene, kamera); etiketleriYerlestir(); }

  return {
    THREE, renderer, scene, kamera, tabla, eksen, icerik, zemin, anahtar, yorunge, katman,
    get merkez() { return merkez; }, get yaricap() { return yaricap; },
    eksenAyarla, cercevele, kameraKur, ciz, olcekle, etiket, etiketleriTemizle, etiketler,
    dispose() {
      ro?.disconnect();
      scene.traverse(n => { n.geometry?.dispose?.(); (Array.isArray(n.material) ? n.material : [n.material]).forEach(m => m?.dispose?.()); });
      scene.environment?.dispose?.();
      renderer.dispose(); renderer.domElement.remove(); katman.remove();
    },
  };
}

/* ── ağ → gövdeler ───────────────────────────────────────────────────────── */

/** Stüdyo malzemeleri: ana gövde frezelenmiş alüminyum, ötekiler koyulaşan çelik tonları. Kesit yüzü vurgu tonunda. */
export function cadMalzemesi(THREE, sira, { renk = null } = {}) {
  const tonlar = ['#b8bdc5', '#6f7782', '#8d939c', '#5d646e', '#a3a8b0'];
  return new THREE.MeshPhysicalMaterial({
    color: renk ?? tonlar[Math.min(sira, tonlar.length - 1)],
    metalness: sira === 0 ? 0.3 : 0.45, roughness: sira === 0 ? 0.42 : 0.5,
    clearcoat: 0.15, clearcoatRoughness: 0.5, side: THREE.FrontSide,
  });
}

/** cad-veri ağı → { gruplar: [{ ad, mesh, merkez (mm), ucgen }], kutu (mm, dosya çerçevesi) }.
 *  carpan: dosya birimi → mm. govde: govdeleriBul çıktısı. normalFn: kirisikNormaller. */
export function govdeleriKur(THREE, ag, govde, carpan, normalFn, { malzemeFn = (i) => cadMalzemesi(THREE, i), golge = true } = {}) {
  const nt = ag.pozisyon.length / 9, sayi = govde.adlar.length;
  const listeler = Array.from({ length: sayi }, () => []);
  for (let t = 0; t < nt; t++) listeler[govde.ucgenGovde[t]].push(t);
  const gruplar = listeler.map((ucgenler, i) => {
    const poz = new Float32Array(ucgenler.length * 9);
    ucgenler.forEach((t, k) => { for (let j = 0; j < 9; j++) poz[k * 9 + j] = ag.pozisyon[t * 9 + j] * carpan; });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(poz, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(normalFn(poz), 3));
    g.computeBoundingBox();
    const mesh = new THREE.Mesh(g, malzemeFn(i));
    mesh.castShadow = golge; mesh.receiveShadow = golge;
    mesh.name = govde.adlar[i];
    return { ad: govde.adlar[i], mesh, merkez: g.boundingBox.getCenter(new THREE.Vector3()), ucgen: ucgenler.length, poz };
  }).filter(g => g.ucgen > 0);
  const kutu = new THREE.Box3();
  for (const g of gruplar) kutu.union(g.mesh.geometry.boundingBox);
  return { gruplar, kutu };
}

/** Sınır kutusunun üç kenarına ölçü çizgisi (uç çentikli) + etiket. Döner: { cizgi, etiketler }. */
export function olcuCizgileri(s, kutu, { renk = '#c9a35c', yazi = (eksen, mm) => `${eksen} ${mm}` } = {}) {
  const THREE = s.THREE, { min, max } = kutu, boy = kutu.getSize(new THREE.Vector3());
  const pay = Math.max(boy.x, boy.y, boy.z) * 0.06, centik = pay * 0.35;
  const parcalar = [], et = [];
  const kenarlar = [
    ['X', [min.x, min.y - pay, max.z + pay], [max.x, min.y - pay, max.z + pay], [0, centik, 0]],
    ['Y', [max.x + pay, min.y, max.z + pay], [max.x + pay, max.y, max.z + pay], [centik, 0, 0]],
    ['Z', [max.x + pay, min.y - pay, min.z], [max.x + pay, min.y - pay, max.z], [0, centik, 0]],
  ];
  for (const [ad, a, b, c] of kenarlar) {
    parcalar.push(...a, ...b);
    for (const p of [a, b]) parcalar.push(p[0] - c[0], p[1] - c[1], p[2] - c[2], p[0] + c[0], p[1] + c[1], p[2] + c[2]);
    const uzunluk = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    et.push(s.etiket(yazi(ad, uzunluk), [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], { sinif: 'olcu' }));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(parcalar, 3));
  const cizgi = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: renk, transparent: true }));
  s.icerik.add(cizgi);
  return { cizgi, etiketler: et };
}

/* ── zaman ───────────────────────────────────────────────────────────────── */

/** Deterministik saat: kare(t) her zaman aynı görüntüyü üretir. export/azalt → durur (t sabit).
 *  tekrar = false: bir kez oynar, son karede durur (api.bitti çağrılır).
 *  Döner: { t, oynat(), durdur(), git(t), oynuyor }. */
export function saat({ sure, baslangic = 0, dur = false, kare, tekrar = true }) {
  let t = baslangic, oynuyor = !dur, son = null, id = 0;
  const dongu = (simdi) => {
    if (!oynuyor) { son = null; return; }
    if (son != null) t = tekrar ? (t + (simdi - son) / 1000) % sure : Math.min(sure, t + (simdi - son) / 1000);
    son = simdi;
    kare(t);
    if (!tekrar && t >= sure) { oynuyor = false; api.bitti?.(); return; }   // bir kez oynayan blok (grafik) son karede durur
    id = requestAnimationFrame(dongu);
  };
  const api = {
    get t() { return t; }, get oynuyor() { return oynuyor; }, sure,
    oynat() { if (oynuyor) return; if (!tekrar && t >= sure) t = 0; oynuyor = true; son = null; id = requestAnimationFrame(dongu); },
    durdur() { oynuyor = false; cancelAnimationFrame(id); kare(t); },
    git(yeni) { t = ((yeni % sure) + sure) % sure; kare(t); },
    ilerle(dt) { t = (t + dt) % sure; kare(t); },
  };
  kare(t);
  if (oynuyor) id = requestAnimationFrame(dongu);
  return api;
}

/** Yumuşak geçişler (aşımsız): 0 → 1. */
export const yumusak = (x) => { const u = Math.min(1, Math.max(0, x)); return u * u * (3 - 2 * u); };
export const aralik = (t, a, b) => yumusak((t - a) / (b - a));

/* ── dosya ───────────────────────────────────────────────────────────────── */

/** Göreli/mutlak adresten içerik (ArrayBuffer ya da metin). Hata iletisi dosya adını taşır. */
export async function getir(adres, tur = 'arrayBuffer') {
  const r = await fetch(adres);
  if (!r.ok) throw new Error(`${adres}: HTTP ${r.status}`);
  return tur === 'json' ? r.json() : tur === 'text' ? r.text() : r.arrayBuffer();
}

/** Sayfaya dosya bırakma + "Open file" düğmesi. geri(ad, ArrayBuffer) her dosya için çağrılır. */
export function dosyaAl(hedef, dugme, geri, kabul = '.stl,.obj,.glb,.gltf,.json,.txt') {
  const girdi = Object.assign(document.createElement('input'), { type: 'file', accept: kabul, multiple: true, hidden: true });
  document.body.appendChild(girdi);
  const isle = async (liste) => { for (const f of liste) await geri(f.name, await f.arrayBuffer()); };
  dugme?.addEventListener('click', () => girdi.click());
  girdi.addEventListener('change', () => { isle([...girdi.files]); girdi.value = ''; });
  hedef.addEventListener('dragover', (e) => { e.preventDefault(); hedef.classList.add('birak'); });
  hedef.addEventListener('dragleave', () => hedef.classList.remove('birak'));
  hedef.addEventListener('drop', (e) => { e.preventDefault(); hedef.classList.remove('birak'); isle([...e.dataTransfer.files]); });
}

/** Sayı biçimi: anlamlı basamak, binlik ayırıcı yok, eksi işareti U+2212. */
export function sayiYaz(v, basamak = 3) {
  if (v == null || !Number.isFinite(v)) return '—';
  const a = Math.abs(v);
  const s = a === 0 ? '0' : a >= 10 ** basamak ? Math.round(v).toString() : Number(v.toPrecision(basamak)).toString();
  return s.replace('-', '−');
}
