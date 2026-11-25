/* rotorcraft_dynamics — uçuş rejimleri: hover, ileri uçuş, otorotasyon, yer etkisi.
 *
 * Tam helikopter rotorcraft_blocks kitinden kurulur. Rotor diskinden geçen akış,
 * rotor-akis.mjs'nin hız alanında RK2 ile tümleştirilen izlerdir: büyüklükler momentum
 * teorisinden (hover v_h = √(T/2ρA), ileri uçuşta Glauert v_i), iz biçimi girdap silindiri
 * + süreklilik yaklaşımıdır. Disk üstündeki renk pala kesitinin bağıl hızıdır:
 * V(r, ψ) = Ωr + V∞ sin ψ; ters akış dairesi çapı μR. Güç dengesi P_i + P_0 + P_p.
 *
 * URL: ?kip=hover|ileri|otorotasyon|yer  ?kutle= (kg)  ?hiz= (m/s)  ?z= (m, rotor yüksekliği)
 *      ?t=<sn> (zamanı dondurur)  ?export=1 (yalnız sahne)
 */
import * as THREE from 'three';
import { studyoKur, etiketKatmani, akisParcaciklari, izUret, hizDiski, dogrusalRenk, karis } from '../rotorcraft_blocks/heli-studyo.mjs';
import { heliMalzemeleri, helikopterKur, rotorGuncelle, rotorAzimutu, OLCU } from '../rotorcraft_blocks/heli-parcalar.mjs';
import { rejim, akisAlani, bagilHiz, tersAkis, tupOrani } from '../rotorcraft_blocks/rotor-akis.mjs';
import { flightState, fmt } from '../rotorcraft_blocks/rotorcraft-model.mjs';
import { ok3B } from '../core/isaretci-3b.mjs';

/* ── parametreler ─────────────────────────────────────────────────── */
const q = new URLSearchParams(location.search);
if (q.get('export') === '1') document.documentElement.dataset.export = 'true';
const sayi = (k, d, lo, hi) => (q.has(k) && Number.isFinite(Number(q.get(k))) ? Math.min(hi, Math.max(lo, Number(q.get(k)))) : d);
const azalt = matchMedia('(prefers-reduced-motion: reduce)').matches;
const sabitT = q.has('t') ? sayi('t', 0, 0, 600) : null;          // ?t= sabit zaman sözleşmesi
const KIPLER = ['hover', 'ileri', 'otorotasyon', 'yer'];
const YAVAS = 1 / 8;                       // ekranda 1/8 ağır çekim: rotor ve akış aynı oranla
const R = OLCU.anaRotorR, HUB = OLCU.gobekZ, RPM = OLCU.anaRotorDevir;
const HIZ_ARALIK = { ileri: [0, 75, 45], otorotasyon: [20, 60, 30] };
const durum = {
  kip: KIPLER.includes(q.get('kip')) ? q.get('kip') : 'hover',
  kutle: sayi('kutle', 3000, 1800, 4000),
  hiz: { ileri: sayi('hiz', 45, 0, 75), otorotasyon: sayi('hiz', 30, 20, 60) },
  z: sayi('z', 4.2, 3.2, 11),
  zaman: sabitT ?? 0,
  akiyor: sabitT === null && !azalt,
};
const $ = (s) => document.querySelector(s);
const sahneEl = $('#sahne');
function hataGoster(e) {
  const el = $('#yukleniyor'); el.hidden = false;
  el.textContent = `Sahne kurulamadı: ${e?.message || e}. Bu sayfa WebGL ister; donanım hızlandırma kapalıysa açıp yenileyin.`;
}
addEventListener('error', (e) => hataGoster(e.error || e.message));
addEventListener('unhandledrejection', (e) => hataGoster(e.reason));

/* ── stüdyo, helikopter, disk ─────────────────────────────────────── */
const S = studyoKur(sahneEl, {
  ust: () => Math.round($('.rk-ust').getBoundingClientRect().bottom - sahneEl.getBoundingClientRect().top + 16),
  alt: () => 60, sol: () => 24, sag: () => 24,
});
const M = heliMalzemeleri();
const heli = helikopterKur({ M });
const pivot = new THREE.Group();                 // rotor göbeği çevresinde yunuslama (disk eğimi)
pivot.position.set(0, 0, HUB);
heli.position.set(0, 0, -HUB);
pivot.add(heli);
const ucus = new THREE.Group(); ucus.add(pivot); // uçuş yüksekliği (zemine göre)
S.scene.add(ucus);

/* Disk: bağıl hız alanı (renk) + ters akış dairesi. Rotor düzleminin hemen altında. */
const disk = hizDiski(R * 0.995, 0.16 * R, { opaklik: 0.62 });
disk.mesh.position.z = -0.06;                    // pivot çerçevesinde göbek z = 0
pivot.add(disk.mesh);
const tersHalka = new THREE.Mesh(new THREE.TorusGeometry(1, 0.012, 6, 96), new THREE.MeshBasicMaterial({ color: 0xe0866f }));
tersHalka.material.toneMapped = false;
tersHalka.position.z = -0.05;
pivot.add(tersHalka);
const RENK = { sifir: dogrusalRenk('#1a2630'), arti: dogrusalRenk('#3f93ab'), uc: dogrusalRenk('#e3f4f7'), eksi: dogrusalRenk('#c4664f') };
/* Sıralı renk: 0 → koyu lacivert, ilerleyen uç (ΩR + V∞) → açık; ters akış ayrı ton. */
const RAMPA = ['#1b2846', '#235f7d', '#3f9fb0', '#a7dccb', '#eef2e4'].map(dogrusalRenk);
function rampa(u) {
  const x = Math.min(0.9999, Math.max(0, u)) * (RAMPA.length - 1), i = Math.floor(x);
  return karis(RAMPA[i], RAMPA[i + 1], x - i);
}
function diskBoya(rj) {
  const tepe = rj.uc + rj.V;
  disk.boya((r, phi) => {
    const v = bagilHiz(r, phi + Math.PI, rj.omega, rj.V);     // ψ = φ + π (0 = kuyruk)
    const kenar = Math.min(1, (r / R - 0.16) / 0.08);          // iç kenarda yumuşak geçiş
    if (v < 0) return [...RENK.eksi, 0.8 * kenar];
    return [...rampa(v / tepe), 0.66 * kenar];
  });
  const ta = tersAkis(rj.mu, R);
  tersHalka.visible = rj.mu > 0.02;
  tersHalka.geometry.dispose();
  tersHalka.geometry = new THREE.TorusGeometry(Math.max(0.01, ta.yaricap), 0.03, 6, 96);
  tersHalka.position.x = ta.merkezR * Math.cos(ta.psi - Math.PI);
  tersHalka.position.y = ta.merkezR * Math.sin(ta.psi - Math.PI);
}

/* Kuvvet okları (core/isaretci-3b): itki disk normali boyunca, ağırlık aşağı — ölçekli, T = W ≈ 3,2 m. */
const okItki = ok3B({ renk: 0xe8ebf0, yaricap: 0.045, basBoy: 0.42, basYaricap: 0.15, opaklik: 0.9 });
const okAgirlik = ok3B({ renk: 0x8b93a3, yaricap: 0.045, basBoy: 0.42, basYaricap: 0.15, opaklik: 0.9 });
const okRuzgar = ok3B({ renk: 0x7fc4d6, yaricap: 0.05, basBoy: 0.45, basYaricap: 0.16, opaklik: 0.95 });
S.scene.add(okItki.grup, okAgirlik.grup, okRuzgar.grup);

/* Akım tüpü halkaları (hover): r(ζ) = R √(v_i / w(ζ)) — süreklilik; uzak izde R/√2. */
const tupMat = new THREE.MeshBasicMaterial({ color: 0x7fc4d6, transparent: true, opacity: 0.5, depthWrite: false }); tupMat.toneMapped = false;
const tup = new THREE.Group(); S.scene.add(tup);
for (const z of [-0.5, 0.45, 0.9, 1.4]) {
  const h = new THREE.Mesh(new THREE.TorusGeometry(R * tupOrani(z), 0.03, 6, 128), tupMat); h.position.z = -z * R; tup.add(h);
}

/* Akış izleri. */
const akis = akisParcaciklari({ sayi: 620, yaricap: 0.02, yavas: '#2f4756', hizli: '#bfe3ee', opaklik: 0.85 });
S.scene.add(akis.mesh);

/* ── rejim → sayılar, izler, kadraj ───────────────────────────────── */
let rj = null, cerceve = null;
function yukseklik() { return durum.kip === 'yer' ? durum.z - HUB : 7.5; }   // kızak altının zemine yüksekliği
function rejimKur() {
  const V = durum.kip === 'ileri' || durum.kip === 'otorotasyon' ? durum.hiz[durum.kip] : 0;
  rj = rejim(durum.kip, { kutleKg: durum.kutle, R, rpm: RPM, V, z: durum.z });
  const alfa = durum.kip === 'ileri' ? rj.alfa : 0;
  pivot.rotation.y = alfa;                       // burun aşağı (disk ileri eğik)
  const h = yukseklik();
  ucus.position.z = h;
  /* bağıl rüzgâr, rotor çerçevesinde */
  const Uw = durum.kip === 'ileri' ? [-rj.V, 0, 0] : durum.kip === 'otorotasyon' ? [-rj.V, 0, rj.Vd] : [0, 0, 0];
  const ca = Math.cos(alfa), sa = Math.sin(alfa);
  const Ur = [Uw[0] * ca - Uw[2] * sa, Uw[1], Uw[0] * sa + Uw[2] * ca];
  const zYer = durum.kip === 'yer' ? -(h + HUB) : null;
  const alan = akisAlani({ vi: rj.vi, R, U: Ur, zYer });
  /* tohumlar */
  const tohum = [];
  if (durum.kip === 'hover' || durum.kip === 'yer') {
    const s0 = -0.62, c0 = tupOrani(s0);
    [[0.22, 5], [0.42, 9], [0.6, 13], [0.76, 17], [0.9, 21]].forEach(([f, n], k) => {
      for (let i = 0; i < n; i++) { const a = (i + 0.5 * k) * 2 * Math.PI / n; tohum.push([f * c0 * R * Math.cos(a), f * c0 * R * Math.sin(a), -s0 * R]); }
    });
  } else {
    const L = Math.hypot(...Ur), u = Ur.map(x => x / L), e1 = [0, 1, 0];
    const e2 = [u[1] * e1[2] - u[2] * e1[1], u[2] * e1[0] - u[0] * e1[2], u[0] * e1[1] - u[1] * e1[0]];
    for (let iy = 0; iy < 9; iy++) for (const z of [-0.3, -0.06, 0.18]) {
      const y = -0.92 + iy * 0.23;
      tohum.push([0, 1, 2].map(i => -1.7 * R * u[i] + y * R * e1[i] + z * R * e2[i]));
    }
  }
  const vmax = Math.max(rj.vi * 2, rj.V, rj.Vd);
  const izR = izUret(alan, tohum, {
    dt: 0.012 * R / vmax, adim: 700,
    cikis: (p) => Math.hypot(p[0], p[1], p[2]) > (zYer === null && durum.kip !== 'hover' ? 2.1 : 2.7) * R || (zYer !== null && Math.hypot(p[0], p[1]) > 2.4 * R) || p[2] < -1.9 * R,
  });
  /* rotor → dünya */
  const hub = new THREE.Vector3(0, 0, HUB + h), m = new THREE.Matrix4().makeRotationY(alfa).setPosition(hub), v = new THREE.Vector3();
  for (const iz of izR) for (let i = 0; i < iz.p.length; i += 3) { v.set(iz.p[i], iz.p[i + 1], iz.p[i + 2]).applyMatrix4(m); iz.p[i] = v.x; iz.p[i + 1] = v.y; iz.p[i + 2] = v.z; }
  akis.izleriKur(izR, { hizRef: vmax, kalinlik: 1, kuyrukS: 0.55 / vmax, izBasina: rj.V > 0 ? 16 : 8 });
  akis.mesh.material.opacity = durum.kip === 'ileri' || durum.kip === 'otorotasyon' ? 0.5 : 0.85;
  diskBoya(rj);
  /* oklar */
  const n = new THREE.Vector3(Math.sin(alfa), 0, Math.cos(alfa));
  const ust = hub.clone().addScaledVector(n, 0.5);
  okItki.yerlestir(ust, ust.clone().addScaledVector(n, 3.2));
  const cg = new THREE.Vector3(0.15, 0, h + 1.2);
  okAgirlik.yerlestir(cg, cg.clone().add(new THREE.Vector3(0, 0, -3.2)));
  /* bağıl rüzgâr oku: diskin önünde, akış yönünde 3 m (yalnız ileri uçuş ve otorotasyon) */
  let ruzgar = null;
  if (durum.kip === 'ileri' || durum.kip === 'otorotasyon') {
    const u = new THREE.Vector3(...Uw).normalize();
    const uc = hub.clone().add(new THREE.Vector3(0.62 * R, -1.0 * R, -0.22 * R));
    ruzgar = uc.clone().addScaledVector(u, -1.6);
    okRuzgar.yerlestir(uc.clone().addScaledVector(u, -3.2), uc);
  } else okRuzgar.yerlestir(hub, hub);
  tup.visible = durum.kip === 'hover'; tup.position.copy(hub);
  cerceve = { hub, n, alfa, h, ruzgar };
  kadrajla();
}

const BAKIS = { hover: new THREE.Vector3(0.36, -0.86, 0.30), yer: new THREE.Vector3(0.36, -0.86, 0.26), ileri: new THREE.Vector3(0.30, -0.78, 0.58), otorotasyon: new THREE.Vector3(0.30, -0.78, 0.50) };
function kadrajla() {
  S.boyutla();
  const h = cerceve.h, nok = [];
  for (let k = 0; k < 36; k++) { const a = k * Math.PI / 18; nok.push(new THREE.Vector3(R * Math.cos(a), R * Math.sin(a), HUB + h)); }
  nok.push(new THREE.Vector3(-8, 0, h), new THREE.Vector3(4.1, 0, h), new THREE.Vector3(0, 0, Math.max(0, h - 4.5)), new THREE.Vector3(0, 0, HUB + h + 3.8));
  if (durum.kip !== 'hover' && durum.kip !== 'yer') nok.push(new THREE.Vector3(-1.6 * R, 0, HUB + h - 0.8 * R));
  S.kadrajla(nok, BAKIS[durum.kip], { pay: 1.0 });
  const z0 = durum.kip === 'yer' ? 0 : Math.max(0, h - 7);
  S.isikYerlestir(new THREE.Box3(new THREE.Vector3(-9, -6, z0), new THREE.Vector3(6, 6, h + 4)), 0);
}

/* ── etiketler ───────────────────────────────────────────────────── */
const E = etiketKatmani(sahneEl);
function etiketler() {
  if (sahneEl.clientWidth < 900) { E.gizle(true); return; }
  E.gizle(false);
  const { hub, alfa } = cerceve;
  const disN = (r, phi, dz = 0) => new THREE.Vector3(r * Math.cos(phi), r * Math.sin(phi), dz).applyAxisAngle(new THREE.Vector3(0, 1, 0), alfa).add(hub);
  const L = [];
  if (rj.V > 0) {
    L.push({ id: 'ilerleyen', ad: `İlerleyen pala · ${fmt(rj.uc + rj.V, 0)} m/s`, alt: 'Ω R + V∞ (ψ = 90°)', p: disN(0.86 * R, -Math.PI / 2) });
    L.push({ id: 'geri', ad: `Geri çekilen · ${fmt(rj.uc - rj.V, 0)} m/s`, alt: 'Ω R − V∞ (ψ = 270°)', p: disN(0.86 * R, Math.PI / 2) });
    if (rj.mu > 0.02) L.push({ id: 'ters', ad: 'Ters akış dairesi', alt: `çap μR = ${fmt(rj.mu * R, 2)} m`, p: disN(rj.mu * R, Math.PI / 2) });
  } else {
    L.push({ id: 'uc', ad: `Uç hızı Ω R · ${fmt(rj.uc, 0)} m/s`, alt: 'her azimutta aynı', p: disN(0.9 * R, -Math.PI / 2) });
  }
  if (durum.kip === 'otorotasyon') {
    L.push({ id: 'akis', ad: `Diskten yukarı · ${fmt(rj.netAkis, 1)} m/s`, alt: 'V_d − v_i: hava rotoru döndürür', vurgu: true, p: disN(0.35 * R, -0.4, 0.4) });
  } else {
    L.push({ id: 'akis', ad: `Diskte aşağı · v_i = ${fmt(rj.vi, 1)} m/s`, alt: rj.V > 0 ? 'Glauert, ileri uçuş' : durum.kip === 'yer' ? 'serbest hava değeri; zemin azaltır' : 'momentum teorisi √(T/2ρA)', vurgu: true, p: disN(0.35 * R, -0.4, -0.3) });
    if (durum.kip === 'hover') L.push({ id: 'iz', ad: `Uzak iz · 2 v_i = ${fmt(2 * rj.vi, 1)} m/s`, alt: `tüp çapı → R√2 = ${fmt(R * Math.SQRT2, 1)} m`, p: hub.clone().add(new THREE.Vector3(0.55 * R, 0, -1.25 * R)) });
  }
  if (cerceve.ruzgar) L.push({ id: 'ruzgar', ad: durum.kip === 'otorotasyon' ? 'Bağıl rüzgâr · aşağıdan, önden' : 'Bağıl rüzgâr · önden', alt: durum.kip === 'otorotasyon' ? `V∞ ${fmt(rj.V, 0)} · V_d ${fmt(rj.Vd, 1)} m/s` : `V∞ ${fmt(rj.V, 0)} m/s`, p: cerceve.ruzgar });
  if (durum.kip === 'yer') L.push({ id: 'yer', ad: `Zemin · z/R = ${fmt(durum.z / R, 2)}`, alt: 'iz yana açılır', p: new THREE.Vector3(1.4 * R, -0.4 * R, 0.05) });
  E.guncelle(S.camera, L, { sol: 32, sag: sahneEl.clientWidth - 32, ust: S.inset().top + 8, alt: sahneEl.clientHeight - 80, aralik: 50 });
}

/* ── panel ───────────────────────────────────────────────────────── */
const METIN = {
  hover: ['Rotor havayı aşağı iter', 'Akış diske yaklaşırken hızlanır; diskte v_i, uzak izde 2 v_i olur ve akım tüpü R/√2 yarıçapına büzülür. Motor gücü havaya aşağı momentum verir.'],
  ileri: ['İleri uçuşta disk öne eğilir', 'İtki öne yatar, yatay bileşeni sürüklemeyi karşılar. İleri hız diske daha çok hava taşır: aynı itki için gereken indüklenmiş hız düşer. İlerleyen pala daha hızlıdır.'],
  otorotasyon: ['Otorotasyonda hava rotoru döndürür', 'Motor gücü yok. Alçalan helikopterde bağıl rüzgâr diske aşağıdan girer; yukarı net akış rotoru döndürür. Gereken güç irtifa kaybından gelir: W · V_d.'],
  yer: ['Zemine yakın, iz yana açılır', 'Zemin izi yavaşlatıp yana çevirir; aynı güçte itki artar. Cheeseman–Bennett: T_IGE / T_OGE = 1 / (1 − (R/4z)²).'],
};
const NS = 'http://www.w3.org/2000/svg';
const guc = $('#guc');
const PMAX = 650e3;
function gucCiz() {
  while (guc.firstChild) guc.firstChild.remove();
  const el = (ad, at) => { const n = document.createElementNS(NS, ad); for (const [k, v] of Object.entries(at)) n.setAttribute(k, v); guc.append(n); return n; };
  const X0 = 0, X1 = 296, w = (P) => (X1 - X0) * P / PMAX;
  el('rect', { class: 'iz', x: X0, y: 18, width: X1 - X0, height: 14, rx: 2 });
  let x = X0;
  for (const [k, P] of [['pi', rj.P_i], ['p0', rj.P_0], ['pp', rj.P_p]]) { if (P > 0) el('rect', { class: k, x, y: 18, width: Math.max(0.5, w(P)), height: 14 }); x += w(P); }
  const tt = el('text', { class: 'toplam', x: Math.min(X1, x), y: 12, 'text-anchor': x > 200 ? 'end' : 'start' });
  tt.textContent = durum.kip === 'otorotasyon' ? `W · V_d = ${fmt(rj.P / 1e3, 0)} kW` : `${fmt(rj.P / 1e3, 0)} kW`;
  const yaz = (ad, P, xx, sinif) => { const t = el('text', { x: xx, y: 50 }); t.textContent = `${ad} ${fmt(P / 1e3, 0)}`; el('rect', { class: sinif, x: xx, y: 58, width: 10, height: 4 }); return t; };
  yaz('P_i', rj.P_i, 0, 'pi'); yaz('P_0', rj.P_0, 104, 'p0'); yaz('P_p', rj.P_p, 204, 'pp');
}
function panelYaz() {
  const [b, m] = METIN[durum.kip];
  $('#baslik').textContent = b;
  $('#rejim-metin').textContent = m;
  $('#kutle-o').textContent = `${fmt(durum.kutle, 0)} kg`;
  const hizVar = durum.kip === 'ileri' || durum.kip === 'otorotasyon';
  $('#hiz-alan').hidden = !hizVar; $('#yuk-alan').hidden = durum.kip !== 'yer';
  if (hizVar) {
    const [lo, hi] = HIZ_ARALIK[durum.kip], g = $('#hiz');
    g.min = String(lo); g.max = String(hi); g.value = String(durum.hiz[durum.kip]);
    $('#hiz-o').textContent = `${fmt(durum.hiz[durum.kip], 0)} m/s · ${fmt(durum.hiz[durum.kip] * 1.943844, 0)} kt`;
  }
  $('#yuk-o').textContent = `${fmt(durum.z, 1)} m · z/R ${fmt(durum.z / R, 2)}`;
  $('#guc-yon').innerHTML = rj.gucYonu === 'hava-rotor'
    ? '<b>İrtifa → hava → rotor</b> · motor gücü sıfır'
    : `<b>Motor → rotor → hava</b> · ideal (κ = 1) ${durum.kip === 'yer' ? 'serbest hava değeri' : ''}`;
  gucCiz();
  const model = flightState(durum.kip === 'otorotasyon' ? 'autorotation' : durum.kip === 'ileri' ? 'forward' : 'hover', { massKg: durum.kutle, radiusM: R, rpm: RPM, speedMs: rj.V });
  const satir = [
    ['Disk yükü T/A', `${fmt(model.diskLoading, 0)} N/m²`],
    ['Hover v_h = √(T/2ρA)', `${fmt(rj.vh, 2)} m/s`],
  ];
  if (rj.V > 0) satir.push(['v_i (Glauert)', `${fmt(rj.vi, 2)} m/s`], ['İlerleme oranı μ', fmt(rj.mu, 3)], ['Uç hızı ilerleyen · geri', `${fmt(rj.uc + rj.V, 0)} · ${fmt(rj.uc - rj.V, 0)} m/s`]);
  else satir.push(['Uç hızı Ω R', `${fmt(rj.uc, 0)} m/s`]);
  if (durum.kip === 'ileri') satir.push(['Disk eğimi α = atan(D/W)', `${fmt(rj.alfa * 180 / Math.PI, 2)}°`]);
  if (durum.kip === 'otorotasyon') satir.push(['İniş hızı V_d = P/W', `${fmt(rj.Vd, 2)} m/s`], ['Diskten net akış', `${fmt(rj.netAkis, 2)} m/s yukarı`]);
  if (durum.kip === 'yer') satir.push(['İtki oranı (aynı güç)', rj.kYer ? `× ${fmt(rj.kYer, 3)}` : 'tanımsız (z ≤ R/4)']);
  $('#okuma').innerHTML = satir.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  $('#ust-not').textContent = `Kütle ${fmt(durum.kutle, 0)} kg · Ø ${fmt(2 * R, 1)} m · ${RPM} dev/dk · deniz seviyesi ρ = 1,225 kg/m³`;
}

/* ── çizim ────────────────────────────────────────────────────────── */
function ciz() {
  const tGor = durum.zaman;
  rotorGuncelle(heli, { psi: 0.35 + rotorAzimutu(tGor, { yavaslatma: YAVAS }), kolektif: durum.kip === 'otorotasyon' ? 2 : 8, boyuna: 0, yanal: 0 });
  akis.guncelle(tGor * YAVAS);
  const ag = durum.kip === 'otorotasyon' ? ` · alçalma ${fmt(rj.Vd, 1)} m/s` : '';
  $('#altyazi').innerHTML = `<b>${METIN[durum.kip][0]}</b>${ag} · çizgi rengi yerel hız · ekranda 1/8 ağır çekim (rotor ve akış aynı oranla)`;
  S.ciz();
  etiketler();
}
let son = null;
function dongu(z) {
  const dt = son === null ? 0 : Math.min(0.05, (z - son) / 1000); son = z;
  if (durum.akiyor) durum.zaman += dt;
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
  $('#rejim').setAttribute('aria-labelledby', `sekme-${kip}`);
  const u = new URL(location.href); u.searchParams.set('kip', kip); history.replaceState(null, '', u);
  rejimKur(); panelYaz(); ciz();
}
for (const b of document.querySelectorAll('.rk-kipler button')) b.addEventListener('click', () => kipAyarla(b.dataset.kip));
$('.rk-kipler').addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
  e.preventDefault();
  const i = (KIPLER.indexOf(durum.kip) + (e.key === 'ArrowRight' ? 1 : KIPLER.length - 1)) % KIPLER.length;
  kipAyarla(KIPLER[i]); document.querySelector(`.rk-kipler [data-kip="${KIPLER[i]}"]`).focus();
});
let bekleyen = 0;
function yenidenKur() { cancelAnimationFrame(bekleyen); bekleyen = requestAnimationFrame(() => { rejimKur(); panelYaz(); if (!durum.akiyor) ciz(); }); }
$('#kutle').value = String(durum.kutle);
$('#kutle').addEventListener('input', (e) => { durum.kutle = Number(e.target.value); $('#kutle-o').textContent = `${fmt(durum.kutle, 0)} kg`; yenidenKur(); });
$('#hiz').addEventListener('input', (e) => { durum.hiz[durum.kip] = Number(e.target.value); yenidenKur(); });
$('#yuk').value = String(durum.z);
$('#yuk').addEventListener('input', (e) => { durum.z = Number(e.target.value); yenidenKur(); });
function akisDugme() {
  const d = $('#akis');
  d.setAttribute('aria-pressed', String(durum.akiyor));
  d.textContent = durum.akiyor ? 'Akışı durdur' : 'Akışı oynat';
}
$('#akis').addEventListener('click', () => { durum.akiyor = !durum.akiyor; akisDugme(); });
addEventListener('keydown', (e) => {
  if (e.target.closest?.('input, select, textarea, [role="tablist"]')) return;
  if (e.key === ' ') { e.preventDefault(); $('#akis').click(); }
});
new ResizeObserver(() => { if (cerceve) { kadrajla(); ciz(); } }).observe(sahneEl);

/* ── açılış ───────────────────────────────────────────────────────── */
akisDugme();
kipAyarla(durum.kip);
$('#yukleniyor').hidden = true;
requestAnimationFrame(dongu);
window.rotorRejim = { durum, kipAyarla, rejim: () => rj };
