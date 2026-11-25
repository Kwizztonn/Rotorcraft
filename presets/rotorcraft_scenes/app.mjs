/* rotorcraft_scenes — beş sahnelik hikâye: kaldırma, çevrimsel, tork dengesi, otorotasyon, tiltrotor geçişi.
 *
 * Her sahnede tek kahraman öğe ve ölçülü bir kamera hareketi (10 s, yumuşak başlangıç/bitiş,
 * sonra sabit). Helikopter rotorcraft_blocks kitinden; tiltrotor bu klasördeki tiltrotor.mjs'den.
 * Sayılar rotor-akis.mjs (momentum teorisi, Glauert, enerji yöntemi) ve rotorcraft-model'den.
 *
 * URL: ?sahne=<id|0..4>  ?t=<sn> (sahne içi zamanı dondurur)  ?export=1 (yalnız sahne)
 * Klavye: ← → sahne, boşluk hareketi durdurur.
 */
import * as THREE from 'three';
import { studyoKur, akisParcaciklari, izUret, etiketKatmani } from '../rotorcraft_blocks/heli-studyo.mjs';
import { heliMalzemeleri, helikopterKur, rotorGuncelle, rotorAzimutu, OLCU } from '../rotorcraft_blocks/heli-parcalar.mjs';
import { rejim, akisAlani, tupOrani } from '../rotorcraft_blocks/rotor-akis.mjs';
import { fmt } from '../rotorcraft_blocks/rotorcraft-model.mjs';
import { ok3B } from '../core/isaretci-3b.mjs';
import { tiltrotorKur, TILT } from './tiltrotor.mjs';

/* ── parametreler ─────────────────────────────────────────────────── */
const q = new URLSearchParams(location.search);
if (q.get('export') === '1') document.documentElement.dataset.export = 'true';
const azalt = matchMedia('(prefers-reduced-motion: reduce)').matches;
const sabitT = q.has('t') && Number.isFinite(Number(q.get('t'))) ? Math.max(0, Number(q.get('t'))) : null;   // ?t= sabit zaman
const YAVAS = 1 / 8;
const R = OLCU.anaRotorR, HUB = OLCU.gobekZ, RPM = OLCU.anaRotorDevir, KUTLE = 3000;
const H = 7.5;                                     // uçuş yüksekliği (kızak altı, m)
const KAMERA_SURE = 10;

/* ── sayılar (modelden) ───────────────────────────────────────────── */
const hov = rejim('hover', { kutleKg: KUTLE, R, rpm: RPM });
const ile = rejim('ileri', { kutleKg: KUTLE, R, rpm: RPM, V: 60 });
const oto = rejim('otorotasyon', { kutleKg: KUTLE, R, rpm: RPM, V: 30 });
const OMEGA = hov.omega, Q = hov.P / OMEGA, KOL = 6.62, TK = Q / KOL;   // tork, kuyruk kolu (kuyruk rotoru ekseni x = −6,62 m), kuyruk itkisi

const SAHNELER = [
  { id: 'kaldirma', ad: 'Kaldırma', kas: '01 · Kaldırma', baslik: 'Havayı aşağı hızlandır',
    giris: 'Hover’da rotor bir momentum diskidir: itki, havaya her saniye verilen aşağı momentumdur.',
    altyazi: `Akış diske yaklaşırken hızlanır: diskte v_h = ${fmt(hov.vh, 1)} m/s, uzak izde iki katı. Akım tüpü R/√2'ye büzülür.`,
    bilgi: ['Hover indüklenmiş hızı', `${fmt(hov.vh, 1)} m/s`, `v_h = √(T/2ρA) · ${fmt(KUTLE, 0)} kg, Ø ${fmt(2 * R, 1)} m, deniz seviyesi`],
    maddeler: [`İdeal indüklenmiş güç T · v_h = ${fmt(hov.P_i / 1e3, 0)} kW`, 'Disk büyüdükçe aynı itki daha yavaş akışla, daha az güçle elde edilir', 'Çizgi rengi yerel hız: koyu yavaş, açık hızlı'],
    kamera: [{ az: -64, el: 4, d: 40, h: [0, 0, 8.6] }, { az: -40, el: 13, d: 33, h: [0, 0, 8.0] }] },
  { id: 'cevrimsel', ad: 'Çevrimsel', kas: '02 · Kumanda', baslik: 'Diski eğ, kuvveti yönlendir',
    giris: 'Çevrimsel kumanda rotor diskini öne yatırır; itkinin yatay bileşeni aracı ileri çeker.',
    altyazi: `60 m/s'de disk ${fmt(ile.alfa * 180 / Math.PI, 1)}° öne eğik: T · sin α = D = ${fmt(ile.D / 1e3, 2)} kN, T · cos α ≈ W.`,
    bilgi: ['Disk eğimi · 60 m/s', `${fmt(ile.alfa * 180 / Math.PI, 1)}°`, `tan α = D/W · D = ½ρfV², f = 1,15 m² (model varsayımı)`],
    maddeler: ['Pala hatvesi her turda sinüs gibi değişir: θ₀ + θ₁c cos ψ + θ₁s sin ψ', 'Disk eğilir, gövde onu izler', `İleri uçuşta indüklenmiş hız düşer: ${fmt(ile.vi, 1)} m/s (Glauert)`],
    kamera: [{ az: -98, el: 3, d: 31, h: [-0.8, 0, 11.4] }, { az: -80, el: 8, d: 28, h: [-0.8, 0, 11.6] }] },
  { id: 'tork', ad: 'Tork dengesi', kas: '03 · Tork', baslik: 'Her dönüşün bir karşılığı var',
    giris: 'Motor ana rotoru döndürürken gövde ters yönde dönmek ister; kuyruk rotoru bu torku yan itkiyle kapatır.',
    altyazi: `Q = P/Ω = ${fmt(Q / 1e3, 1)} kN·m · kuyruk itkisi Q/ℓ = ${fmt(TK / 1e3, 2)} kN, kol ℓ = ${fmt(KOL, 2)} m · ana rotor üstten saat tersi döner.`,
    bilgi: ['Kuyruk rotoru itkisi', `${fmt(TK / 1e3, 2)} kN`, `Q = P/Ω, P = ${fmt(hov.P / 1e3, 0)} kW ideal hover gücü, Ω = ${fmt(OMEGA, 1)} rad/s`],
    maddeler: ['Pedal kuyruk rotoru hatvesini değiştirir: tork dengesi bilerek bozulur, burun döner', 'Koaksiyel ve tandem düzenlerde iki rotor torkları birbirini götürür', `Kuyruk rotoru ${fmt(OLCU.anaRotorDevir * OLCU.anaRotorR / OLCU.kuyrukRotorR, 0)} dev/dk (eşit uç hızı varsayımı)`],
    kamera: [{ az: -150, el: 66, d: 32, h: [-1.6, 0, 9.4] }, { az: -120, el: 56, d: 28, h: [-1.8, 0, 9.4] }] },
  { id: 'otorotasyon', ad: 'Otorotasyon', kas: '04 · Güç kaybı', baslik: 'Rotor, motorsuz da döner',
    giris: 'Motor susunca alçalan helikopterde bağıl rüzgâr diske aşağıdan girer; diskin orta bölgesi rotoru sürükler.',
    altyazi: `30 m/s ileri hızda iniş V_d = P/W = ${fmt(oto.Vd, 1)} m/s · diskten net ${fmt(oto.netAkis, 1)} m/s yukarı akış · bölge sınırları nitel.`,
    bilgi: ['İniş hızı · enerji yöntemi', `${fmt(oto.Vd, 1)} m/s`, `W · V_d = P_i + P_0 + P_p = ${fmt(oto.P / 1e3, 0)} kW (30 m/s, ideal)`],
    maddeler: ['Orta halka sürükleyici bölge: aerodinamik kuvvet dönüş yönüne eğik', 'Dış halka sürüklenen bölge, iç halka tutunma kaybı', 'Bölge sınırları ders kitabı çizimi gibi nitel; çözülmedi'],
    kamera: [{ az: -46, el: 30, d: 34, h: [0, 0, 10.6] }, { az: -28, el: 24, d: 30, h: [0, 0, 10.8] }] },
  { id: 'tiltrotor', ad: 'Tiltrotor', kas: '05 · Geçiş', baslik: 'Rotoru çevir, yükü kanada aktar',
    giris: 'Tiltrotor hover’da helikopter gibi kalkar; nacelle öne döndükçe itki ileri, ağırlık kanada geçer.',
    altyazi: 'Nacelle 90° → 0° · itki yönü nacelle ekseniyle döner · geçiş koridoru ve kaldırma paylaşımı modellenmedi.',
    bilgi: ['Nacelle açısı', '90°', `proprotor Ø ${fmt(2 * TILT.R, 1)} m · iki rotor ters döner`],
    maddeler: ['Hover: itki yukarı, kanat taşımaz', 'Geçiş: itki yönü ve kanat kaldırması sürekli yeniden paylaşılır', 'Seyir: proprotor pervane olur, kanat taşır'],
    kamera: [{ az: -60, el: 10, d: 44, h: [-0.6, 0, 11.6] }, { az: -36, el: 15, d: 38, h: [-0.6, 0, 11.4] }] },
];
const sahneSec = () => {
  const s = q.get('sahne');
  const i = SAHNELER.findIndex(x => x.id === s);
  return i >= 0 ? i : Math.min(SAHNELER.length - 1, Math.max(0, Number(s) || 0));
};
const durum = { i: sahneSec(), t: sabitT ?? 0, akiyor: sabitT === null && !azalt, gorulen: new Set() };

const $ = (s) => document.querySelector(s);
const sahneEl = $('#sahne');
function hataGoster(e) {
  const el = $('#yukleniyor'); el.hidden = false;
  el.textContent = `Sahne kurulamadı: ${e?.message || e}. Bu sayfa WebGL ister; donanım hızlandırma kapalıysa açıp yenileyin.`;
}
addEventListener('error', (e) => hataGoster(e.error || e.message));
addEventListener('unhandledrejection', (e) => hataGoster(e.reason));

/* ── stüdyo ───────────────────────────────────────────────────────── */
const S = studyoKur(sahneEl, { yorunge: false });
S.isikYerlestir(new THREE.Box3(new THREE.Vector3(-11, -8, 0), new THREE.Vector3(9, 8, 14)), 0);
const M = heliMalzemeleri();
const heli = helikopterKur({ M });
const pivot = new THREE.Group(); pivot.position.set(0, 0, HUB + H);
heli.position.set(0, 0, -HUB); pivot.add(heli);
S.scene.add(pivot);
const tilt = tiltrotorKur(M);
tilt.position.z = H + 0.6;
S.scene.add(tilt);

/* oklar (core/isaretci-3b) — renkler: beyaz kahraman, gri yardımcı, mavi akış */
const ok = (renk, op = 0.95, r = 0.06) => { const o = ok3B({ renk, yaricap: r, basBoy: 0.55, basYaricap: 0.2, opaklik: op }); S.scene.add(o.grup); return o; };
const okT = ok(0xf2f4f7), okW = ok(0x8b93a3, 0.85), okBil = ok(0x7fc4d6, 0.9), okDik = ok(0x8b93a3, 0.7);
const gizle = (...o) => o.forEach(x => x.yerlestir(new THREE.Vector3(), new THREE.Vector3()));

/* tork yayı: göbek çevresinde 300°'lik ince boru; ucu core/isaretci-3b oku */
const torkMat = new THREE.MeshBasicMaterial({ color: 0x8b93a3, transparent: true, opacity: 0.85 }); torkMat.toneMapped = false;
const yay = (() => {
  const pts = []; const r = 2.2;
  for (let k = 0; k <= 60; k++) { const a = -2.6 + k / 60 * 4.6; pts.push(new THREE.Vector3(r * Math.cos(a), r * Math.sin(a), 0)); }
  const egri = new THREE.CatmullRomCurve3(pts);
  const m = new THREE.Mesh(new THREE.TubeGeometry(egri, 80, 0.05, 8, false), torkMat);
  const uc = ok3B({ malzeme: torkMat, yaricap: 0.05, basBoy: 0.55, basYaricap: 0.2 });
  const a1 = -2.6, a0 = a1 + 0.25;                // gövde tepkisi: saat yönü (ana rotorun tersi)
  uc.yerlestir(new THREE.Vector3(r * Math.cos(a0), r * Math.sin(a0), 0), new THREE.Vector3(r * Math.cos(a1 - 0.18), r * Math.sin(a1 - 0.18), 0));
  const g = new THREE.Group(); g.add(m, uc.grup); g.position.set(0, 0, H + HUB + 0.9); S.scene.add(g);
  return g;
})();

/* otorotasyon bölgeleri: üç halka (iç tutunma kaybı, orta sürükleyici, dış sürüklenen) */
const bolgeler = new THREE.Group(); bolgeler.position.z = -0.06; pivot.add(bolgeler);
for (const [r0, r1, renk, op] of [[0.16, 0.25, '#4a4f58', 0.5], [0.25, 0.7, '#7fc4d6', 0.55], [0.7, 1.0, '#2c3a45', 0.55]]) {
  const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(renk), transparent: true, opacity: op, depthWrite: false, side: THREE.DoubleSide });
  mat.toneMapped = false;
  bolgeler.add(new THREE.Mesh(new THREE.RingGeometry(r0 * R, r1 * R * 0.997, 128, 1), mat));
}

/* akım tüpü halkaları (sahne 1): r(ζ) = R √(v_i / w(ζ)) — momentum teorisi + süreklilik */
const tupMat = new THREE.MeshBasicMaterial({ color: 0x7fc4d6, transparent: true, opacity: 0.55, depthWrite: false }); tupMat.toneMapped = false;
const tup = new THREE.Group(); tup.position.z = HUB + H; S.scene.add(tup);
for (const z of [-0.5, 0, 0.45, 0.9, 1.4]) {
  const h = new THREE.Mesh(new THREE.TorusGeometry(R * tupOrani(z), z === 0 ? 0.045 : 0.03, 6, 128), tupMat);
  h.position.z = -z * R; tup.add(h);
}
/* disk kenarı (sahne 2): eğik diskin çevresi, ince gri halka */
const diskKenar = new THREE.Mesh(new THREE.TorusGeometry(R, 0.03, 6, 160), new THREE.MeshBasicMaterial({ color: 0x8b93a3 }));
diskKenar.material.toneMapped = false; diskKenar.position.z = 0.05; pivot.add(diskKenar);
const E = etiketKatmani(sahneEl);

/* akış parçacıkları */
const akis = akisParcaciklari({ sayi: 620, yaricap: 0.022, yavas: '#2f4756', hizli: '#bfe3ee', opaklik: 0.85 });
S.scene.add(akis.mesh);
function izKur(rj, Uw) {
  const alan = akisAlani({ vi: rj.vi, R, U: Uw });
  const tohum = [];
  if (!Uw[0] && !Uw[2]) {
    const s0 = -0.62, c0 = tupOrani(s0);
    [[0.22, 5], [0.42, 9], [0.6, 13], [0.76, 17], [0.9, 21]].forEach(([f, n], k) => {
      for (let i = 0; i < n; i++) { const a = (i + 0.5 * k) * 2 * Math.PI / n; tohum.push([f * c0 * R * Math.cos(a), f * c0 * R * Math.sin(a), -s0 * R]); }
    });
  } else {
    const L = Math.hypot(...Uw), u = Uw.map(x => x / L), e1 = [0, 1, 0];
    const e2 = [u[1] * e1[2] - u[2] * e1[1], u[2] * e1[0] - u[0] * e1[2], u[0] * e1[1] - u[1] * e1[0]];
    for (let iy = 0; iy < 7; iy++) for (const z of [-0.22, 0.06]) tohum.push([0, 1, 2].map(i => -1.7 * R * u[i] + (-0.84 + iy * 0.28) * R * e1[i] + z * R * e2[i]));
  }
  const vmax = Math.max(rj.vi * 2, rj.V, rj.Vd);
  const iz = izUret(alan, tohum, { dt: 0.012 * R / vmax, adim: 700, cikis: (p) => Math.hypot(...p) > (Uw[0] ? 1.9 : 2.4) * R || p[2] < -1.9 * R });
  const hub = new THREE.Vector3(0, 0, HUB + H), v = new THREE.Vector3();
  for (const z of iz) for (let i = 0; i < z.p.length; i += 3) { v.set(z.p[i], z.p[i + 1], z.p[i + 2]).add(hub); z.p[i] = v.x; z.p[i + 1] = v.y; z.p[i + 2] = v.z; }
  akis.izleriKur(iz, { hizRef: vmax, kuyrukS: 0.55 / vmax, izBasina: Uw[0] ? 12 : 8 });
}

/* ── sahne kurulumu ───────────────────────────────────────────────── */
const yumusak = (u) => { const x = Math.min(1, Math.max(0, u)); return x * x * (3 - 2 * x); };
let aktif = null;
function sahneKur(i) {
  durum.i = i; const s = SAHNELER[i]; aktif = s.id;
  durum.gorulen.add(i);
  heli.visible = s.id !== 'tiltrotor'; tilt.visible = s.id === 'tiltrotor';
  pivot.rotation.y = s.id === 'cevrimsel' ? ile.alfa : 0;
  akis.mesh.visible = s.id === 'kaldirma' || s.id === 'otorotasyon';
  bolgeler.visible = s.id === 'otorotasyon';
  yay.visible = s.id === 'tork';
  tup.visible = s.id === 'kaldirma';
  diskKenar.visible = s.id === 'cevrimsel';
  gizle(okT, okW, okBil, okDik);
  if (s.id === 'kaldirma') izKur(hov, [0, 0, 0]);
  if (s.id === 'otorotasyon') izKur(oto, [-oto.V, 0, oto.Vd]);
  /* metin */
  $('#kas').textContent = s.kas; $('#baslik').textContent = s.baslik; $('#giris').textContent = s.giris;
  $('#altyazi').textContent = s.altyazi;
  $('#bilgi-etiket').textContent = s.bilgi[0]; $('#bilgi-deger').textContent = s.bilgi[1]; $('#bilgi-not').textContent = s.bilgi[2];
  $('#maddeler').innerHTML = s.maddeler.map(m => `<li>${m}</li>`).join('');
  for (const [k, b] of [...document.querySelectorAll('#sahneler button')].entries()) {
    if (k === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
    b.dataset.durum = durum.gorulen.has(k) && k !== i ? 'tamam' : '';
  }
  $('#sonraki').textContent = i === SAHNELER.length - 1 ? 'Baştan izle' : 'Sonraki sahne';
  const u = new URL(location.href); u.searchParams.set('sahne', s.id); history.replaceState(null, '', u);
}

/* ── kamera: iki anahtar kare arasında yumuşak geçiş, sonra sabit ── */
const _p = new THREE.Vector3(), _h = new THREE.Vector3();
function kamera(s, t) {
  const [a, b] = s.kamera;
  const k = azalt ? 1 : yumusak(t / KAMERA_SURE);
  const lerp = (x, y) => x + (y - x) * k;
  const az = lerp(a.az, b.az) * Math.PI / 180, el = lerp(a.el, b.el) * Math.PI / 180, d = lerp(a.d, b.d);
  _h.set(lerp(a.h[0], b.h[0]), lerp(a.h[1], b.h[1]), lerp(a.h[2], b.h[2]));
  _p.set(Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el)).multiplyScalar(d).add(_h);
  S.camera.position.copy(_p); S.camera.lookAt(_h);
  /* panelsiz alanın ortası: başlık bloğu için hafif aşağı kaydır */
  const w = sahneEl.clientWidth, hgt = sahneEl.clientHeight;
  S.camera.setViewOffset(w, hgt, 0, -Math.round(hgt * 0.04), w, hgt);
  S.camera.near = 0.1; S.camera.far = 400; S.camera.updateProjectionMatrix();
}

/* ── çizim ────────────────────────────────────────────────────────── */
function ciz() {
  const s = SAHNELER[durum.i], t = durum.t;
  const psi = 0.35 + (azalt && sabitT === null ? 0 : rotorAzimutu(t, { yavaslatma: YAVAS }));
  kamera(s, t);
  const hub = new THREE.Vector3(0, 0, HUB + H);
  if (s.id === 'tiltrotor') {
    const nac = 90 * (1 - yumusak((t - 1.5) / 8));
    tilt.userData.guncelle({ nacelleDeg: nac, psi: psi * 1.6 });
    $('#bilgi-deger').textContent = `${fmt(nac, 0)}°`;
    const c = new THREE.Vector3(TILT.pivotX, 0, TILT.pivotZ + tilt.position.z), r = nac * Math.PI / 180;
    const yon = new THREE.Vector3(Math.cos(r), 0, Math.sin(r));
    okT.yerlestir(c.clone().addScaledVector(yon, 1.2), c.clone().addScaledVector(yon, 6.2));
  } else {
    rotorGuncelle(heli, {
      psi, kolektif: s.id === 'otorotasyon' ? 2 : 8,
      boyuna: s.id === 'cevrimsel' ? -4 : 0, yanal: 0, kuyrukHatve: s.id === 'tork' ? 14 : 8,
    });
    if (s.id === 'kaldirma') {
      okT.yerlestir(hub.clone().add(new THREE.Vector3(0, 0, 0.6)), hub.clone().add(new THREE.Vector3(0, 0, 4.4)));
    } else if (s.id === 'cevrimsel') {
      /* kahraman: eğik itki; yardımcılar: dikey bileşen (≈ W) ve yatay bileşen (= D), ölçekli 4 m = T */
      const a = ile.alfa, L = 4.4, n = new THREE.Vector3(Math.sin(a), 0, Math.cos(a));
      const o = hub.clone().addScaledVector(n, 0.6);
      okT.yerlestir(o, o.clone().addScaledVector(n, L));
      okDik.yerlestir(o, o.clone().add(new THREE.Vector3(0, 0, L * Math.cos(a))));
      const ust = o.clone().add(new THREE.Vector3(0, 0, L * Math.cos(a)));
      okBil.yerlestir(ust, ust.clone().add(new THREE.Vector3(Math.max(0.6, L * Math.sin(a) * 3), 0, 0)));
    } else if (s.id === 'tork') {
      /* kahraman: kuyruk rotoru itkisi (sağa, −Y), boy ∝ itki (1 kN = 1,2 m) */
      const kr = new THREE.Vector3(-6.62, 0.3, 2.18 + H);
      okT.yerlestir(kr.clone().add(new THREE.Vector3(0, -0.5, 0)), kr.clone().add(new THREE.Vector3(0, -0.5 - 1.2 * TK / 1e3, 0)));
    }
  }
  if (akis.mesh.visible) akis.guncelle(t * YAVAS);
  S.ciz();
  etiketler(s, t);
}
/* sahne etiketleri: kahraman öğe şampanya değil beyaz; yalnız geniş ekranda */
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
function etiketler(s, t) {
  if (sahneEl.clientWidth < 900) { E.gizle(true); return; }
  E.gizle(false);
  const hz = HUB + H, L = [];
  if (s.id === 'kaldirma') {
    L.push({ id: 'disk', ad: `Diskte v_h = ${fmt(hov.vh, 1)} m/s`, alt: 'tüp yarıçapı R', p: V3(0, -R, hz), taraf: 'sag' });
    L.push({ id: 'iz', ad: `Uzak iz 2 v_h = ${fmt(2 * hov.vh, 1)} m/s`, alt: 'tüp yarıçapı → R/√2', p: V3(0, -R * tupOrani(1.4), hz - 1.4 * R), taraf: 'sag' });
    L.push({ id: 'ust', ad: 'Akış öncesi: yavaş, geniş', alt: 'hava diske doğru hızlanır', p: V3(0, -R * tupOrani(-0.5), hz + 0.5 * R), taraf: 'sol' });
  } else if (s.id === 'cevrimsel') {
    const a = ile.alfa, n = V3(Math.sin(a), 0, Math.cos(a)), o = V3(0, 0, hz).addScaledVector(n, 0.6);
    L.push({ id: 'T', ad: 'İtki T', alt: 'disk normali boyunca', p: o.clone().addScaledVector(n, 3.6), taraf: 'sag' });
    L.push({ id: 'W', ad: 'T cos α ≈ W', alt: 'ağırlığı taşır', p: o.clone().add(V3(0, 0, 2.2)), taraf: 'sol' });
    L.push({ id: 'D', ad: `T sin α = D · ${fmt(ile.D / 1e3, 2)} kN`, alt: 'çizimde × 3', p: o.clone().add(V3(0.6, 0, 4.4 * Math.cos(a))), taraf: 'sag' });
  } else if (s.id === 'tork') {
    L.push({ id: 'Tk', ad: `Kuyruk itkisi ${fmt(TK / 1e3, 2)} kN`, alt: `kol ℓ = ${fmt(KOL, 2)} m`, p: V3(-6.62, -0.5 - 0.6 * TK / 1e3, 2.18 + H), taraf: 'sol' });
    L.push({ id: 'Q', ad: `Gövde tepkisi Q = ${fmt(Q / 1e3, 1)} kN·m`, alt: 'ana rotorun tersine', p: V3(2.2 * Math.cos(1.2), 2.2 * Math.sin(1.2), H + HUB + 0.9), taraf: 'sag' });
  } else if (s.id === 'otorotasyon') {
    L.push({ id: 'sur', ad: 'Sürükleyici bölge', alt: 'rotoru döndürür', p: V3(0.48 * R * Math.cos(-2.2), 0.48 * R * Math.sin(-2.2), hz), taraf: 'sol' });
    L.push({ id: 'dis', ad: 'Sürüklenen bölge', alt: 'dönüşü yavaşlatır', p: V3(0.85 * R * Math.cos(-1.2), 0.85 * R * Math.sin(-1.2), hz), taraf: 'sag' });
    L.push({ id: 'ic', ad: 'Tutunma kaybı', alt: 'iç bölge', p: V3(0.2 * R * Math.cos(-2.6), 0.2 * R * Math.sin(-2.6), hz), taraf: 'sol' });
  } else if (s.id === 'tiltrotor') {
    const nac = 90 * (1 - yumusak((t - 1.5) / 8)), r = nac * Math.PI / 180;
    const c = V3(TILT.pivotX, 0, TILT.pivotZ + tilt.position.z);
    L.push({ id: 'itki', ad: 'İtki yönü', alt: `nacelle ${fmt(nac, 0)}°`, p: c.clone().addScaledVector(V3(Math.cos(r), 0, Math.sin(r)), 5.0), taraf: 'sag' });
    L.push({ id: 'nac', ad: 'Nacelle', alt: 'kanat ucunda döner', p: V3(TILT.pivotX, -TILT.nacelleY, TILT.pivotZ + tilt.position.z), taraf: 'sol' });
  }
  E.guncelle(S.camera, L, { sol: 32, sag: sahneEl.clientWidth - 32, ust: 140, alt: sahneEl.clientHeight - 80, aralik: 50 });
}

let son = null;
function dongu(z) {
  const dt = son === null ? 0 : Math.min(0.05, (z - son) / 1000); son = z;
  if (durum.akiyor) durum.t += dt;
  ciz();
  requestAnimationFrame(dongu);
}

/* ── gezinti ─────────────────────────────────────────────────────── */
const liste = $('#sahneler');
SAHNELER.forEach((s, i) => {
  const li = document.createElement('li'), b = document.createElement('button');
  b.type = 'button'; b.innerHTML = `<span>${String(i + 1).padStart(2, '0')}</span>${s.ad}`;
  b.addEventListener('click', () => git(i));
  li.append(b); liste.append(li);
});
function git(i) { sahneKur(i); durum.t = sabitT ?? 0; ciz(); }
$('#sonraki').addEventListener('click', () => git((durum.i + 1) % SAHNELER.length));
function durdurDugme() { const d = $('#durdur'); d.setAttribute('aria-pressed', String(!durum.akiyor)); d.textContent = durum.akiyor ? 'Durdur' : 'Sürdür'; }
$('#durdur').addEventListener('click', () => { durum.akiyor = !durum.akiyor; durdurDugme(); });
addEventListener('keydown', (e) => {
  if (e.target.closest?.('input, select, textarea')) return;
  if (e.key === 'ArrowRight') { e.preventDefault(); git(Math.min(SAHNELER.length - 1, durum.i + 1)); }
  if (e.key === 'ArrowLeft') { e.preventDefault(); git(Math.max(0, durum.i - 1)); }
  if (e.key === ' ') { e.preventDefault(); $('#durdur').click(); }
});
new ResizeObserver(() => { S.boyutla(); ciz(); }).observe(sahneEl);

/* ── açılış ───────────────────────────────────────────────────────── */
durdurDugme();
sahneKur(durum.i);
S.boyutla();
$('#yukleniyor').hidden = true;
requestAnimationFrame(dongu);
window.rotorSahneleri = { durum, git, SAHNELER };
