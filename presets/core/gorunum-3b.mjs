/* gorunum-3b.mjs — mimarlık sahneleri için ortak görünüm katmanı ("Blender estetiği", tarayıcıda).
 *
 * docs/mimari-3b-plan.md §2. three çağırandan verilir; bu modül onu içe aktarmaz (tek kopya kuralı, lab-three.mjs gibi).
 *
 *   Blender'da            burada
 *   ─────────────────     ──────────────────────────────────────────────────────────────────────────
 *   Bevel değiştiricisi   pahliKutu: ExtrudeGeometry pahı — kenar ışığı yakalar (gerçek taşın kırık kenarı)
 *   Nishita / HDRI gök    gokHaritasi: CIE açık gök ışıklılık dağılımından JS'te üretilen equirect → arka plan + PMREM
 *   Güneş lambası         gunduzIsigi: güneş konumu hesaplanır (NOAA yaklaşımı), şiddet oranları ENVIRONMENTS.earth'ten
 *   Cycles AO             sonIsleme: ekran uzayı ortam örtmesi (derinlikten), iki taraflı bulanıklaştırma
 *   AgX görünüm dönüşümü  three AgXToneMapping (son geçişte, kendi çıktı gölgelendiricimiz)
 *   Film greni            son geçişte belirleyici gren + hafif vinyet
 *   Principled BSDF       tasMalzemesi: MeshPhysicalMaterial + dünya uzayında gürültüden damar, ton ve pürüz
 *   Kil (clay) render     kilMalzemesi: tek mat malzeme, biçimi ve gölgeyi okutur
 *
 * DÜRÜST SINIR: Cycles ışın izleme değildir. Dolaylı ışık sekmeleri gök haritası + yer sıçramasıyla, temas karartması
 * ekran uzayı AO ile yaklaşıklanır; AO renge çarpılır (yalnız dolaylı ışığa değil) — gücü bu yüzden sınırlı tutulur.
 *
 * Her ışık kaynağını adlandırır (scene-lighting.mjs ilkesi): userData.source. */

import { ENVIRONMENTS } from './light-math.mjs';
import { insanKur, DURUSLAR } from './insan-figur.mjs';

const D2R = Math.PI / 180;

/* ── belirleyici rastgele ── */
export function tohumlu(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/* ── güneş konumu ────────────────────────────────────────────────────────────────────────────────
 * NOAA güneş hesaplayıcısının kesirli yıl yaklaşımı (denklem zamanı + sapma, Spencer 1971 serileri).
 * Doğruluk ≈ 0,5° mertebesindedir; sahne aydınlatması için yeterli, gök mekaniği için değil.
 * Kaynak: NOAA Global Monitoring Laboratory, "General Solar Position Calculations" (bellekten; bu oturumda okunmadı).
 * Çıkış: yükseklik (°, ufuktan), azimut (°, kuzeyden saat yönünde). */
export function gunesKonumu(enlem, boylam, tarihUTC) {
  const t = tarihUTC instanceof Date ? tarihUTC : new Date(tarihUTC);
  const yilBas = Date.UTC(t.getUTCFullYear(), 0, 1);
  const gun = Math.floor((t.getTime() - yilBas) / 864e5) + 1;
  const saat = t.getUTCHours() + t.getUTCMinutes() / 60 + t.getUTCSeconds() / 3600;
  const g = 2 * Math.PI / 365 * (gun - 1 + (saat - 12) / 24);
  const dz = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const sapma = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const gercekSaat = saat * 60 + dz + 4 * boylam;               // dakika, gerçek güneş zamanı
  const ha = (gercekSaat / 4 - 180) * D2R;                       // saat açısı
  const phi = enlem * D2R;
  const cosZ = Math.sin(phi) * Math.sin(sapma) + Math.cos(phi) * Math.cos(sapma) * Math.cos(ha);
  const z = Math.acos(Math.max(-1, Math.min(1, cosZ)));
  let az = Math.atan2(Math.sin(ha), Math.cos(ha) * Math.sin(phi) - Math.tan(sapma) * Math.cos(phi)) / D2R + 180;
  az = ((az % 360) + 360) % 360;
  return { yukseklik: 90 - z / D2R, azimut: az, sapma: sapma / D2R };
}

/** Güneşe doğru birim vektör; dünya: x doğu, y yukarı, z güney (kuzey = −z). */
export function gunesYonu(yukseklik, azimut) {
  const e = yukseklik * D2R, a = azimut * D2R;
  return [Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)];
}

/* ── gök ─────────────────────────────────────────────────────────────────────────────────────────
 * Işıklılık dağılımı: CIE genel gök, tip 12 "açık gök, düşük bulanıklık" — L(γ,Z)/Lz = f(γ)·φ(Z) / (f(Zs)·φ(0)),
 *   φ(Z) = 1 + a·exp(b / cos Z),   f(γ) = 1 + c·(exp(dγ) − exp(dπ/2)) + e·cos²γ,   a=−1, b=−0,32, c=10, d=−3, e=0,45.
 * Kaynak: CIE S 011/E:2003 (ISO 15469) — katsayılar bellekten, bu oturumda belgeden okunmadı.
 * Renk: tepe mavisinden ufuk beyazına, güneş çevresinde sıcak beyaza karışım — renk göz kararıdır (ilan ediyorum);
 * ışıklılığın DAĞILIMI ve TOPLAMI ölçülüdür: yatay düzlemdeki gök aydınlığı / güneş normal aydınlığı =
 * ENVIRONMENTS.earth.skyLux / sunLux (12 000 / 100 000) olacak biçimde sayısal tümlemeyle ölçeklenir. */
const CIE12 = { a: -1, b: -0.32, c: 10, d: -3, e: 0.45 };
const phiZ = Z => 1 + CIE12.a * Math.exp(CIE12.b / Math.max(0.01, Math.cos(Z)));
const fG = g => 1 + CIE12.c * (Math.exp(CIE12.d * g) - Math.exp(CIE12.d * Math.PI / 2)) + CIE12.e * Math.cos(g) ** 2;

export function gokHaritasi(THREE, { gunes = [0.5, 0.6, -0.4], en = 512, anahtar = 3, yerAlbedo = [0.32, 0.29, 0.25], ortam = 'earth' } = {}) {
  const env = ENVIRONMENTS[ortam];
  const gl = Math.hypot(...gunes), sx = gunes[0] / gl, sy = gunes[1] / gl, sz = gunes[2] / gl;
  const Zs = Math.acos(sy), norm = fG(Zs) * phiZ(0);
  const boy = en / 2, veri = new Float32Array(en * boy * 4);
  const TEPE = [0.10, 0.30, 0.95], UFUK = [0.62, 0.74, 0.92], GUNES = [1.0, 0.92, 0.78];
  /* 1) ham dağılım + yatay düzleme düşen aydınlık (cos ağırlıklı, katı açı = cos(enlem) dθ dφ) */
  const ham = new Float32Array(en * boy * 3);
  let E = 0;
  for (let j = 0; j < boy; j++) {
    const v = (j + 0.5) / boy, fi = (v - 0.5) * Math.PI, dy = Math.sin(fi), r = Math.cos(fi);
    for (let i = 0; i < en; i++) {
      const u = (i + 0.5) / en, teta = (u - 0.5) * Math.PI * 2;
      const dx = r * Math.cos(teta), dz = r * Math.sin(teta);
      const k = (j * en + i) * 3;
      if (dy <= 0) continue;
      const Z = Math.acos(dy), g = Math.acos(Math.max(-1, Math.min(1, dx * sx + dy * sy + dz * sz)));
      const L = fG(g) * phiZ(Z) / norm;
      const ufukluk = Math.pow(1 - dy, 3), yakin = Math.exp(-g * 3.2);
      for (let c = 0; c < 3; c++) ham[k + c] = L * ((TEPE[c] * (1 - ufukluk) + UFUK[c] * ufukluk) * (1 - yakin) + GUNES[c] * yakin);
      const lum = 0.2126 * ham[k] + 0.7152 * ham[k + 1] + 0.0722 * ham[k + 2];
      E += lum * dy * r * (Math.PI / boy) * (2 * Math.PI / en);
    }
  }
  /* 2) ölçek: gök yatay aydınlığı = anahtar · skyLux/sunLux (güneş ışığının şiddeti `anahtar` normal aydınlığa karşılık gelir) */
  const gokOran = env.skyLux / env.sunLux, olcek = anahtar * gokOran / E;
  /* sis ve pus rengi: ufuk bandının (yükseklik 0–3°) ortalama radyansı — uzak zemin ve ufkun altı göğe dikişsiz karışır */
  const ufuk = [0, 0, 0]; let uSay = 0;
  for (let j = 0; j < boy; j++) {
    const dy = Math.sin(((j + 0.5) / boy - 0.5) * Math.PI); if (dy <= 0 || dy > 0.052) continue;
    for (let i = 0; i < en; i++) { const h = (j * en + i) * 3; ufuk[0] += ham[h]; ufuk[1] += ham[h + 1]; ufuk[2] += ham[h + 2]; uSay++; }
  }
  for (let c = 0; c < 3; c++) ufuk[c] *= olcek / Math.max(1, uSay);
  /* 3) yer: Lambert yansıtıcı, radyans = albedo · (güneşin yatay aydınlığı + gök) / π */
  const yerE = anahtar * Math.max(0, sy) + anahtar * gokOran;
  for (let j = 0; j < boy; j++) {
    const v = (j + 0.5) / boy, dy = Math.sin((v - 0.5) * Math.PI);
    for (let i = 0; i < en; i++) {
      const k = (j * en + i), o = k * 4, h = k * 3;
      if (dy > 0) { veri[o] = ham[h] * olcek; veri[o + 1] = ham[h + 1] * olcek; veri[o + 2] = ham[h + 2] * olcek; }
      else {
        /* ufkun hemen altında pus: yer rengine gök ufuk rengiyle yumuşak geçiş (keskin ufuk çizgisi Blender'da da yoktur) */
        const p = Math.exp(dy * 5);
        for (let c = 0; c < 3; c++) veri[o + c] = (yerAlbedo[c] * yerE / Math.PI) * (1 - p) + ufuk[c] * p;
      }
      veri[o + 3] = 1;
    }
  }
  const doku = new THREE.DataTexture(veri, en, boy, THREE.RGBAFormat, THREE.FloatType);
  doku.mapping = THREE.EquirectangularReflectionMapping; doku.colorSpace = THREE.LinearSRGBColorSpace;
  doku.magFilter = THREE.LinearFilter; doku.minFilter = THREE.LinearFilter; doku.needsUpdate = true;

  return { doku, gokOran, ufuk, kaynak: { gok: `CIE tip 12 açık gök; yatay gök aydınlığı = ${env.skyLux} lx`, gunes: `güneş normal aydınlığı ${env.sunLux} lx`, yer: `yer sıçraması, albedo ${yerAlbedo.join('/')}` } };
}

/** Gök + güneş: arka plan ve ortam haritası (PMREM) aynı haritadan; güneş gölgeli yönlü ışık. Hepsi adlandırılmış. */
export function gunduzIsigi(THREE, renderer, scene, { gunes, anahtar = 3, golgeAlan = 60, golgeHarita = 4096, yerAlbedo } = {}) {
  const gok = gokHaritasi(THREE, { gunes, anahtar, yerAlbedo });
  const pm = new THREE.PMREMGenerator(renderer);
  const env = pm.fromEquirectangular(gok.doku).texture; pm.dispose();
  scene.environment = env; scene.background = gok.doku;
  scene.userData.isikKaynak = gok.kaynak;
  const isik = new THREE.DirectionalLight(0xffffff, anahtar);   // beyaz denge güneşe (scene-lighting.mjs sunColorRGB gerekçesi)
  isik.userData.source = `Güneş — ${gok.kaynak.gunes}`;
  isik.castShadow = true; isik.shadow.mapSize.set(golgeHarita, golgeHarita);
  isik.shadow.bias = -0.00025; isik.shadow.normalBias = 0.035; isik.shadow.radius = 3;
  Object.assign(isik.shadow.camera, { left: -golgeAlan, right: golgeAlan, top: golgeAlan, bottom: -golgeAlan, near: 1, far: golgeAlan * 6 });
  const g = new THREE.Vector3(...gunes).normalize();
  isik.position.copy(g).multiplyScalar(golgeAlan * 3); isik.target.position.set(0, 0, 0);
  scene.add(isik, isik.target);
  return { isik, env, gok, yon: g };
}

/* ── renderer ── */
export function kurRenderer(THREE, kap, { disa = false, pozlama = 1 } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: false, preserveDrawingBuffer: disa, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = pozlama;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  kap.appendChild(renderer.domElement);
  return renderer;
}

/* ── geometri yardımcıları ── */

/** Pahlı kutu: merkezde, w (x) × h (y) × d (z); pah metre. Blender bevel'in karşılığı. */
export function pahliKutu(THREE, w, h, d, pah = 0.02, seg = 2) {
  const p = Math.min(pah, w / 4, h / 4, d / 4);
  const s = new THREE.Shape();
  s.moveTo(-w / 2 + p, -h / 2 + p); s.lineTo(w / 2 - p, -h / 2 + p); s.lineTo(w / 2 - p, h / 2 - p); s.lineTo(-w / 2 + p, h / 2 - p); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * p, bevelEnabled: true, bevelThickness: p, bevelSize: p, bevelSegments: seg, curveSegments: 1 });
  g.translate(0, 0, -(d - 2 * p) / 2);
  g.computeVertexNormals();
  return g;
}

/** Sabit renk özniteliği (blok başına ton farkı için; malzeme vertexColors kullanır). */
export function boya(THREE, g, rgb) {
  const n = g.attributes.position.count, c = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { c[i * 3] = rgb[0]; c[i * 3 + 1] = rgb[1]; c[i * 3 + 2] = rgb[2]; }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g;
}

/** Geometrileri tek indekssiz geometride birleştirir: position, normal, color (yoksa beyaz). */
export function birlestir(THREE, liste) {
  const ni = liste.map(g => (g.index ? g.toNonIndexed() : g));
  let n = 0; for (const g of ni) n += g.attributes.position.count;
  const P = new Float32Array(n * 3), N = new Float32Array(n * 3), C = new Float32Array(n * 3);
  let o = 0;
  for (const g of ni) {
    const c = g.attributes.position.count;
    P.set(g.attributes.position.array.subarray(0, c * 3), o * 3);
    if (!g.attributes.normal) g.computeVertexNormals();
    N.set(g.attributes.normal.array.subarray(0, c * 3), o * 3);
    if (g.attributes.color) C.set(g.attributes.color.array.subarray(0, c * 3), o * 3); else C.fill(1, o * 3, (o + c) * 3);
    o += c;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(P, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(N, 3));
  out.setAttribute('color', new THREE.BufferAttribute(C, 3));
  out.computeBoundingSphere(); out.computeBoundingBox();
  return out;
}


/* Bozulma enjeksiyonu (bütün malzemeler aynı yoldan): bozulma = { uniforms, glsl, anahtar, pars?, begin?, normal? }
 *   glsl    vec3 bozul(vec3 dunya, vec3 yerel) — dünya konumuna uygulanır
 *   begin   begin_vertex'ten sonra yerel `transformed` üzerinde ek kod (ör. yiv oyma)
 *   normal  beginnormal_vertex'ten sonra `objectNormal` üzerinde ek kod */
function enjekte(sh, bozulma) {
  if (bozulma) Object.assign(sh.uniforms, bozulma.uniforms);
  sh.vertexShader = sh.vertexShader
    .replace('#include <common>', `#include <common>
varying vec3 vDunya;
${bozulma ? (bozulma.pars ?? '') + bozulma.glsl : ''}`)
    .replace('#include <begin_vertex>', `#include <begin_vertex>
${bozulma?.begin ?? ''}`)
    .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
${bozulma?.normal ?? ''}`)
    .replace('#include <project_vertex>', projeKodu(!!bozulma))
    .replace('#include <worldpos_vertex>', dunyaKodu(!!bozulma));
}

/* ── malzemeler ─────────────────────────────────────────────────────────────────────────────────── */

const GURULTU_GLSL = /* glsl */`
float g3h(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float g3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(g3h(i), g3h(i + vec3(1,0,0)), f.x), mix(g3h(i + vec3(0,1,0)), g3h(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(g3h(i + vec3(0,0,1)), g3h(i + vec3(1,0,1)), f.x), mix(g3h(i + vec3(0,1,1)), g3h(i + vec3(1,1,1)), f.x), f.y), f.z); }
float gfbm(vec3 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a * g3(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
`;

/**
 * Taş malzemesi. `renk` taşın albedosu (doğrusal değil, sRGB hex), `damar` mermer damar gücü, `leke` yağmur izi gücü,
 * `bozulma` bir { uniforms, glsl } nesnesi: glsl `vec3 bozul(vec3 dunya, vec3 yerel)` tanımlar ve köşe dünya
 * konumuna uygulanır (Parthenon incelik abartması bunu kullanır). Aynı bozulma gölge derinlik malzemesine de verilir.
 */
export function tasMalzemesi(THREE, { renk = '#e2d6c2', puruz = 0.62, damar = 0.35, leke = 0.4, olcek = 1.6, bozulma = null, vertexColors = true, ad = 'taş' } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(renk), roughness: puruz, metalness: 0, vertexColors, specularIntensity: 0.45, sheen: 0.15, sheenRoughness: 0.9, sheenColor: new THREE.Color('#fff6e8') });
  m.name = ad;
  m.userData.tas = { damar, leke, olcek };
  m.onBeforeCompile = sh => {
    sh.uniforms.uDamar = { value: damar }; sh.uniforms.uLeke = { value: leke }; sh.uniforms.uOlcek = { value: olcek };
    enjekte(sh, bozulma);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vDunya;\nuniform float uDamar, uLeke, uOlcek;\n${GURULTU_GLSL}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec3 q = vDunya * uOlcek;
        float n1 = gfbm(q * 0.7), n2 = gfbm(q * 3.1 + 5.0);
        float dmr = 1.0 - smoothstep(0.0, 0.06, abs(sin(q.x * 0.9 + q.y * 0.35 + q.z * 0.6 + n1 * 7.0)));
        float iz = gfbm(vec3(vDunya.x * 2.2, vDunya.y * 0.18, vDunya.z * 2.2));
        diffuseColor.rgb *= (0.93 + 0.12 * n2) * (1.0 - uDamar * 0.22 * dmr);
        diffuseColor.rgb *= mix(vec3(1.0), vec3(0.80, 0.76, 0.70), uLeke * smoothstep(0.45, 0.8, iz));`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + (gfbm(vDunya * uOlcek * 6.0) - 0.5) * 0.25, 0.25, 1.0);`);
  };
  m.customProgramCacheKey = () => `tas-${bozulma ? bozulma.anahtar : 'yok'}`;
  return m;
}

/** Kil: biçim ve gölge; ton farkları (vertexColors) kapalı. */
export function kilMalzemesi(THREE, { bozulma = null } = {}) {
  const m = new THREE.MeshStandardMaterial({ color: new THREE.Color('#cfc9c0'), roughness: 0.92, metalness: 0 });
  m.name = 'kil';
  if (bozulma) {
    m.onBeforeCompile = sh => enjekte(sh, bozulma);
    m.customProgramCacheKey = () => `kil-${bozulma.anahtar}`;
  }
  return m;
}

/** Gölge derinlik malzemesi: aynı bozulmayla (yoksa abartılmış yapının gölgesi gerçek yapınınki kalır). */
export function derinlikMalzemesi(THREE, bozulma) {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  m.onBeforeCompile = sh => enjekte(sh, bozulma);
  m.customProgramCacheKey = () => `derinlik-${bozulma.anahtar}`;
  return m;
}

/* köşe: yerel → (örnek) → dünya → bozulma → görüş. vDunya bozulmadan ÖNCEKİ dünya konumudur: doku abartmayla kaymaz. */
function projeKodu(boz) {
  return `vec4 dunyaK = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
  dunyaK = instanceMatrix * dunyaK;
#endif
  dunyaK = modelMatrix * dunyaK;
  vDunya = dunyaK.xyz;
  ${boz ? 'dunyaK.xyz = bozul(dunyaK.xyz, transformed);' : ''}
  vec4 mvPosition = viewMatrix * dunyaK;
  gl_Position = projectionMatrix * mvPosition;`;
}
function dunyaKodu(boz) {
  return `#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
  vec4 worldPosition = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
  worldPosition = instanceMatrix * worldPosition;
#endif
  worldPosition = modelMatrix * worldPosition;
  ${boz ? 'worldPosition.xyz = bozul(worldPosition.xyz, transformed);' : ''}
#endif`;
}

/* ── son işleme: ekran uzayı AO + AgX + gren ─────────────────────────────────────────────────────── */

const TAM_EKRAN_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';

export function sonIsleme(THREE, renderer, scene, kamera, { aoYaricap = 1.2, aoGuc = 0.9, gren = 0.03, vinyet = 0.22, ornek = 4, doygunluk = 1.18, kontrast = 0.35 } = {}) {
  const boyutV = new THREE.Vector2();
  const derinlik = new THREE.DepthTexture(1, 1); derinlik.type = THREE.UnsignedIntType;
  const ana = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: ornek, depthTexture: derinlik, depthBuffer: true });
  const aoRT = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
  const aoRT2 = aoRT.clone();
  const dortgen = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  const ortoK = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const ortak = { tDerinlik: { value: derinlik }, uProjTers: { value: new THREE.Matrix4() }, uProj: { value: new THREE.Matrix4() }, uCoz: { value: new THREE.Vector2(1, 1) } };

  const aoMalz = new THREE.ShaderMaterial({
    uniforms: { ...ortak, uYaricap: { value: aoYaricap }, uGuc: { value: aoGuc } },
    vertexShader: TAM_EKRAN_V,
    fragmentShader: /* glsl */`
      varying vec2 vUv; uniform sampler2D tDerinlik; uniform mat4 uProjTers, uProj; uniform vec2 uCoz; uniform float uYaricap, uGuc;
      vec3 gorus(vec2 uv){ float d = texture2D(tDerinlik, uv).x; vec4 p = uProjTers * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
      float h12(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main(){
        float d0 = texture2D(tDerinlik, vUv).x;
        if (d0 >= 0.99999) { gl_FragColor = vec4(1.0); return; }
        vec3 P = gorus(vUv);
        vec3 N = normalize(cross(dFdx(P), dFdy(P)));
        /* ekranda örnek yarıçapı: uYaricap metrenin bu derinlikteki piksel karşılığı */
        float rEkran = uYaricap * uProj[1][1] / max(0.1, -P.z) * 0.5;
        float aci = h12(gl_FragCoord.xy) * 6.2831853, top = 0.0;
        const int K = 14;
        for (int i = 0; i < K; i++){
          float t = (float(i) + 0.5) / float(K);
          float a = aci + float(i) * 2.3999632;
          vec2 o = vec2(cos(a), sin(a)) * t * rEkran;
          vec3 Q = gorus(vUv + o * vec2(uCoz.y / uCoz.x, 1.0));
          vec3 v = Q - P; float vv = dot(v, v);
          float w = 1.0 - smoothstep(0.0, uYaricap * uYaricap * 4.0, vv);
          top += w * max(0.0, dot(v, N) - 0.02 * -P.z) / (vv + 0.05);
        }
        float ao = clamp(1.0 - uGuc * 2.2 * top / float(K), 0.0, 1.0);
        gl_FragColor = vec4(vec3(ao), 1.0);
      }`,
    depthWrite: false, depthTest: false,
  });
  /* iki taraflı (derinlik farkına duyarlı) ayrık bulanıklaştırma: yatay + dikey */
  const bulanik = yon => new THREE.ShaderMaterial({
    uniforms: { ...ortak, tAO: { value: null }, uYon: { value: new THREE.Vector2(...yon) } },
    vertexShader: TAM_EKRAN_V,
    fragmentShader: /* glsl */`
      varying vec2 vUv; uniform sampler2D tAO, tDerinlik; uniform vec2 uYon, uCoz; uniform mat4 uProjTers;
      float lin(vec2 uv){ float d = texture2D(tDerinlik, uv).x; vec4 p = uProjTers * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return -p.z / p.w; }
      void main(){
        float z0 = lin(vUv), s = 0.0, w = 0.0;
        for (int i = -4; i <= 4; i++){
          vec2 uv = vUv + uYon * float(i) / uCoz;
          float z = lin(uv), k = exp(-float(i * i) / 10.0) * (1.0 - smoothstep(0.0, 0.04 * z0, abs(z - z0)));
          s += texture2D(tAO, uv).r * k; w += k;
        }
        gl_FragColor = vec4(vec3(s / max(w, 1e-4)), 1.0);
      }`,
    depthWrite: false, depthTest: false,
  });
  const bulX = bulanik([1, 0]), bulY = bulanik([0, 1]);
  const cikis = new THREE.ShaderMaterial({
    uniforms: { tRenk: { value: ana.texture }, tAO: { value: aoRT.texture }, uAOAcik: { value: 1 }, uGren: { value: gren }, uVinyet: { value: vinyet }, uZaman: { value: 0 }, uDoygunluk: { value: doygunluk }, uKontrast: { value: kontrast } },
    vertexShader: TAM_EKRAN_V,
    fragmentShader: /* glsl */`
      varying vec2 vUv; uniform sampler2D tRenk, tAO; uniform float uAOAcik, uGren, uVinyet, uZaman, uDoygunluk, uKontrast;
      float h12(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main(){
        vec4 c = texture2D(tRenk, vUv);
        float ao = mix(1.0, texture2D(tAO, vUv).r, uAOAcik);
        c.rgb *= ao;
        vec2 q = vUv - 0.5; c.rgb *= 1.0 - uVinyet * dot(q, q) * 2.2;
        gl_FragColor = vec4(c.rgb, 1.0);
        #include <tonemapping_fragment>
        /* görünüm (Blender'daki AgX "Punchy" görünümünün karşılığı): hafif doygunluk ve S eğrisi */
        float lum = dot(gl_FragColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        gl_FragColor.rgb = max(vec3(0.0), mix(vec3(lum), gl_FragColor.rgb, uDoygunluk));
        gl_FragColor.rgb = mix(gl_FragColor.rgb, gl_FragColor.rgb * gl_FragColor.rgb * (3.0 - 2.0 * gl_FragColor.rgb), uKontrast);
        #include <colorspace_fragment>
        gl_FragColor.rgb += (h12(gl_FragCoord.xy + uZaman) - 0.5) * uGren;
      }`,
    depthWrite: false, depthTest: false,
  });

  function boyut(w, h) {
    const pr = renderer.getPixelRatio(), W = Math.max(1, Math.floor(w * pr)), H = Math.max(1, Math.floor(h * pr));
    ana.setSize(W, H); aoRT.setSize(Math.ceil(W / 2), Math.ceil(H / 2)); aoRT2.setSize(Math.ceil(W / 2), Math.ceil(H / 2));
    ortak.uCoz.value.set(Math.ceil(W / 2), Math.ceil(H / 2));
  }
  function gec(malz, hedef) { dortgen.material = malz; renderer.setRenderTarget(hedef); renderer.render(dortgen, ortoK); }
  let sayac = 0;
  function ciz({ ao = true } = {}) {
    renderer.getSize(boyutV);
    renderer.setRenderTarget(ana); renderer.render(scene, kamera);
    ortak.uProj.value.copy(kamera.projectionMatrix); ortak.uProjTers.value.copy(kamera.projectionMatrixInverse);
    if (ao) {
      gec(aoMalz, aoRT);
      bulX.uniforms.tAO.value = aoRT.texture; gec(bulX, aoRT2);
      bulY.uniforms.tAO.value = aoRT2.texture; gec(bulY, aoRT);
    }
    cikis.uniforms.uAOAcik.value = ao ? 1 : 0; cikis.uniforms.uZaman.value = (sayac++ % 64) * 1.7;
    gec(cikis, null);
  }
  return { ciz, boyut, ayar: { ao: aoMalz.uniforms, cikis: cikis.uniforms } };
}

/* ── ölçek insanı: Le Corbusier Modulor boyu 1,83 m (en.wikipedia.org/wiki/Modulor, [D] plan §0) ── */
export const MODULOR_BOY = 1.83;
export function olcekInsani(THREE, malz) {
  /* Ortak insan iskeleti (insan-figur): eklemleri anatomik yerinde, rahat ayakta duruşta; kapsül gövde ve
     kalçadan sarkan düz çubuk bacaklar ölçek için bile yanlış bir insan söylüyordu. Taban y = 0, +Y yukarı. */
  const f = insanKur(THREE, { boy: MODULOR_BOY, yukariY: true, malzeme: malz, sacTip: 'yok' });
  f.uygula(DURUSLAR.ayakta);
  const g = new THREE.Group(); g.add(f.kok);
  g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  g.userData.boy = MODULOR_BOY;
  g.userData.insan = f;
  return g;
}
