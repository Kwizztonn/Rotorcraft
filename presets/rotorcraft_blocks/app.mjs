/* rotorcraft_blocks — helikopter blok stüdyosu.
 *
 * Üç kip, tek birincil eylem ("Montajı oynat"):
 *   Bloklar    tek blok, stüdyoda büyük ve dönerek; teknik künye panelde
 *   Birleştir  blokların sırayla yerine oturduğu montaj; sonunda rotor döner
 *   Patlat     core/exploded-kit explodeObject ile patlatılmış görünüm
 *
 * URL: ?kip=bloklar|birlestir|patlat  ?blok=<id>  ?t=<sn> (zamanı dondurur)
 *      ?export=1 (yalnız sahne)  ?k=0..1 (patlatma)  ?kol= ?boy= ?yan= (derece)  ?donus=1
 */
import * as THREE from 'three';
import { OrbitControls } from '../moon_advanced/vendor/controls/OrbitControls.js';
import { studyoOrtami } from '../core/studyo-ortami.mjs';
import { explodeObject, fitCameraToBox } from '../core/exploded-kit.mjs';
import { assemblyFromScene } from '../core/exploded-scene.mjs';
import { createAssembly } from '../core/assembly.mjs';
import {
  BLOKLAR, MONTAJ_SIRASI, OLCU, KUYRUK_ORANI, heliMalzemeleri, blokKur, helikopterKur,
  rotorGuncelle, rotorAzimutu, montajPozu, montajToplamSure, heliMontajBeyani,
} from './heli-parcalar.mjs';
import { tipSpeed, fmt } from './rotorcraft-model.mjs';
/* yüzde işareti sayfanın dilinde: Türkçe %100, İngilizce 100% */
const yuzde = (v) => ((document.documentElement.lang || 'tr').startsWith('en') ? `${v}%` : `%${v}`);

/* ── parametreler ─────────────────────────────────────────────────── */
const q = new URLSearchParams(location.search);
if (q.get('export') === '1') document.documentElement.dataset.export = 'true';
const sayi = (k, d, lo, hi) => (q.has(k) && Number.isFinite(Number(q.get(k))) ? Math.min(hi, Math.max(lo, Number(q.get(k)))) : d);
const azalt = matchMedia('(prefers-reduced-motion: reduce)').matches;
const sabitT = q.has('t') ? sayi('t', 0, 0, 600) : null;          // ?t= sabit zaman sözleşmesi
const KIPLER = ['bloklar', 'birlestir', 'patlat'];
const ROTOR_BLOK = new Set(['rotor-basligi', 'ana-palalar', 'kuyruk-rotoru']);
const YAVAS = 1 / 14;                // görüntü ağır çekimi: 385 dev/dk → 27,5 dev/dk ekranda
const durum = {
  kip: KIPLER.includes(q.get('kip')) ? q.get('kip') : 'bloklar',
  blok: BLOKLAR.some(b => b.id === q.get('blok')) ? q.get('blok') : 'govde',
  kipT: sabitT ?? 0,
  akiyor: sabitT === null && !azalt,
  rotor: q.get('donus') === '1',
  kol: sayi('kol', 6, 0, 16), boy: sayi('boy', 0, -8, 8), yan: sayi('yan', 0, -8, 8),
  patlatK: sayi('k', 1, 0, 1),
};

const $ = (s) => document.querySelector(s);
const sahneEl = $('#sahne');
/* Hata ekranı: WebGL yoksa ya da kurulum düşerse boş sahne yerine ne olduğunu söyle. */
function hataGoster(e) {
  const el = $('#yukleniyor'); el.hidden = false;
  el.textContent = `Sahne kurulamadı: ${e?.message || e}. Bu sayfa WebGL ister; donanım hızlandırma kapalıysa açıp yenileyin.`;
}
addEventListener('error', (e) => hataGoster(e.error || e.message));
addEventListener('unhandledrejection', (e) => hataGoster(e.reason));

/* ── three: renderer, ortam, ışık, zemin ──────────────────────────── */
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.domElement.setAttribute('aria-hidden', 'true');
sahneEl.prepend(renderer.domElement);

const scene = new THREE.Scene();
scene.environment = studyoOrtami(THREE, renderer, { yukari: 'z', guc: 1 });
scene.environmentIntensity = 1.0;

const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 400);
camera.up.set(0, 0, 1);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.495;

/* Anahtar ışık: sıcak, sol-ön-yukarıdan; tek gölge kaynağı. Kenar: soğuk, arkadan. */
const anahtar = new THREE.DirectionalLight(0xfff1e0, 2.4);
anahtar.castShadow = true;
anahtar.shadow.mapSize.set(2048, 2048);
anahtar.shadow.bias = -0.0002;
anahtar.shadow.normalBias = 0.02;
anahtar.shadow.radius = 3;
scene.add(anahtar, anahtar.target);
const kenar = new THREE.DirectionalLight(0xbfd4ff, 0.9);
kenar.position.set(-8, -9, 6);
scene.add(kenar);
/* Kamera helikopterin SOL yanından bakar (kuyruk rotoru solda, +Y): anahtar ışık da o yanda. */
const ANAHTAR_YON = new THREE.Vector3(0.50, 0.66, 0.86).normalize();

/* Zemin: koyu, pürüzlü, kenara doğru sönen yuvarlak — gölge yumuşak düşer. */
function zeminAlfa() {
  const S = 256, cv = document.createElement('canvas'); cv.width = cv.height = S;
  const c = cv.getContext('2d');
  const g = c.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2);
  g.addColorStop(0, '#fff'); g.addColorStop(0.45, '#bbb'); g.addColorStop(1, '#000');
  c.fillStyle = g; c.fillRect(0, 0, S, S);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.NoColorSpace; return t;
}
const zemin = new THREE.Mesh(new THREE.CircleGeometry(1, 96),
  new THREE.MeshStandardMaterial({ color: 0x15181d, roughness: 0.94, metalness: 0, alphaMap: zeminAlfa(), transparent: true, depthWrite: false }));
zemin.receiveShadow = true;
zemin.renderOrder = -1;
scene.add(zemin);

const M = heliMalzemeleri();

/* ── boyut ve kadraj ──────────────────────────────────────────────── */
const INSET = { top: 112, bottom: 56, left: 24, right: 24 };   // boyutla() ölçerek günceller
function boyutla() {
  const w = sahneEl.clientWidth || 1, h = sahneEl.clientHeight || 1;
  /* Kadraj payları ölçülür: başlık bloğunun altı ve altyazının üstü (dar ekranda başlık iki satıra iner). */
  const st = sahneEl.getBoundingClientRect();
  const ust = $('.rk-ust').getBoundingClientRect(), alt = $('#altyazi').getBoundingClientRect();
  if (ust.height) INSET.top = Math.round(ust.bottom - st.top + 12);
  if (alt.height) INSET.bottom = Math.round(st.bottom - alt.top + 12);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  xv?.resize();
}
/** Kutuyu verilen yönden, panel ve başlık payları dışındaki alana sığdır. */
function kadrajla(kutu, yon = new THREE.Vector3(0.62, 0.78, 0.36), points = null) {
  const w = sahneEl.clientWidth || 1, h = sahneEl.clientHeight || 1;
  const fit = fitCameraToBox(THREE, camera, kutu, { direction: yon.clone().normalize(), insets: INSET, width: w, height: h, margin: 1.03, points });
  if (!fit) return;
  camera.position.copy(fit.position);
  controls.target.copy(fit.target);
  const { x, y } = fit.offset;
  if (Math.abs(x) > 0.5 || Math.abs(y) > 0.5) camera.setViewOffset(w, h, x, y, w, h); else camera.clearViewOffset();
  camera.near = Math.max(0.02, fit.distance / 300); camera.far = fit.distance * 20;
  camera.updateProjectionMatrix();
  controls.update();
}
/** Gölge kamerası ve zemin, nesnenin kutusuna göre (dar tutulur: sapma derinlikle çarpılır). */
function isikYerlestir(kutu) {
  const c = kutu.getCenter(new THREE.Vector3()), R = kutu.getSize(new THREE.Vector3()).length() / 2;
  anahtar.target.position.copy(c);
  anahtar.position.copy(c).addScaledVector(ANAHTAR_YON, R * 3);
  const sc = anahtar.shadow.camera;
  sc.left = -R; sc.right = R; sc.top = R; sc.bottom = -R; sc.near = R * 0.5; sc.far = R * 5.5;
  sc.updateProjectionMatrix();
  zemin.scale.setScalar(R * 2.4);
  zemin.position.set(c.x, c.y, 0);
}

/* ── kip nesneleri ────────────────────────────────────────────────── */
const blokOnbellek = new Map();
/* Bakış yönü bloğa göre: palalar ve stabilizörler yüksekten (planform okunur),
   kokpit arkadan-yukarıdan (ekranlar ve koltuklar görünür). */
const BAKIS_VARSAYILAN = new THREE.Vector3(0.62, 0.78, 0.40);
const BAKIS = {
  'ana-palalar': new THREE.Vector3(0.55, 0.70, 0.80),
  'kokpit': new THREE.Vector3(-0.55, 0.70, 0.62),
  'rotor-basligi': new THREE.Vector3(0.66, 0.74, 0.22),
  'stabilizorler': new THREE.Vector3(0.50, 0.80, 0.45),
  'inis-takimi': new THREE.Vector3(0.62, 0.78, 0.55),
};
const tabla = new THREE.Group();       // döner tabla: bloğu merkezde ve zeminde tutar
scene.add(tabla);
let heliMontaj = null, heliPatlat = null, xv = null;
let blokKadrajR = 1;

function blokGetir(id) {
  if (!blokOnbellek.has(id)) {
    const b = blokKur(id, { M, kaportaAcik: true, milKaportasi: 'kesik' });
    const kutu = new THREE.Box3().setFromObject(b);
    const c = kutu.getCenter(new THREE.Vector3());
    const sar = new THREE.Group(); sar.add(b);
    b.position.set(-c.x, -c.y, -kutu.min.z + 0.02);
    /* Tabla dönerken kadraj sabit kalsın: köşelerden değil GERÇEK yatay yarıçaptan
       (köşe noktalarının merkeze en büyük uzaklığı). Kutu köşesi, dört palalı
       bir diskte yarıçapı √2 kat büyütüp bloğu küçük gösteriyordu. */
    const H = kutu.max.z - kutu.min.z + 0.02, v = new THREE.Vector3();
    let R = 0;
    sar.updateMatrixWorld(true);
    b.traverse(o => {
      if (!o.isMesh) return;
      const p = o.geometry.attributes.position, adim = Math.max(1, Math.floor(p.count / 4000));
      for (let i = 0; i < p.count; i += adim) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); R = Math.max(R, Math.hypot(v.x, v.y)); }
    });
    const noktalar = [];
    for (let k = 0; k < 36; k++) { const a = k * Math.PI / 18; for (const z of [0, H]) noktalar.push(new THREE.Vector3(R * Math.cos(a), R * Math.sin(a), z)); }
    blokOnbellek.set(id, { sar, blok: b, R, H, noktalar });
  }
  return blokOnbellek.get(id);
}

function bloklarKur() {
  tabla.clear();
  const { sar, R, H, noktalar } = blokGetir(durum.blok);
  tabla.add(sar);
  blokKadrajR = R;
  const kutu = new THREE.Box3().setFromPoints(noktalar);
  kadrajla(kutu, BAKIS[durum.blok] || BAKIS_VARSAYILAN, noktalar);
  isikYerlestir(kutu);
}
function birlestirKur() {
  if (!heliMontaj) heliMontaj = helikopterKur({ M });
  scene.add(heliMontaj);
  /* Kadraj: rotor diski çember olarak (kutu köşesi değil) + gövde/kuyruk kutusu. */
  const R = OLCU.anaRotorR, noktalar = [];
  for (let k = 0; k < 36; k++) { const a = k * Math.PI / 18; noktalar.push(new THREE.Vector3(R * Math.cos(a), R * Math.sin(a), 3.2)); }
  for (const x of [-8.0, 4.1]) for (const y of [-1.4, 1.4]) for (const z of [0, 3.3]) noktalar.push(new THREE.Vector3(x, y, z));
  const kutu = new THREE.Box3().setFromPoints(noktalar);
  kadrajla(kutu, new THREE.Vector3(0.70, 0.66, 0.30), noktalar);
  isikYerlestir(kutu);
}
function patlatKur() {
  if (!heliPatlat) {
    heliPatlat = helikopterKur({ M });
    scene.add(heliPatlat);
    heliPatlat.updateMatrixWorld(true);
    const { parts, nodes } = heliMontajBeyani(THREE, heliPatlat, { assemblyFromScene });
    const assembly = createAssembly({ units: 'scene', axis: [0, 0, 1], parts });
    xv = explodeObject(THREE, heliPatlat, {
      camera, controls, renderer, labelHost: $('#etiketler'), assembly, nodes,
      insets: { top: INSET.top - 16, bottom: INSET.bottom }, maxLabels: 12,
      /* Varsayılan kural küçük parçaları (MGB, rotor başlığı, kuyruk rotoru) eliyordu;
         12 parçanın hepsi etiketlenir — iki oluk 12 kartı rahat taşır. */
      labelRule: () => true,
      viewDirection: new THREE.Vector3(0.62, 0.64, 0.50).normalize(),
    });
    $('#patlat-bilgi').textContent = `${parts.length} parça · etiketin ikinci satırı sınıf-tipik ölçü (kütle ölçülmediği için gösterilmez)`;
  } else scene.add(heliPatlat);
  rotorGuncelle(heliPatlat, { psi: 0.35, kolektif: durum.kol, boyuna: durum.boy, yanal: durum.yan });
  const kutu = new THREE.Box3(new THREE.Vector3(-12, -6, -3.5), new THREE.Vector3(6, 6, 8));
  isikYerlestir(kutu);
  zemin.position.z = -3.4;
  if (sabitT !== null || azalt) { xv.jump(durum.patlatK); }
  else { xv.jump(0); xv.setExplode(durum.patlatK); }
}

/* ── kip geçişi ───────────────────────────────────────────────────── */
function kipAyarla(kip, { sifirla = true } = {}) {
  durum.kip = kip;
  for (const b of document.querySelectorAll('.rk-kipler button')) {
    const on = b.dataset.kip === kip;
    b.setAttribute('aria-selected', String(on));
    b.tabIndex = on ? 0 : -1;
  }
  for (const k of KIPLER) $(`#kip-${k}`).hidden = k !== kip;
  tabla.clear();
  if (heliMontaj) scene.remove(heliMontaj);
  if (heliPatlat) scene.remove(heliPatlat);
  $('#etiketler').hidden = kip !== 'patlat';
  zemin.position.z = 0;
  camera.clearViewOffset();
  if (sifirla) durum.kipT = sabitT ?? 0;
  if (kip === 'bloklar') bloklarKur();
  else if (kip === 'birlestir') { birlestirKur(); if (azalt && sabitT === null && sifirla) durum.kipT = montajToplamSure; }
  else patlatKur();
  kumandaGoster();
  const u = new URL(location.href); u.searchParams.set('kip', kip);
  if (kip === 'bloklar') u.searchParams.set('blok', durum.blok); else u.searchParams.delete('blok');
  history.replaceState(null, '', u);
  ciz(0);
}
function kumandaGoster() {
  $('#kumanda').hidden = !(durum.kip === 'birlestir' || (durum.kip === 'bloklar' && ROTOR_BLOK.has(durum.blok)));
}

/* ── panel: blok künyesi, montaj adımları, rotor okumaları ─────────── */
const sec = $('#blok-sec');
/* On blok dört öbekte (Miller/Hick: tek listede 10 seçenek yerine ≤ 3'lük gruplar); numara montaj sırasını değil kütüphane sırasını verir. */
const OBEKLER = [['Yapı ve kabin', ['govde', 'inis-takimi', 'kokpit']], ['Güç aktarımı', ['kaporta-motor', 'mgb']],
  ['Ana rotor', ['rotor-basligi', 'ana-palalar']], ['Kuyruk', ['kuyruk-konisi', 'stabilizorler', 'kuyruk-rotoru']]];
for (const [ad, idler] of OBEKLER) {
  const og = document.createElement('optgroup'); og.label = ad;
  for (const id of idler) { const i = BLOKLAR.findIndex(b => b.id === id); og.append(new Option(`${String(i + 1).padStart(2, '0')} · ${BLOKLAR[i].ad}`, id)); }
  sec.append(og);
}
function kunyeYaz() {
  const b = BLOKLAR.find(x => x.id === durum.blok);
  sec.value = b.id;
  $('#blok-ad').textContent = b.ad;
  $('#blok-gorev').textContent = b.gorev;
  $('#blok-olcu').innerHTML = b.olcu.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  $('#blok-kaynak').textContent = `Kaynak: ${b.kaynak}`;
}
const adimlar = $('#montaj-adimlar');
adimlar.innerHTML = MONTAJ_SIRASI.map(s => `<li data-id="${s.id}">${BLOKLAR.find(b => b.id === s.id).ad}</li>`).join('');
$('#montaj-zaman').max = String(Math.ceil(montajToplamSure + 4));

const uc = tipSpeed(OLCU.anaRotorR, OLCU.anaRotorDevir);
function rotorOlcuYaz(s) {
  const hatve = s?.palaHatve || [durum.kol, durum.kol];
  const egim = s?.egikTabla ? Math.hypot(s.egikTabla.egimXDeg, s.egikTabla.egimYDeg) : 0;
  const satir = [
    ['Ana rotor', `${OLCU.anaRotorDevir} dev/dk · uç ${fmt(uc, 0)} m/s`],
    ['Kuyruk rotoru', `${fmt(OLCU.anaRotorDevir * KUYRUK_ORANI, 0)} dev/dk (× ${fmt(KUYRUK_ORANI, 1)})`],
    ['Pala hatvesi', `${fmt(Math.min(...hatve), 1)}° … ${fmt(Math.max(...hatve), 1)}°`],
    ['Eğik tabla eğimi', `${fmt(egim, 2)}°`],
  ];
  const html = satir.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  if ($('#rotor-olcu').innerHTML !== html) $('#rotor-olcu').innerHTML = html;
}
const altyazi = $('#altyazi');
function altyaziYaz(html) { if (altyazi.innerHTML !== html) altyazi.innerHTML = html; }

/* ── çizim ────────────────────────────────────────────────────────── */
let sonMontajAdim = -1;
function rotorPsi(t) { return durum.rotor ? rotorAzimutu(t, { yavaslatma: YAVAS }) : 0.35; }
function ciz(dt) {
  const t = durum.kipT;
  const kum = { kolektif: durum.kol, boyuna: durum.boy, yanal: durum.yan };
  if (durum.kip === 'bloklar') {
    const kayit = blokOnbellek.get(durum.blok);
    tabla.rotation.z = (durum.blok === 'kokpit' ? -0.25 : 0.45) - (sabitT === null && azalt ? 0 : t * 0.16);
    let s = null;
    if (kayit && ROTOR_BLOK.has(durum.blok)) s = rotorGuncelle(kayit.blok, { psi: rotorPsi(t), ...kum });
    if (s) rotorOlcuYaz(s);
    const i = BLOKLAR.findIndex(b => b.id === durum.blok);
    altyaziYaz(`<b>${String(i + 1).padStart(2, '0')} / ${BLOKLAR.length}</b> · ${BLOKLAR[i].ad} · gerçek ölçek, metre · ← → blok değiştirir`);
  } else if (durum.kip === 'birlestir' && heliMontaj) {
    const p = montajPozu(heliMontaj, t);
    /* rotor: montaj bitince 2,5 s'de görüntü hızına çıkar (kapalı biçim — ?t= ile aynı kare) */
    const tau = t - montajToplamSure - 0.4, Tr = 2.5, w = rotorAzimutu(1, { yavaslatma: YAVAS });
    const psi = !durum.rotor || tau <= 0 ? 0.35 : 0.35 + (tau < Tr ? w * tau * tau / (2 * Tr) : w * (Tr / 2 + tau - Tr));
    rotorOlcuYaz(rotorGuncelle(heliMontaj, { psi, ...kum }));
    if (p.adim !== sonMontajAdim || p.bitti) {
      sonMontajAdim = p.adim;
      for (const li of adimlar.children) {
        const s = MONTAJ_SIRASI.find(x => x.id === li.dataset.id);
        li.dataset.durum = p.bitti || s.adim < p.adim ? 'tamam' : s.adim === p.adim ? 'etkin' : 'bekliyor';
      }
    }
    const ad = p.adim ? BLOKLAR.find(b => b.id === MONTAJ_SIRASI[p.adim - 1].id).ad : '—';
    const kalan = MONTAJ_SIRASI.length - p.adim;
    $('#montaj-durum').innerHTML = p.bitti ? '<b>Montaj tamam</b> · 10 / 10 blok yerinde' : `<b>Adım ${p.adim} / ${MONTAJ_SIRASI.length}</b> · kalan ${kalan}`;
    altyaziYaz(p.bitti
      ? `<b>Tam helikopter</b> · rotor ${OLCU.anaRotorDevir} dev/dk, kuyruk × ${fmt(KUYRUK_ORANI, 1)} · ekranda 1/14 ağır çekim`
      : `<b>Adım ${p.adim} / ${MONTAJ_SIRASI.length}</b> · ${ad} yerine oturuyor · kalan ${kalan}`);
    const zr = $('#montaj-zaman');
    if (document.activeElement !== zr) zr.value = String(Math.min(Number(zr.max), t));
    $('#montaj-zaman-o').textContent = `${fmt(t, 1)} s`;
  } else if (durum.kip === 'patlat' && xv) {
    xv.update(dt);
    const k = xv.view.explodeK();
    altyaziYaz(`<b>Patlatma ${yuzde(Math.round(k * 100))}</b> · 12 parça · etiket: ad ve sınıf-tipik ölçü`);
  }
  controls.update();
  renderer.render(scene, camera);
}

let sonZaman = null;
function dongu(zaman) {
  const dt = sonZaman === null ? 0 : Math.min(0.05, (zaman - sonZaman) / 1000);
  sonZaman = zaman;
  if (durum.akiyor) durum.kipT += dt;
  ciz(dt);
  requestAnimationFrame(dongu);
}

/* ── olaylar ──────────────────────────────────────────────────────── */
for (const b of document.querySelectorAll('.rk-kipler button')) b.addEventListener('click', () => kipAyarla(b.dataset.kip));
$('.rk-kipler').addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
  e.preventDefault(); e.stopPropagation();
  const i = (KIPLER.indexOf(durum.kip) + (e.key === 'ArrowRight' ? 1 : KIPLER.length - 1)) % KIPLER.length;
  kipAyarla(KIPLER[i]);
  document.querySelector(`.rk-kipler [data-kip="${KIPLER[i]}"]`).focus();
});
function blokDegistir(id) {
  durum.blok = id; kunyeYaz(); kumandaGoster();
  if (durum.kip === 'bloklar') { bloklarKur(); const u = new URL(location.href); u.searchParams.set('blok', id); history.replaceState(null, '', u); }
}
sec.addEventListener('change', () => blokDegistir(sec.value));
$('#oynat').addEventListener('click', () => {
  durum.rotor = true; rotorDugme();
  if (durum.kip !== 'birlestir') kipAyarla('birlestir');
  durum.kipT = 0; durum.akiyor = true; sonMontajAdim = -1;
});
function rotorDugme() {
  const d = $('#rotor-don');
  d.setAttribute('aria-pressed', String(durum.rotor));
  d.textContent = durum.rotor ? 'Rotoru durdur' : 'Rotoru döndür';
}
$('#rotor-don').addEventListener('click', () => {
  durum.rotor = !durum.rotor; rotorDugme();
  if (durum.rotor && !durum.akiyor && !azalt) durum.akiyor = true;
});
for (const [id, k] of [['kolektif', 'kol'], ['boyuna', 'boy'], ['yanal', 'yan']]) {
  const el = $(`#${id}`), o = $(`#${id}-o`);
  el.value = String(durum[k]); o.textContent = `${fmt(durum[k], 1)}°`;
  el.addEventListener('input', () => {
    durum[k] = Number(el.value); o.textContent = `${fmt(durum[k], 1)}°`;
    if (durum.kip === 'patlat' && heliPatlat) rotorGuncelle(heliPatlat, { psi: 0.35, kolektif: durum.kol, boyuna: durum.boy, yanal: durum.yan });
    if (!durum.akiyor) ciz(0);
  });
}
$('#montaj-zaman').addEventListener('input', (e) => { durum.kipT = Number(e.target.value); durum.akiyor = false; ciz(0); });
const pk = $('#patlat-k');
pk.value = String(Math.round(durum.patlatK * 100)); $('#patlat-o').textContent = yuzde(pk.value);
pk.addEventListener('input', () => { durum.patlatK = Number(pk.value) / 100; $('#patlat-o').textContent = yuzde(pk.value); xv?.setExplode(durum.patlatK); });
addEventListener('keydown', (e) => {
  if (e.target.closest?.('input, select, textarea')) return;
  if (e.key === ' ') { e.preventDefault(); $('#rotor-don').click(); return; }
  if (durum.kip === 'bloklar' && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) {
    if (e.target.closest?.('[role="tablist"]')) return;
    const i = BLOKLAR.findIndex(b => b.id === durum.blok), n = BLOKLAR.length;
    blokDegistir(BLOKLAR[(i + (e.key === 'ArrowRight' ? 1 : n - 1)) % n].id);
  }
});
new ResizeObserver(() => { boyutla(); if (durum.kip === 'bloklar') bloklarKur(); else if (durum.kip === 'birlestir') birlestirKur(); ciz(0); }).observe(sahneEl);

/* ── açılış ───────────────────────────────────────────────────────── */
rotorDugme();
kunyeYaz();
boyutla();
kipAyarla(durum.kip, { sifirla: true });
$('#yukleniyor').hidden = true;
requestAnimationFrame(dongu);
/* konsol: başka sayfalar ve testler için */
window.rotorBloklari = { durum, kipAyarla, blokDegistir, ciz: () => ciz(0) };
