/* 3B İŞARETÇİ — core/isaretci.mjs kurallarının three.js karşılığı.
 *
 * Neden: THREE.ArrowHelper gövdeyi 1 piksellik çizgiyle çizer (WebGL çizgi
 * kalınlığı yok sayılır); ok her yakınlaştırmada cılız, her uzaklaştırmada
 * yalnız bir koni gibi görünür. Elle kurulan silindir+koni okları da her
 * dosyada başka oranla yazılmıştı. Burada tek biçim:
 *
 *   const ok = ok3B({ renk: 0xd9b877, yaricap: .03, basBoy: .28, basYaricap: .11 });
 *   sahne.add(ok.grup);
 *   ok.yerlestir(kuyruk, uc);       // THREE.Vector3; sıfır/NaN → gizlenir, false döner
 *   ok.opaklik(.5);
 *
 * Kurallar (2B çekirdekle aynı):
 *  - baş boyu = basBoy, ama okun en çok %40'ı; baş küçülürken eni aynı oranla küçülür
 *  - gövde, başın taban diskinde biter: kapalı koni tabanı birleşimi örter; saydam
 *    okta gövde ile baş üst üste binip iki kez boyanmaz
 *  - gövde yarıçapı, baş yarıçapının en çok yarısı (baş gövdeden her zaman ayırt edilir)
 *  - sıfır ya da sonlu olmayan uzunluk: ok gizlenir
 *  - geometriler birim boyutta bir kez kurulur, yerleştirme yalnız ölçek/konum/dönüş
 *    değiştirir (her karede çağrılabilir, çöp üretmez)
 *  - eksen sözleşmesi: geometri core/geometry-axis.mjs yardımcılarından (+Z yönlü)    */
import * as THREE from 'three';
import { cylZ, coneZ } from './geometry-axis.mjs';

const _z = new THREE.Vector3(0, 0, 1);
const _yon = new THREE.Vector3();

export function ok3B({ renk = 0xffffff, opaklik = 1, yaricap = .03, basBoy = .3, basYaricap = .12,
  segment = 16, malzeme = null, katmanUstte = false } = {}) {
  const mat = malzeme || new THREE.MeshBasicMaterial({ color: renk, transparent: opaklik < 1, opacity: opaklik, depthWrite: opaklik >= 1 });
  mat.toneMapped = false;
  const govde = cylZ(1, 1, 1, segment, mat);          // birim: yarıçap 1, boy 1, merkezde
  const bas = coneZ(1, 1, segment, mat);              // tepe +Z'de, merkezde
  const grup = new THREE.Group();
  grup.add(govde, bas);
  if (katmanUstte) { govde.renderOrder = bas.renderOrder = 10; mat.depthTest = false; }
  const gYaricap = Math.min(yaricap, basYaricap * .5);
  let gecerli = false, alfa = opaklik;

  function yerlestir(kuyruk, uc) {
    _yon.subVectors(uc, kuyruk);
    const L = _yon.length();
    if (!(L > 1e-9) || !Number.isFinite(L)) { gecerli = grup.visible = false; return false; }
    _yon.divideScalar(L);
    const h = Math.min(basBoy, L * .4), k = h / basBoy;
    const r = basYaricap * k;
    const gSon = L - h;                               // gövde, başın taban diskinde biter (saydamken üst üste binme yok)
    gecerli = true; grup.visible = alfa > .003;
    grup.position.copy(kuyruk);
    grup.quaternion.setFromUnitVectors(_z, _yon);
    govde.scale.set(Math.min(gYaricap, r * .5), Math.min(gYaricap, r * .5), gSon);
    govde.position.set(0, 0, gSon / 2);
    bas.scale.set(r, r, h);
    bas.position.set(0, 0, L - h / 2);
    return true;
  }
  return {
    grup, govde, bas, malzeme: mat, yerlestir,
    opaklik(a) { alfa = a; mat.opacity = a; mat.transparent = a < 1; mat.depthWrite = a >= 1 && !katmanUstte; grup.visible = gecerli && a > .003; },
    dispose() { govde.geometry.dispose(); bas.geometry.dispose(); if (!malzeme) mat.dispose(); },
  };
}

/** Yön oku: köken + birim yön + boy (ArrowHelper(d, p, L) imzasının karşılığı). */
export function yonOku3B(yon, koken, boy, secenek = {}) {
  const ok = ok3B(secenek);
  const uc = new THREE.Vector3().copy(yon).normalize().multiplyScalar(boy).add(koken);
  ok.yerlestir(koken, uc);
  return ok;
}
