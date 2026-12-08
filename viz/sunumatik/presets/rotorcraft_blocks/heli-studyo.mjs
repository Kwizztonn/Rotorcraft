/* heli-studyo.mjs — helikopter kitini kullanan sayfaların ortak stüdyosu.
 *
 * rotorcraft_blocks sayfasının ışık/kamera dilini (koyu stüdyo, sıcak anahtar ışık,
 * soğuk kenar, sönen yuvarlak zemin, tek gölge kaynağı) üç sayfaya taşır:
 * rotorcraft_anatomy, rotorcraft_dynamics, rotorcraft_scenes.
 *
 *   const S = studyoKur(sahneEl, { ust: () => …, alt: () => … });   // renderer + sahne + ışık + zemin
 *   S.kadrajla(noktalar, yon);     S.isikYerlestir(kutu);     S.ciz();
 *   const E = etiketKatmani(sahneEl);  E.guncelle(S.camera, [{ id, ad, alt, p }], { … });
 *   const A = akisParcaciklari({ sayi });  A.izleriKur(izler);  A.guncelle(t);
 *   const D = hizDiski(R, r0);  D.boya((r, psi) => [r, g, b]);
 *
 * Rastgelelik yok: parçacık fazları altın oran dizisinden; ?t= ile aynı kare.
 */
import * as THREE from 'three';
import { OrbitControls } from '../moon_advanced/vendor/controls/OrbitControls.js';
import { studyoOrtami } from '../core/studyo-ortami.mjs';
import { fitCameraToBox } from '../core/exploded-kit.mjs';
import { onderSvg } from '../core/isaretci.mjs';
import { cylGeoY } from '../core/geometry-axis.mjs';

export { THREE };

/* ── stüdyo ────────────────────────────────────────────────────────── */
function zeminAlfa() {
  const S = 256, cv = document.createElement('canvas'); cv.width = cv.height = S;
  const c = cv.getContext('2d');
  const g = c.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
  g.addColorStop(0, '#fff'); g.addColorStop(0.45, '#bbb'); g.addColorStop(1, '#000');
  c.fillStyle = g; c.fillRect(0, 0, S, S);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.NoColorSpace; return t;
}

/**
 * kap: sahne elemanı (position: relative). ust/alt: kadraj payını ölçen işlevler (px).
 * Dönen nesne kamera, ışık ve zemini tek yerden yönetir.
 */
export function studyoKur(kap, { fov = 30, pozlama = 1.15, ust = () => 112, alt = () => 56, sol = () => 24, sag = () => 24, yorunge = true } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = pozlama;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.domElement.setAttribute('aria-hidden', 'true');
  kap.prepend(renderer.domElement);

  const scene = new THREE.Scene();
  scene.environment = studyoOrtami(THREE, renderer, { yukari: 'z', guc: 1 });
  scene.environmentIntensity = 1.0;
  const camera = new THREE.PerspectiveCamera(fov, 1, 0.05, 400);
  camera.up.set(0, 0, 1);
  const controls = yorunge ? new OrbitControls(camera, renderer.domElement) : null;
  if (controls) { controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI * 0.495; }

  const anahtar = new THREE.DirectionalLight(0xfff1e0, 2.4);
  anahtar.castShadow = true;
  anahtar.shadow.mapSize.set(2048, 2048);
  anahtar.shadow.bias = -0.0002;
  anahtar.shadow.normalBias = 0.02;
  scene.add(anahtar, anahtar.target);
  const kenar = new THREE.DirectionalLight(0xbfd4ff, 0.9);
  kenar.position.set(-8, -9, 6);
  scene.add(kenar);
  const ANAHTAR_YON = new THREE.Vector3(0.50, 0.66, 0.86).normalize();

  const zemin = new THREE.Mesh(new THREE.CircleGeometry(1, 96),
    new THREE.MeshStandardMaterial({ color: 0x15181d, roughness: 0.94, metalness: 0, alphaMap: zeminAlfa(), transparent: true, depthWrite: false }));
  zemin.receiveShadow = true;
  zemin.renderOrder = -1;
  scene.add(zemin);

  const inset = () => ({ top: ust(), bottom: alt(), left: sol(), right: sag() });
  function boyutla() {
    const w = kap.clientWidth || 1, h = kap.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  /** Noktaları verilen yönden, başlık/altyazı payları dışındaki alana sığdırır. */
  function kadrajla(noktalar, yon, { pay = 1.03 } = {}) {
    const w = kap.clientWidth || 1, h = kap.clientHeight || 1;
    const kutu = new THREE.Box3().setFromPoints(noktalar);
    const fit = fitCameraToBox(THREE, camera, kutu, { direction: yon.clone().normalize(), insets: inset(), width: w, height: h, margin: pay, points: noktalar });
    if (!fit) return null;
    camera.position.copy(fit.position);
    if (controls) controls.target.copy(fit.target);
    camera.lookAt(fit.target);
    const { x, y } = fit.offset;
    if (Math.abs(x) > 0.5 || Math.abs(y) > 0.5) camera.setViewOffset(w, h, x, y, w, h); else camera.clearViewOffset();
    camera.near = Math.max(0.02, fit.distance / 300); camera.far = fit.distance * 20;
    camera.updateProjectionMatrix();
    controls?.update();
    return fit;
  }
  /** Gölge kamerası ve zemin, nesnenin kutusuna göre. */
  function isikYerlestir(kutu, zeminZ = 0) {
    const c = kutu.getCenter(new THREE.Vector3()), R = kutu.getSize(new THREE.Vector3()).length() / 2;
    anahtar.target.position.copy(c);
    anahtar.position.copy(c).addScaledVector(ANAHTAR_YON, R * 3);
    const sc = anahtar.shadow.camera;
    sc.left = -R; sc.right = R; sc.top = R; sc.bottom = -R; sc.near = R * 0.5; sc.far = R * 5.5;
    sc.updateProjectionMatrix();
    zemin.scale.setScalar(R * 2.4);
    zemin.position.set(c.x, c.y, zeminZ);
  }
  function ciz() { controls?.update(); renderer.render(scene, camera); }
  boyutla();
  return { THREE, renderer, scene, camera, controls, anahtar, kenar, zemin, boyutla, kadrajla, isikYerlestir, ciz, inset };
}

/* ── etiket katmanı: iki yan oluk, önder çizgileri core/isaretci.mjs ile ── */
const SVGNS = 'http://www.w3.org/2000/svg';
export function etiketKatmani(kap, { sinif = 'hs-etiket' } = {}) {
  const kok = document.createElement('div');
  kok.className = 'hs-etiketler'; kok.setAttribute('aria-hidden', 'true');
  const svg = document.createElementNS(SVGNS, 'svg');
  svg.setAttribute('class', 'hs-onderler');
  kok.append(svg);
  kap.append(kok);
  const kartlar = new Map();
  const v = new THREE.Vector3();
  /**
   * liste: [{ id, ad, alt?, p: Vector3 (dünya), taraf?: 'sol'|'sag', vurgu? }]
   * secenek: { sol: x, sag: x (sütun kenarları, px), ust, alt (dikey sınırlar), aralik }
   */
  function guncelle(camera, liste, { sol = 32, sag = null, ust = 120, alt = null, aralik = 46 } = {}) {
    const W = kap.clientWidth, H = kap.clientHeight;
    const sagX = sag ?? W - 32, altY = alt ?? H - 70;
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('width', W); svg.setAttribute('height', H);
    while (svg.firstChild) svg.firstChild.remove();
    const gorunen = new Set();
    const sutun = { sol: [], sag: [] };
    for (const e of liste) {
      v.copy(e.p).project(camera);
      if (v.z > 1 || !Number.isFinite(v.x)) continue;
      const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H;
      const taraf = e.taraf || (x < W / 2 ? 'sol' : 'sag');
      sutun[taraf].push({ ...e, x, y });
    }
    for (const taraf of ['sol', 'sag']) {
      const s = sutun[taraf].sort((a, b) => a.y - b.y);
      /* üst üste binme çözümü: sırayla aşağı it, sonra alt sınırdan geri it */
      let son = ust - aralik;
      for (const e of s) { e.ly = Math.max(e.y, son + aralik); son = e.ly; }
      let tavan = altY;
      for (let i = s.length - 1; i >= 0; i--) { s[i].ly = Math.min(s[i].ly, tavan); tavan = s[i].ly - aralik; }
      for (const e of s) {
        gorunen.add(e.id);
        let k = kartlar.get(e.id);
        if (!k) {
          k = document.createElement('div'); k.className = sinif;
          k.innerHTML = '<b></b><span></span>';
          kok.append(k); kartlar.set(e.id, k);
        }
        k.firstChild.textContent = e.ad;
        k.lastChild.textContent = e.alt || '';
        k.lastChild.hidden = !e.alt;
        k.classList.toggle('vurgu', Boolean(e.vurgu));
        k.dataset.taraf = taraf;
        const lx = taraf === 'sol' ? sol : sagX;
        k.style.left = taraf === 'sol' ? `${lx}px` : 'auto';
        k.style.right = taraf === 'sol' ? 'auto' : `${W - lx}px`;
        k.style.top = `${e.ly - 11}px`;
        k.hidden = false;
        const gen = k.offsetWidth;
        const ex = taraf === 'sol' ? lx + gen + 8 : lx - gen - 8;
        onderSvg(svg, { hedef: [e.x, e.y], etiket: [ex, e.ly], dirsek: true, raf: 18, bosluk: 0, nokta: 2.5, kalinlik: 1, renk: 'currentColor', sinif: e.vurgu ? 'vurgu' : '' });
      }
    }
    for (const [id, k] of kartlar) if (!gorunen.has(id)) k.hidden = true;
  }
  return { kok, guncelle, gizle(g) { kok.hidden = g; } };
}

/* ── akış parçacıkları: izler boyunca kayan ince çizgiler (InstancedMesh) ── */
const ALTIN = 0.6180339887498949;
/**
 * izler: [{ p: Float32Array(3n), hiz: Float32Array(n), dt }] — sabit zaman adımlı yörünge örnekleri.
 * Parçacık i, iz j = i mod m üzerinde k = ⌊i/m⌋ sırasıyla faz frac(k·φ + j·√2) ile yürür; konum zamanın saf işlevidir.
 */
export function akisParcaciklari({ sayi = 900, yaricap = 0.022, kuyruk: kuyruk0 = 0.12, yavas = '#2b4d61', hizli = '#a6e6f2', opaklik = 0.92 } = {}) {
  const geo = cylGeoY(1, 1, 1, 6, true);
  geo.translate(0, -0.5, 0);                         // taban uçta: ölçek boyu kuyruğa doğru
  const mat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: opaklik < 1, opacity: opaklik, depthWrite: false });
  mat.toneMapped = false;
  const mesh = new THREE.InstancedMesh(geo, mat, sayi);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  const c0 = new THREE.Color(yavas), c1 = new THREE.Color(hizli), c = new THREE.Color();
  for (let i = 0; i < sayi; i++) mesh.setColorAt(i, c0);
  let izler = [], vRef = 1, olcek = 1, kuyruk = kuyruk0, sinir = sayi;
  const M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  const nokta = (iz, tau, out) => {
    const n = iz.hiz.length, u = Math.min(n - 1.001, Math.max(0, tau / iz.dt)), i = Math.floor(u), f = u - i;
    out.set(iz.p[i * 3] * (1 - f) + iz.p[i * 3 + 3] * f, iz.p[i * 3 + 1] * (1 - f) + iz.p[i * 3 + 4] * f, iz.p[i * 3 + 2] * (1 - f) + iz.p[i * 3 + 5] * f);
    return iz.hiz[i] * (1 - f) + iz.hiz[Math.min(n - 1, i + 1)] * f;
  };
  return {
    mesh,
    /** izler + hız ölçeği (renk için) + görsel ölçek (yarıçap çarpanı) */
    izleriKur(yeni, { hizRef = 1, kalinlik = 1, kuyrukS = null, izBasina = Infinity } = {}) { izler = yeni.filter(z => z.hiz.length > 2); vRef = hizRef; olcek = kalinlik; if (kuyrukS) kuyruk = kuyrukS; sinir = Math.min(sayi, izler.length * izBasina); },
    /** t: simülasyon saniyesi (gerçek zaman × ağır çekim) */
    guncelle(t) {
      const m = izler.length;
      for (let i = 0; i < sayi; i++) {
        if (!m || i >= sinir) { M4.makeScale(0, 0, 0); mesh.setMatrixAt(i, M4); continue; }
        const iz = izler[i % m], T = iz.dt * (iz.hiz.length - 1);
        /* iz içindeki sıra k: faz frac(k·φ) (altın oran: eşit dağılım); izler arası kaydırma frac(j·√2) */
        const j = i % m, k = Math.floor(i / m);
        const faz = (((k * ALTIN) + j * 0.41421356) % 1) * T;
        const tau = (((t + faz) % T) + T) % T;
        const hz = nokta(iz, tau, a);
        nokta(iz, Math.max(0, tau - kuyruk), b);
        d.subVectors(b, a); const L = d.length();
        /* iz başında ve sonunda sön: parçacık havada doğup kaybolmaz, incelir */
        const kenar = Math.min(1, tau / (0.12 * T), (T - tau) / (0.12 * T));
        const r = yaricap * olcek * Math.max(0, kenar);
        if (L < 1e-5 || r <= 0) { M4.makeScale(0, 0, 0); mesh.setMatrixAt(i, M4); continue; }
        q.setFromUnitVectors(Y, d.multiplyScalar(1 / L));
        s.set(r, L, r);
        M4.compose(a, q, s); mesh.setMatrixAt(i, M4);
        c.copy(c0).lerp(c1, Math.min(1, hz / vRef)); mesh.setColorAt(i, c);
      }
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    },
  };
}

/**
 * İzleri bir hız alanında RK2 ile tümleştirir. alan(p:[x,y,z]) → [vx,vy,vz] (m/s).
 * tohumlar: [[x,y,z]], dt: s, en çok adim; cikis(p) true olunca durur.
 */
export function izUret(alan, tohumlar, { dt = 0.02, adim = 400, cikis = () => false } = {}) {
  const izler = [];
  for (const t0 of tohumlar) {
    const P = [], H = [];
    let p = t0.slice();
    for (let k = 0; k < adim; k++) {
      const v1 = alan(p);
      const pm = [p[0] + v1[0] * dt / 2, p[1] + v1[1] * dt / 2, p[2] + v1[2] * dt / 2];
      const v2 = alan(pm);
      P.push(p[0], p[1], p[2]); H.push(Math.hypot(v2[0], v2[1], v2[2]));
      p = [p[0] + v2[0] * dt, p[1] + v2[1] * dt, p[2] + v2[2] * dt];
      if (cikis(p)) break;
    }
    izler.push({ p: new Float32Array(P), hiz: new Float32Array(H), dt });
  }
  return izler;
}

/* ── rotor diski hız alanı: halka mesh, köşe renkleri bağıl hızdan ── */
export function hizDiski(R, r0 = 0.15 * R, { halka = 18, dilim = 144, opaklik = 0.62 } = {}) {
  const geo = new THREE.RingGeometry(r0, R, dilim, halka);
  const renk = new Float32Array(geo.attributes.position.count * 4);
  geo.setAttribute('color', new THREE.BufferAttribute(renk, 4));     // RGBA: yavaş bölge saydam
  const mat = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: opaklik, depthWrite: false, side: THREE.DoubleSide });
  mat.toneMapped = false;
  const mesh = new THREE.Mesh(geo, mat);
  mesh.renderOrder = 1;
  return {
    mesh,
    /** f(r, phi) → [r, g, b, a?] 0..1 doğrusal; phi: +X'ten saat tersi (kit çerçevesi) */
    boya(f) {
      const p = geo.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i);
        const [r, g, b, a = 1] = f(Math.hypot(x, y), Math.atan2(y, x));
        renk[i * 4] = r; renk[i * 4 + 1] = g; renk[i * 4 + 2] = b; renk[i * 4 + 3] = a;
      }
      geo.attributes.color.needsUpdate = true;
    },
  };
}

/** sRGB onaltılık → doğrusal [r,g,b] */
export function dogrusalRenk(hex) { const c = new THREE.Color(hex); return [c.r, c.g, c.b]; }
/** a, b doğrusal renkler arası karışım */
export const karis = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
