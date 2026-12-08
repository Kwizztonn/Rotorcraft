import { readFileSync, existsSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  AIRFRAMES, diskArea, diskLoading, inducedVelocityHover, tipSpeed,
  advanceRatio, tipMach, swashplateState, flightState
} from '../presets/rotorcraft_blocks/rotorcraft-model.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const presets = ['rotorcraft_blocks', 'rotorcraft_anatomy', 'rotorcraft_dynamics', 'rotorcraft_scenes'];
let passed = 0;
const failures = [];
function check(ok, label) { if (ok) { passed++; } else { failures.push(label); } }
function near(a, b, eps = 1e-9) { return Math.abs(a - b) <= eps; }

for (const preset of presets) {
  const dir = resolve(root, 'presets', preset);
  for (const file of ['index.html', 'README.md', 'motion-manifest.json']) {
    check(existsSync(resolve(dir, file)), `${preset}/${file} eksik`);
  }
  const html = readFileSync(resolve(dir, 'index.html'), 'utf8');
  check(/<html\s+lang="tr"/i.test(html), `${preset}: lang=tr yok`);
  check(/name="viewport"/i.test(html), `${preset}: viewport yok`);
  check(/type="module"/i.test(html), `${preset}: module script yok`);
  check(/prefers-reduced-motion/.test(readFileSync(resolve(dir, 'style.css'), 'utf8')), `${preset}: reduced-motion CSS yok`);
  check(!/https?:\/\//i.test(html), `${preset}: dış ağ bağımlılığı var`);
  const app = readFileSync(resolve(dir, 'app.mjs'), 'utf8');
  check(!/Math\.random|Date\.now/.test(app), `${preset}: deterministik olmayan saat/rastgelelik var`);
  check(/\?t=|q\.has\('t'\)/.test(app), `${preset}: sabit zaman sözleşmesi yok`);
  check(/export/.test(app), `${preset}: export sözleşmesi yok`);
  const manifest = JSON.parse(readFileSync(resolve(dir, 'motion-manifest.json'), 'utf8'));
  check(manifest.schemaVersion === 1, `${preset}: manifest schemaVersion`);
  check(manifest.preset === preset, `${preset}: manifest preset adı`);
  check(Array.isArray(manifest.motions) && manifest.motions.length > 0, `${preset}: hareket tanımı yok`);
  for (const motion of manifest.motions) {
    for (const key of ['id', 'type', 'truthLevel', 'purpose', 'pauseControl', 'reducedMotion', 'exportState', 'accessibility', 'limitations']) {
      check(typeof motion[key] === 'string' && motion[key].length > 3, `${preset}/${motion.id || '?'}: ${key} eksik`);
    }
  }
}

check(Object.keys(AIRFRAMES).join(',') === 'conventional,coaxial,tandem,tiltrotor', 'dört mimari sözleşmesi');
check(near(diskArea(2), 4 * Math.PI), 'disk alanı');
check(near(diskLoading(1000, 2), 1000 * 9.80665 / (4 * Math.PI)), 'disk yüklemesi');
check(near(inducedVelocityHover(1000, 2) ** 2, 1000 * 9.80665 / (2 * 1.225 * 4 * Math.PI), 1e-8), 'momentum teorisi hover');
check(near(tipSpeed(6, 300), 60 * Math.PI), 'rotor uç hızı');
check(near(advanceRatio(30, 6, 300), 30 / (60 * Math.PI)), 'ilerleme oranı');
check(tipMach(6, 300, 0) > 0.5 && tipMach(6, 300, 0) < 0.6, 'uç Mach aralığı');
const collectiveOnly = swashplateState(8, 0, 0, 117);
check(near(collectiveOnly.pitchDeg, 8), 'kolektif tüm azimutlarda eşit');
const cyc0 = swashplateState(8, 3, 2, 0);
const cyc180 = swashplateState(8, 3, 2, 180);
check(near(cyc0.pitchDeg + cyc180.pitchDeg, 16), 'çevrimsel karşı azimut simetrisi');
const auto = flightState('autorotation', { massKg: 3000, radiusM: 6, rotorCount: 1, rpm: 330 });
check(auto.flowDirection === 'up' && auto.powerFlow === 'air-to-rotor' && auto.verticalSpeed < 0, 'otorotasyon enerji yönü');
const hover = flightState('hover', { massKg: 3000, radiusM: 6, rotorCount: 1, rpm: 330 });
check(hover.flowDirection === 'down' && hover.powerFlow === 'rotor-to-air', 'hover enerji yönü');

/* ── rotorcraft_blocks helikopter kiti (heli-parcalar.mjs) ───────────────
   Kit three.js ile mesh kurar; node `three`'yi bilmez, satıcı dosyasına
   bağlayan çözücü kaydedilir (validate-ucak-bloklari ile aynı yol). Her
   denetim bir işlevdir ki aynı işlev bilerek bozulmuş girdiyle (ters test)
   de koşturulabilsin: bozuk girdiyi YAKALAMAYAN denetim denetim değildir. */
{
  const { register } = await import('node:module');
  const { pathToFileURL } = await import('node:url');
  register(pathToFileURL(resolve(root, 'scripts/three-resolver.mjs')).href, import.meta.url);
  const THREE = await import('three');
  const al = (p) => import(pathToFileURL(resolve(root, p)).href);
  const K = await al('presets/rotorcraft_blocks/heli-parcalar.mjs');
  const { assemblyFromScene } = await al('presets/core/exploded-scene.mjs');
  const A = await al('presets/core/assembly.mjs');

  const BEKLENEN = ['govde', 'inis-takimi', 'kokpit', 'kaporta-motor', 'mgb', 'rotor-basligi', 'ana-palalar', 'kuyruk-konisi', 'stabilizorler', 'kuyruk-rotoru'];
  /** Blok dolu mu: adlı, en az 8 mesh, en az 2000 üçgen, NaN'sız köşe. */
  const blokDolu = (b) => {
    let mesh = 0, tri = 0, nan = false;
    b.traverse((o) => {
      if (!o.isMesh) return;
      mesh++;
      const g = o.geometry; tri += (g.index ? g.index.count : g.attributes.position.count) / 3;
      for (const v of g.attributes.position.array) if (!Number.isFinite(v)) { nan = true; break; }
    });
    return { ok: Boolean(b.name) && mesh >= 8 && tri >= 2000 && !nan, mesh, tri: Math.round(tri), nan };
  };
  /** Montaj sırası tüm blokları TAM BİR KEZ kapsıyor ve zaman sırası artıyor mu. */
  const siraTam = (sira, ids) => sira.length === ids.length && ids.every(id => sira.filter(s => s.id === id).length === 1)
    && sira.every((s, i) => i === 0 || s.baslangic > sira[i - 1].baslangic);
  /** Tam patlatmada (k = 1) eksen hizalı kutu çakışması: çakışan çiftler. */
  const cakismalar = (m, off) => {
    const out = [];
    const ayrik = (a, b) => {
      const ca = A.add(a.pos, off.get(a.id)), cb = A.add(b.pos, off.get(b.id));
      return Math.max(...[0, 1, 2].map(i => Math.abs(ca[i] - cb[i]) - (a.size[i] + b.size[i]) / 2));
    };
    for (let i = 0; i < m.parts.length; i++) for (let j = i + 1; j < m.parts.length; j++) {
      if (ayrik(m.parts[i], m.parts[j]) < -1e-9) out.push(`${m.parts[i].id}/${m.parts[j].id}`);
    }
    return out;
  };
  /** Kuyruk/ana devir oranı 5–6 bandında ve eşit uç hızını veriyor mu. */
  const oranUygun = (Ra, Rk, oran) => oran >= 5 && oran <= 6 && Math.abs(Ra / Rk - oran) < 1e-9
    && Math.abs(tipSpeed(Ra, 385) - tipSpeed(Rk, 385 * oran)) < 1e-6;

  check(K.BLOKLAR.map(b => b.id).join(',') === BEKLENEN.join(','), 'kit: blok listesi tam ve sıralı (10 blok)');
  check(K.BLOKLAR.every(b => b.ad && b.gorev && b.olcu.length >= 3 && b.kaynak), 'kit: her bloğun adı, görevi, ≥ 3 ölçüsü ve kaynağı var');
  const M = K.heliMalzemeleri();
  const heli = K.helikopterKur({ M });
  check(heli.children.map(c => c.name).join(',') === BEKLENEN.join(','), 'kit: helikopterKur 10 bloğu yuvasında kurar');
  for (const b of heli.children) {
    const d = blokDolu(b);
    check(d.ok && b.userData.blok === b.name, `kit: '${b.name}' adlı ve dolu (${d.mesh} mesh, ${d.tri} üçgen${d.nan ? ', NaN' : ''})`);
  }
  for (const id of BEKLENEN) check(K.blokKur(id, { M }).name === id, `kit: blokKur('${id}') tek başına kurulur`);
  check(siraTam(K.MONTAJ_SIRASI, BEKLENEN), 'kit: montaj sırası tüm blokları tam bir kez, artan zamanla kapsar');
  check(K.MONTAJ_SIRASI[0].id === 'govde' && K.MONTAJ_SIRASI.findIndex(s => s.id === 'ana-palalar') > K.MONTAJ_SIRASI.findIndex(s => s.id === 'rotor-basligi'),
    'kit: montaj gövdeyle başlar, palalar başlıktan sonra takılır');
  {
    let p = K.montajPozu(heli, 0);
    const hicbiri = heli.children.every(c => !c.visible);
    p = K.montajPozu(heli, K.montajToplamSure + 0.01);
    const hepsi = heli.children.every(c => c.visible && c.position.length() < 1e-9);
    check(hicbiri && hepsi && p.bitti, 'kit: montaj t = 0 boş, t = son tam ve her blok yuvasında');
  }
  /* patlatma */
  heli.updateMatrixWorld(true);
  const { parts } = K.heliMontajBeyani(THREE, heli, { assemblyFromScene });
  const m = A.createAssembly({ units: 'scene', axis: [0, 0, 1], parts });
  const off = m.explode(1);
  check(parts.length === 12, `kit: patlatma beyanı 10 blok + 2 motor = 12 parça (${parts.length})`);
  const cak = cakismalar(m, off);
  check(cak.length === 0, `kit: k = 1'de parça kutuları çakışmaz${cak.length ? ' — ' + cak.slice(0, 3).join(', ') : ''}`);
  check(Math.hypot(...off.get('govde')) < 1e-9, 'kit: kök (gövde) patlatmada yerinde kalır');
  /* rotor ve kuyruk rotoru devir oranı */
  check(oranUygun(K.OLCU.anaRotorR, K.OLCU.kuyrukRotorR, K.KUYRUK_ORANI), `kit: kuyruk/ana devir oranı ${K.KUYRUK_ORANI} — 5–6 bandında, eşit uç hızı`);
  {
    const kuyruk = heli.getObjectByName('kuyruk-rotoru').userData.rotorRig;
    const psi = 0.7;
    const s = K.rotorGuncelle(heli, { psi, kolektif: 6 });
    check(Math.abs(kuyruk.donen.rotation.y / psi - K.KUYRUK_ORANI) < 1e-12 && Math.abs(s.kuyrukPsi - psi * K.KUYRUK_ORANI) < 1e-12,
      'kit: kuyruk rotoru mesh açısı = ana rotor açısı × oran (dişli bağı)');
  }
  /* eğik tabla: kolektifte düz ve yükselir, çevrimselde eğik; palalar hatve alır */
  {
    const bas = heli.getObjectByName('rotor-basligi').userData.rotorRig;
    const normal = () => new THREE.Vector3(0, 0, 1).applyQuaternion(bas.egikTabla.getWorldQuaternion(new THREE.Quaternion()));
    const z0 = (K.rotorGuncelle(heli, { psi: 0.3, kolektif: 0 }), bas.egikTabla.position.z);
    const sK = K.rotorGuncelle(heli, { psi: 0.3, kolektif: 10, boyuna: 0, yanal: 0 });
    const egimK = normal().angleTo(new THREE.Vector3(0, 0, 1));
    check(egimK < 1e-9 && bas.egikTabla.position.z > z0 + 0.01, `kit: yalnız kolektifte eğik tabla düz (${egimK.toExponential(1)} rad) ve ${((bas.egikTabla.position.z - z0) * 1000).toFixed(1)} mm yükselir`);
    check(sK.palaHatve.every(h => Math.abs(h - 10) < 1e-9), 'kit: yalnız kolektifte dört pala aynı hatvede');
    /* ψ = −LUG_FAZ: birinci palanın hatve çubuğu tam ileride (cos = 1), karşısındaki tam arkada */
    const sC = K.rotorGuncelle(heli, { psi: -K.LUG_FAZ, kolektif: 10, boyuna: 6, yanal: 0 });
    const egimC = normal().angleTo(new THREE.Vector3(0, 0, 1)) * 180 / Math.PI;
    check(egimC > 1, `kit: çevrimselde eğik tabla eğilir (${egimC.toFixed(2)}°)`);
    const fark = Math.max(...sC.palaHatve) - Math.min(...sC.palaHatve);
    check(Math.abs(fark - 12) < 1e-9, `kit: çevrimsel 6° → karşı palalar arası hatve farkı = 12° (${fark.toFixed(2)}°)`);
    const L = [];
    for (let k = 0; k < 24; k++) for (const [kol, boy, yan] of [[0, 0, 0], [10, 6, 0], [16, 8, 8]]) {
      K.rotorGuncelle(heli, { psi: k * Math.PI / 12, kolektif: kol, boyuna: boy, yanal: yan });
      for (const c of bas.hatveCubuklari) L.push(c.scale.y);
    }
    const oynama = (Math.max(...L) - Math.min(...L)) * 1000;
    check(oynama < 8, `kit: hatve çubuğu boyu tüm azimut ve girdilerde sabit (oynama ${oynama.toFixed(1)} mm < 8 mm) — tabla eğimi ile pala hatvesi tutarlı`);
  }
  /* sayfa: üç kip, tek birincil eylem, parametre sözleşmesi */
  {
    const html = readFileSync(resolve(root, 'presets/rotorcraft_blocks/index.html'), 'utf8');
    const app = readFileSync(resolve(root, 'presets/rotorcraft_blocks/app.mjs'), 'utf8');
    check((html.match(/class="[^"]*\bbirincil\b/g) || []).length === 1, 'sayfa: tek birincil eylem');
    check(['bloklar', 'birlestir', 'patlat'].every(k => html.includes(`data-kip="${k}"`)), 'sayfa: üç kip sekmesi');
    check(/explodeObject\(/.test(app) && /q\.get\('kip'\)/.test(app) && /q\.get\('blok'\)/.test(app), 'sayfa: explodeObject + ?kip= + ?blok=');
    check(!/CylinderGeometry|ConeGeometry|LatheGeometry/.test(readFileSync(resolve(root, 'presets/rotorcraft_blocks/heli-parcalar.mjs'), 'utf8')), 'kit: çıplak silindir/koni/torna kurucusu yok');
  }
  /* ── ters testler: bilerek bozulmuş girdi YAKALANMALI ── */
  {
    const eksik = K.MONTAJ_SIRASI.filter(s => s.id !== 'kuyruk-rotoru');
    check(!siraTam(eksik, BEKLENEN), 'ters test: kuyruk rotoru çıkarılmış montaj sırası reddedilir');
    const cift = [...K.MONTAJ_SIRASI, K.MONTAJ_SIRASI[0]].slice(1);
    check(!siraTam(cift, BEKLENEN), 'ters test: gövdesi sona kaymış (sırası bozuk) montaj reddedilir');
    const bosBlok = new THREE.Group(); bosBlok.name = 'govde';
    check(!blokDolu(bosBlok).ok, 'ters test: boş blok "dolu" sayılmaz');
    const sifir = new Map([...off].map(([id, v]) => [id, id === 'kokpit' ? [0, 0, 0] : v]));
    check(cakismalar(m, sifir).length > 0, 'ters test: kokpit gövdenin içinde bırakılınca çakışma yakalanır');
    check(!oranUygun(K.OLCU.anaRotorR, 0.825, K.OLCU.anaRotorR / 0.825), 'ters test: Ø 1,65 m kuyruk rotoruyla oran (6,67) bandın dışında');
  }
  /* ── rotor akışı ve kumanda fiziği (rotor-akis.mjs) — anatomy / dynamics / scenes ──
     Her denetim bir işlevdir; ters testler aynı işlevi bilerek bozulmuş uygulamayla koşar. */
  {
    const F = await al('presets/rotorcraft_blocks/rotor-akis.mjs');
    const RHO = 1.225, G = 9.80665, Rr = K.OLCU.anaRotorR;
    const yakin = (a, b, tol) => Math.abs(a - b) <= tol * Math.max(1, Math.abs(b));
    /* 1) momentum teorisi: v_h² = T / (2ρA) */
    const momentumTutar = (vhF) => [1800, 3000, 4000].every(m => yakin(vhF(m, Rr) ** 2, m * G / (2 * RHO * Math.PI * Rr * Rr), 1e-12));
    check(momentumTutar(F.hoverVi), 'akış: hover v_h = √(T/2ρA) (momentum teorisi)');
    check(yakin(F.rejim('hover', { kutleKg: 3000, R: Rr }).vh, inducedVelocityHover(3000, Rr), 1e-12), 'akış: rejim() v_h, rotorcraft-model.inducedVelocityHover ile aynı');
    /* 2) Glauert: v_i²(V² + v_i²) = v_h⁴, V = 0'da v_h, V ile azalır */
    const glauertTutar = (gF) => {
      const vh = 11.24; let onceki = Infinity;
      for (const V of [0, 5, 15, 30, 45, 60, 75]) {
        const vi = gF(vh, V);
        if (!yakin(vi * vi * (V * V + vi * vi), vh ** 4, 1e-9) || !(vi <= onceki + 1e-12)) return false;
        onceki = vi;
      }
      return yakin(gF(vh, 0), vh, 1e-12);
    };
    check(glauertTutar(F.glauertVi), 'akış: Glauert v_i²(V²+v_i²) = v_h⁴, V = 0 → v_h, V arttıkça azalır');
    /* 3) hız alanı: diskte U − v_i n, uzak izde 2 v_i, akım tüpü R/√2 */
    const alanTutar = (alanF) => {
      const vi = 11.24, A = alanF({ vi, R: Rr }), h = A([0, 0, 0]), uzak = A([0, 0, -40 * Rr]), bir = A([0, 0, -Rr]), ust = A([0, 0, Rr]);
      /* eksen üstü girdap silindiri: w(ζ) = v_i (1 + ζ/√(1+ζ²)) — ζ = ±1'de 1 ± 1/√2 */
      return Math.abs(h[0]) < 1e-12 && Math.abs(h[1]) < 1e-12 && yakin(h[2], -vi, 1e-12) && yakin(uzak[2], -2 * vi, 1e-3)
        && yakin(bir[2], -vi * (1 + Math.SQRT1_2), 1e-9) && yakin(ust[2], -vi * (1 - Math.SQRT1_2), 1e-9);
    };
    check(alanTutar(F.akisAlani), 'akış: alan diskte −v_i, ζ = ±1 için v_i(1 ± 1/√2), uzak izde −2 v_i (momentum teorisi + girdap silindiri)');
    check(yakin(F.tupOrani(1e4), 1 / Math.SQRT2, 1e-6) && yakin(F.tupOrani(0), 1, 1e-12), 'akış: akım tüpü diskte R, uzak izde R/√2 (süreklilik)');
    /* 4) otorotasyonda akış yönü: diskten net akış yukarı, güç havadan rotora; hover'da aşağı */
    const akisYonuTutar = (rejimF) => {
      for (const V of [20, 30, 45, 60]) {
        const o = rejimF('otorotasyon', { kutleKg: 3000, R: Rr, V });
        const v = F.akisAlani({ vi: o.vi, R: Rr, U: [-o.V, 0, o.Vd] })([0, 0, 0]);
        if (!(o.netAkis > 0 && v[2] > 0 && o.gucYonu === 'hava-rotor' && yakin(o.W * o.Vd, o.P, 1e-12))) return false;
      }
      const h = rejimF('hover', { kutleKg: 3000, R: Rr });
      return h.netAkis < 0 && F.akisAlani({ vi: h.vi, R: Rr })([0, 0, 0])[2] < 0 && h.gucYonu === 'rotor-hava';
    };
    check(akisYonuTutar(F.rejim), 'akış: otorotasyonda diskten net akış yukarı (V_d − v_i > 0), W·V_d = P; hover\'da aşağı');
    check(auto.flowDirection === 'up', 'akış: rotorcraft-model.flightState otorotasyon yönü ile tutarlı');
    /* 5) ilerleyen / geri çekilen pala: V(R, 90°) = ΩR + V∞, V(R, 270°) = ΩR − V∞; ters akış dairesi çapı μR */
    const palaHiziTutar = (hizF) => {
      const om = 40.3, V = 45, mu = V / (om * Rr);
      if (!yakin(hizF(Rr, Math.PI / 2, om, V), om * Rr + V, 1e-12) || !yakin(hizF(Rr, 1.5 * Math.PI, om, V), om * Rr - V, 1e-12)) return false;
      if (!yakin(hizF(0.6 * Rr, 0, om, V), om * 0.6 * Rr, 1e-12)) return false;
      const ta = F.tersAkis(mu, Rr);          // dairenin içi < 0, dışı > 0
      const ic = hizF(ta.merkezR, ta.psi, om, V), dis = hizF(ta.merkezR * 2 + 0.05, ta.psi, om, V);
      return ic < 0 && dis > 0 && yakin(hizF(2 * ta.yaricap, ta.psi, om, V), 0, 1e-9);
    };
    check(palaHiziTutar(F.bagilHiz), 'akış: ilerleyen/geri çekilen pala V_uç ± V∞, ters akış dairesi çapı μR');
    /* 6) θ(ψ) harmonik biçim + kitin döndürdüğü pala hatvesi aynı eğri (çevrimselKit faz çevrimi) */
    const harmonikTutar = (hF) => {
      for (const [t0, c, s] of [[8, 2, -5], [4, -3, 6], [12, 0, 0]]) {
        for (let k = 0; k < 16; k++) {
          const psi = k * Math.PI / 8;
          if (!yakin(hF(t0, c, s, psi), t0 + c * Math.cos(psi) + s * Math.sin(psi), 1e-12)) return false;
        }
        if (!yakin(hF(t0, c, s, 0) + hF(t0, c, s, Math.PI), 2 * t0, 1e-12)) return false;
      }
      return true;
    };
    check(harmonikTutar(F.hatve), 'kumanda: θ(ψ) = θ₀ + θ₁c cos ψ + θ₁s sin ψ (harmonik biçim, karşı azimut simetrisi)');
    const kitTutar = (hF) => {
      const bas = K.blokKur('rotor-basligi', { M });
      for (const [t0, c, s] of [[8, 2, -5], [4, -3, 6]]) for (let k = 0; k < 12; k++) {
        const psi = 0.62 + k * 0.53;
        const r = K.rotorGuncelle(bas, { psi, kolektif: t0, ...F.cevrimselKit(c, s, K.LUG_FAZ) });
        for (let i = 0; i < 4; i++) if (!yakin(r.palaHatve[i], hF(t0, c, s, F.kitAzimut(psi + i * Math.PI / 2)), 1e-9)) return false;
      }
      return true;
    };
    check(kitTutar(F.hatve), 'kumanda: kitin dört palası grafikteki θ(ψ) eğrisinin üstünde (eğik tabla → hatve çubuğu → pala)');
    /* 7) yer etkisi: T_IGE/T_OGE = 1/(1 − (R/4z)²), z ≤ R/4'te tanımsız */
    check(yakin(F.yerEtkisi(Rr, Rr), 1 / (1 - 1 / 16), 1e-12) && F.yerEtkisi(Rr / 4, Rr) === null && F.yerEtkisi(50, Rr) < 1.001, 'akış: yer etkisi Cheeseman–Bennett oranı');
    /* 8) sayfalar: kit ve hesap modülüne bağlı, beş sahne */
    const oku = (p) => readFileSync(resolve(root, p), 'utf8');
    check(/rotorGuncelle\(/.test(oku('presets/rotorcraft_anatomy/app.mjs')) && /cevrimselKit\(/.test(oku('presets/rotorcraft_anatomy/app.mjs')), 'anatomy: kit rig\'ini rotorGuncelle + cevrimselKit ile sürer');
    check(/akisAlani\(/.test(oku('presets/rotorcraft_dynamics/app.mjs')) && /bagilHiz\(/.test(oku('presets/rotorcraft_dynamics/app.mjs')), 'dynamics: akış izleri akisAlani, disk rengi bagilHiz\'dan');
    {
      const sa = oku('presets/rotorcraft_scenes/app.mjs');
      const idler = [...sa.matchAll(/\{ id: '([a-z]+)', ad: '[^']+', kas:/g)].map(x => x[1]);
      check(idler.join(',') === 'kaldirma,cevrimsel,tork,otorotasyon,tiltrotor', `scenes: beş sahne sırayla (${idler.join(',')})`);
      check(/q\.get\('sahne'\)/.test(sa), 'scenes: ?sahne= seçimi');
    }
    check((oku('presets/rotorcraft_anatomy/index.html').match(/class="[^"]*\bbirincil\b/g) || []).length === 1
      && (oku('presets/rotorcraft_dynamics/index.html').match(/class="[^"]*\bbirincil\b/g) || []).length === 1
      && (oku('presets/rotorcraft_scenes/index.html').match(/class="[^"]*\bbirincil\b/g) || []).length === 1, 'sayfalar: her birinde tek birincil eylem');
    check(!/CylinderGeometry|ConeGeometry|LatheGeometry/.test(oku('presets/rotorcraft_scenes/tiltrotor.mjs') + oku('presets/rotorcraft_blocks/heli-studyo.mjs')), 'tiltrotor + stüdyo: çıplak silindir/koni/torna kurucusu yok');
    /* tiltrotor bloğu dolu ve nacelle ekseni açıyla döner */
    {
      const T = (await al('presets/rotorcraft_scenes/tiltrotor.mjs')).tiltrotorKur(M);
      const d = blokDolu(T);
      T.userData.guncelle({ nacelleDeg: 90 }); T.updateMatrixWorld(true);
      const nac = T.children.find(c => c.isGroup && c.children.length > 3);
      const eksen = () => new THREE.Vector3(1, 0, 0).applyQuaternion(nac.getWorldQuaternion(new THREE.Quaternion()));
      const yukari = eksen().z;
      T.userData.guncelle({ nacelleDeg: 0 }); T.updateMatrixWorld(true);
      const ileri = eksen().x;
      check(d.ok && yukari > 0.999 && ileri > 0.999, `tiltrotor: dolu (${d.mesh} mesh, ${d.tri} üçgen), nacelle 90° → itki yukarı, 0° → ileri`);
    }

    /* ── ters testler: bilerek bozulmuş fizik YAKALANMALI ── */
    check(!glauertTutar((vh, V) => (V > 0 ? vh * vh / Math.max(V, 1e-9) : vh)), 'ters test: v_i = v_h²/V (yüksek hız yaklaşımı her V\'de) Glauert özdeşliğini bozar');
    check(!momentumTutar((m, R0) => Math.sqrt(m * G / (RHO * Math.PI * R0 * R0))), 'ters test: 2ρ yerine ρ ile v_h reddedilir');
    check(!akisYonuTutar((mod, o) => { const r = F.rejim(mod, o); return mod === 'otorotasyon' ? { ...r, Vd: 0, netAkis: -r.vi } : r; }), 'ters test: otorotasyonu iniş hızsız (hover gibi) kurmak akış yönü denetimine takılır');
    check(!palaHiziTutar((r, psi, om, V) => om * r + V * Math.cos(psi)), 'ters test: V∞ cos ψ (faz hatası) ilerleyen pala denetimine takılır');
    check(!harmonikTutar((t0, c, s, psi) => t0 + c * Math.sin(psi) + s * Math.cos(psi)), 'ters test: cos/sin katsayıları yer değiştirmiş θ(ψ) reddedilir');
    check(!alanTutar(({ vi, R: R0 }) => (p) => [0, 0, -vi * (1 + Math.sign(-p[2]))]), 'ters test: uzak izde 2 v_i yerine basamak alan (diskte 2 v_i) reddedilir');
  }
  M.dispose();
}

if (failures.length) {
  console.error(`Rotorcraft doğrulaması: ${passed} geçti, ${failures.length} başarısız.`);
  for (const failure of failures) console.error(`  ✗ ${failure}`);
  process.exitCode = 1;
} else {
  console.log(`Rotorcraft doğrulaması: ${passed} denetimin tümü geçti.`);
}
