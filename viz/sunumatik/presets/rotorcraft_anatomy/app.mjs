/* rotorcraft_anatomy — rotor başlığı anatomisi: eğik tabla mekanizmasının yakın planı.
 *
 * Sahne rotorcraft_blocks kitinden üç blok kurar (MGB, rotor başlığı, palalar) ve her
 * karede rotorGuncelle ile gerçekten hareket ettirir: tabla kalkar/eğilir, dönen tabla
 * ve hatve çubukları palalara hatve verir. Panel θ(ψ) = θ₀ + θ₁c cos ψ + θ₁s sin ψ'yi
 * canlı çizer; dört pala noktası kitin döndürdüğü hatveden okunur (formülden değil).
 *
 * URL: ?kip=kolektif|cevrimsel  ?t0= ?t1c= ?t1s= (derece)  ?t=<sn> (zamanı dondurur)
 *      ?donus=0|1  ?export=1 (yalnız sahne)
 */
import * as THREE from 'three';
import { studyoKur, etiketKatmani } from '../rotorcraft_blocks/heli-studyo.mjs';
import { heliMalzemeleri, blokKur, rotorGuncelle, rotorAzimutu, LUG_FAZ } from '../rotorcraft_blocks/heli-parcalar.mjs';
import { cevrimselKit, kitAzimut, hatve } from '../rotorcraft_blocks/rotor-akis.mjs';
import { fmt } from '../rotorcraft_blocks/rotorcraft-model.mjs';

/* ── parametreler ─────────────────────────────────────────────────── */
const q = new URLSearchParams(location.search);
if (q.get('export') === '1') document.documentElement.dataset.export = 'true';
const sayi = (k, d, lo, hi) => (q.has(k) && Number.isFinite(Number(q.get(k))) ? Math.min(hi, Math.max(lo, Number(q.get(k)))) : d);
const azalt = matchMedia('(prefers-reduced-motion: reduce)').matches;
const sabitT = q.has('t') ? sayi('t', 0, 0, 600) : null;          // ?t= sabit zaman sözleşmesi
const YAVAS = 1 / 40;                    // 385 dev/dk → ekranda 9,6 dev/dk (mekanizma okunsun)
const PSI0 = 0.62;                       // açılış azimutu: pala 1 kameraya dönük çeyrekte
const durum = {
  kip: q.get('kip') === 'kolektif' ? 'kolektif' : 'cevrimsel',
  t0: sayi('t0', 8, 0, 16), t1c: sayi('t1c', 2, -8, 8), t1s: sayi('t1s', -5, -8, 8),
  zaman: sabitT ?? 0,
  donuyor: q.has('donus') ? q.get('donus') === '1' : !azalt,
};
const $ = (s) => document.querySelector(s);
const sahneEl = $('#sahne');
function hataGoster(e) {
  const el = $('#yukleniyor'); el.hidden = false;
  el.textContent = `Sahne kurulamadı: ${e?.message || e}. Bu sayfa WebGL ister; donanım hızlandırma kapalıysa açıp yenileyin.`;
}
addEventListener('error', (e) => hataGoster(e.error || e.message));
addEventListener('unhandledrejection', (e) => hataGoster(e.reason));

/* ── stüdyo + bloklar ─────────────────────────────────────────────── */
const disari = document.documentElement.dataset.export === 'true';
const S = studyoKur(sahneEl, {
  ust: () => Math.round($('.rk-ust').getBoundingClientRect().bottom - sahneEl.getBoundingClientRect().top + 24),
  alt: () => 64, sol: () => (sahneEl.clientWidth > 900 ? 230 : 24), sag: () => (sahneEl.clientWidth > 900 ? 230 : 24),
});
const M = heliMalzemeleri();
const kok = new THREE.Group(); kok.position.z = -2.04;            // MGB tabanı zeminde: müze sehpası gibi
const bas = blokKur('rotor-basligi', { M }), palalar = blokKur('ana-palalar', { M }), mgb = blokKur('mgb', { M });
kok.add(mgb, bas, palalar);
S.scene.add(kok);
const rig = bas.userData.rotorRig;
/* Pala 1'in hatve çubuğu şampanya: grafikteki seçili nokta ile aynı pala. */
const vurguMat = new THREE.MeshPhysicalMaterial({ color: 0xd8b36a, metalness: 1, roughness: 0.3, name: 'vurgu' });
rig.hatveCubuklari[0].material = vurguMat;

const KADRAJ = [];
for (let k = 0; k < 24; k++) {
  const a = k * Math.PI / 12;
  for (const [r, z] of [[0.6, 1.28], [0.6, 0.72], [0.34, 0.56]]) KADRAJ.push(new THREE.Vector3(r * Math.cos(a), r * Math.sin(a), z));
}
const BAKIS = new THREE.Vector3(0.82, 0.54, 0.14);
function kadrajla() {
  S.boyutla();
  S.kadrajla(KADRAJ, BAKIS);
  S.isikYerlestir(new THREE.Box3(new THREE.Vector3(-1.6, -1.6, 0), new THREE.Vector3(1.6, 1.6, 1.4)));
}

/* ── etiketler: sol sütun sabit parçalar, sağ sütun dönen parçalar ── */
const E = etiketKatmani(sahneEl);
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const kamYon = new THREE.Vector3();
function kameraDonukAci() {           // kameranın yatay yönü (kök çerçevesinde)
  kamYon.copy(S.camera.position).sub(S.controls ? S.controls.target : V(0, 0, 0.8)); kamYon.z = 0; kamYon.normalize();
  return Math.atan2(kamYon.y, kamYon.x);
}
function etiketler() {
  const a = kameraDonukAci(), c = Math.cos(a), s = Math.sin(a);
  /* en çok kameraya dönük pala: dönen parçaların çapası */
  /* dönen parçaların çapası: ekranın sağ yarısında, kameraya yan duran pala (profilden okunur) */
  let on = 0, en = -Infinity;
  rig.kavramalar.forEach((kv, i) => { const p = kv.getWorldPosition(V()); const d = -p.x * s + p.y * c + 0.5 * (p.x * c + p.y * s); if (d > en) { en = d; on = i; } });
  const kv = rig.kavramalar[on], az = kv.parent;
  const servoA = [0, Math.PI / 2, Math.PI].reduce((b, x) => (Math.cos(x - a) > Math.cos(b - a) ? x : b), 0);
  const L = [
    { id: 'gobek', ad: 'Göbek', alt: 'dövme titanyum, iki plaka', p: bas.localToWorld(V(0.13 * c, 0.13 * s, 3.2)), taraf: 'sol' },
    { id: 'sabit', ad: 'Sabit tabla', alt: 'servolar iter, dönmez', p: rig.egikTabla.localToWorld(V(0.236 * Math.cos(a + 0.5), 0.236 * Math.sin(a + 0.5), -0.03)), taraf: 'sol' },
    { id: 'servo', ad: 'Hidrolik servo', alt: '3 adet · kolektif + çevrimsel', p: bas.localToWorld(V(0.28 * Math.cos(servoA), 0.28 * Math.sin(servoA), 2.6)), taraf: 'sol' },
    { id: 'makas', ad: 'Makas', alt: 'dönen tablayı mile kenetler', p: rig.donen.localToWorld(V(0.12 * Math.cos(Math.PI / 4), 0.12 * Math.sin(Math.PI / 4), 3.0)), taraf: 'sol' },
    { id: 'donen', ad: 'Dönen tabla', alt: 'milde döner, eğimi taşır', p: rig.egikTabla.localToWorld(V(0.205 * Math.cos(a - 0.35), 0.205 * Math.sin(a - 0.35), 0.03)), taraf: 'sag' },
    { id: 'cubuk', ad: 'Hatve çubuğu', alt: on === 0 ? 'pala 1 · boyu sabit' : 'boyu sabit, tabla eğimini taşır', vurgu: on === 0, p: rig.hatveCubuklari[on].getWorldPosition(V()), taraf: 'sag' },
    { id: 'boynuz', ad: 'Hatve boynuzu', alt: 'kavramayı ekseninde çevirir', p: kv.localToWorld(V(0.08, 0.1, -0.035)), taraf: 'sag' },
    { id: 'yatak', ad: 'Elastomerik yatak', alt: 'kauçuk + çelik katman', p: az.localToWorld(V(0.303, 0, 0.05)), taraf: 'sag' },
  ];
  const W = sahneEl.clientWidth;
  E.gizle(W < 900);
  if (W >= 900) E.guncelle(S.camera, L, { sol: 32, sag: W - 32, ust: S.inset().top + 8, alt: sahneEl.clientHeight - 76, aralik: 48 });
}

/* ── panel ───────────────────────────────────────────────────────── */
const graf = $('#grafik');
const GX0 = 34, GX1 = 286, GY0 = 12, GY1 = 146, TMIN = -12, TMAX = 28;
const gx = (psiDeg) => GX0 + (GX1 - GX0) * psiDeg / 360;
const gy = (th) => GY1 - (GY1 - GY0) * (th - TMIN) / (TMAX - TMIN);
const NS = 'http://www.w3.org/2000/svg';
const el = (ad, at, ust = graf) => { const n = document.createElementNS(NS, ad); for (const [k, v] of Object.entries(at)) n.setAttribute(k, v); ust.append(n); return n; };
/* sabit iskelet bir kez */
for (const th of [-10, 0, 10, 20]) {
  el('line', { class: th === 0 ? 'sifir' : 'izgara', x1: GX0, x2: GX1, y1: gy(th), y2: gy(th) });
  el('text', { x: GX0 - 6, y: gy(th) + 4, 'text-anchor': 'end' }).textContent = `${th}°`;
}
for (const d of [0, 90, 180, 270, 360]) {
  el('line', { class: 'eksen', x1: gx(d), x2: gx(d), y1: GY1, y2: GY1 + 4 });
  el('text', { x: gx(d), y: GY1 + 18, 'text-anchor': 'middle' }).textContent = `${d}°`;
}
el('text', { x: GX1, y: GY1 + 30, 'text-anchor': 'end' }).textContent = 'ψ, pala azimutu (0° kuyruk)';
const egri = el('path', { class: 'egri' });
const t0Cizgi = el('line', { class: 'sifir', x1: GX0, x2: GX1 });
const imlec = el('line', { class: 'imlec', y1: GY0, y2: GY1 });
const noktalar = [3, 2, 1, 0].map(i => el('circle', { class: i === 0 ? 'pala secili' : 'pala', r: i === 0 ? 5 : 4 }));
noktalar.reverse();
const degerYazi = el('text', { class: 'deger' });

function grafikCiz(t0, t1c, t1s, psiler, hatveler) {
  let d = '';
  for (let k = 0; k <= 120; k++) { const p = k * 3; d += `${k ? 'L' : 'M'}${gx(p).toFixed(1)} ${gy(hatve(t0, t1c, t1s, p * Math.PI / 180)).toFixed(1)}`; }
  egri.setAttribute('d', d);
  t0Cizgi.setAttribute('y1', gy(t0)); t0Cizgi.setAttribute('y2', gy(t0));
  psiler.forEach((ps, i) => { noktalar[i].setAttribute('cx', gx(ps).toFixed(1)); noktalar[i].setAttribute('cy', gy(hatveler[i]).toFixed(1)); });
  const x = gx(psiler[0]);
  imlec.setAttribute('x1', x.toFixed(1)); imlec.setAttribute('x2', x.toFixed(1));
  degerYazi.setAttribute('x', Math.min(GX1 - 2, Math.max(GX0 + 2, x + (psiler[0] > 250 ? -8 : 8))).toFixed(1));
  degerYazi.setAttribute('text-anchor', psiler[0] > 250 ? 'end' : 'start');
  degerYazi.setAttribute('y', Math.max(GY0 + 10, gy(hatveler[0]) - 10).toFixed(1));
  degerYazi.textContent = `pala 1 · ${fmt(hatveler[0], 1)}°`;
}

const isaret = (v) => (v < 0 ? '−' : '+');
function panelYaz(s, psiler) {
  const { t0, kip } = durum;
  const t1c = kip === 'kolektif' ? 0 : durum.t1c, t1s = kip === 'kolektif' ? 0 : durum.t1s;
  const genlik = Math.hypot(t1c, t1s);
  const egim = Math.hypot(s.egikTabla.egimXDeg, s.egikTabla.egimYDeg);
  const yuk = s.egikTabla.yukselmeM * 1000;
  $('#kip-baslik').textContent = kip === 'kolektif' ? 'Yalnız kolektif → tabla düz' : 'Çevrimsel → tabla eğik';
  $('#kip-metin').textContent = kip === 'kolektif'
    ? `Tabla mil boyunca ${fmt(yuk, 1)} mm kalktı, eğilmedi. Dört hatve çubuğu birlikte yükselir; dört pala aynı ${fmt(t0, 1)}° hatvede döner.`
    : `Tabla ${fmt(egim, 2)}° eğik. Her pala turda bir kez ${fmt(t0 - genlik, 1)}°'ye iner, ${fmt(t0 + genlik, 1)}°'ye çıkar; itki eğim yönüne yatar.`;
  $('#formul').innerHTML = kip === 'kolektif'
    ? `θ(ψ) = <b>${fmt(t0, 1)}°</b> · her azimutta aynı`
    : `θ(ψ) = <b>${fmt(t0, 1)}°</b> ${isaret(t1c)} <b>${fmt(Math.abs(t1c), 1)}°</b> cos ψ ${isaret(t1s)} <b>${fmt(Math.abs(t1s), 1)}°</b> sin ψ`;
  const boy = (rig.hatveCubuklari[0].scale.y + 0.06) * 1000;
  const satir = [
    ['Pala 1 azimutu ψ₁', `${fmt(psiler[0], 0)}°`],
    ['Pala 1 hatvesi θ₁', `${fmt(s.palaHatve[0], 1)}°`],
    ['Tur boyunca hatve', `${fmt(t0 - genlik, 1)}° … ${fmt(t0 + genlik, 1)}°`],
    ['Tabla eğimi · yükselme', `${fmt(egim, 2)}° · ${fmt(yuk, 1)} mm`],
    ['Hatve çubuğu boyu', `${fmt(boy, 1)} mm`],
  ];
  const html = satir.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  if ($('#okuma').innerHTML !== html) $('#okuma').innerHTML = html;
}

/* ── çizim ────────────────────────────────────────────────────────── */
function ciz() {
  const psi = PSI0 + rotorAzimutu(durum.zaman, { yavaslatma: YAVAS });
  const t1c = durum.kip === 'kolektif' ? 0 : durum.t1c, t1s = durum.kip === 'kolektif' ? 0 : durum.t1s;
  const s = rotorGuncelle(kok, { psi, kolektif: durum.t0, ...cevrimselKit(t1c, t1s, LUG_FAZ) });
  const psiler = [0, 1, 2, 3].map(i => kitAzimut(psi + i * Math.PI / 2) * 180 / Math.PI);
  grafikCiz(durum.t0, t1c, t1s, psiler, s.palaHatve);
  panelYaz(s, psiler);
  $('#altyazi').innerHTML = `<b>ψ₁ ${fmt(psiler[0], 0)}° · θ₁ ${fmt(s.palaHatve[0], 1)}°</b> · ekranda 1/40 ağır çekim (385 → 9,6 dev/dk) · sürükle: kamerayı döndür`;
  kok.updateMatrixWorld(true);
  S.ciz();
  etiketler();
}

let son = null;
function dongu(z) {
  const dt = son === null ? 0 : Math.min(0.05, (z - son) / 1000); son = z;
  if (durum.donuyor && sabitT === null) durum.zaman += dt;
  ciz();
  requestAnimationFrame(dongu);
}

/* ── olaylar ─────────────────────────────────────────────────────── */
function kipAyarla(kip) {
  durum.kip = kip;
  for (const b of document.querySelectorAll('.rk-kipler button')) {
    const on = b.dataset.kip === kip;
    b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1;
  }
  $('#cevrimsel-alan').hidden = kip === 'kolektif';
  $('#kumanda').setAttribute('aria-labelledby', `sekme-${kip}`);
  const u = new URL(location.href); u.searchParams.set('kip', kip); history.replaceState(null, '', u);
  ciz();
}
for (const b of document.querySelectorAll('.rk-kipler button')) b.addEventListener('click', () => kipAyarla(b.dataset.kip));
$('.rk-kipler').addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
  e.preventDefault();
  const yeni = durum.kip === 'kolektif' ? 'cevrimsel' : 'kolektif';
  kipAyarla(yeni); document.querySelector(`.rk-kipler [data-kip="${yeni}"]`).focus();
});
for (const id of ['t0', 't1c', 't1s']) {
  const g = $(`#${id}`), o = $(`#${id}-o`);
  g.value = String(durum[id]); o.textContent = `${fmt(durum[id], 1)}°`;
  g.addEventListener('input', () => { durum[id] = Number(g.value); o.textContent = `${fmt(durum[id], 1)}°`; if (!durum.donuyor) ciz(); });
}
function donDugme() {
  const d = $('#don');
  d.setAttribute('aria-pressed', String(durum.donuyor));
  d.textContent = durum.donuyor ? 'Rotoru durdur' : 'Rotoru döndür';
}
$('#don').addEventListener('click', () => { durum.donuyor = !durum.donuyor; donDugme(); });
addEventListener('keydown', (e) => {
  if (e.target.closest?.('input, select, textarea, [role="tablist"]')) return;
  if (e.key === ' ') { e.preventDefault(); $('#don').click(); }
});
new ResizeObserver(() => { kadrajla(); ciz(); }).observe(sahneEl);

/* ── açılış ───────────────────────────────────────────────────────── */
if (sabitT !== null) durum.donuyor = false;
donDugme();
kadrajla();
kipAyarla(durum.kip);
$('#yukleniyor').hidden = true;
requestAnimationFrame(dongu);
window.rotorAnatomi = { durum, ciz };
