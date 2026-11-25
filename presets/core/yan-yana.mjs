/* yan-yana.mjs — HER PARÇA KENDİ HÜCRESİNDE: patlatmanın çakışmasız eşi.
 *
 * Kendi patlatmasını yazan sayfalarda (otomotiv söküm, astronot, uydu
 * entegrasyonu, demiryolu, endüstriyel ray, uçak blokları) parçalar elle
 * verilmiş vektörlerle açılır. 2026-10 ölçümü (scripts/olc-patlatma.mjs,
 * tam patlatma): binek araçta 35 parçanın 27'si %25'ten fazla örtülü,
 * astronotta 17'nin 12'si, demiryolu ekspres kabinde 36'nın 24'ü. Tek bakış
 * açısından 3B patlatma parçaları birbirinin önünden çekemez.
 *
 * Bu modül core/assembly.mjs'teki "lineup" kipinin (exploded_view'da ölçüldü:
 * örtülme ≤ %10, etiket çakışması 0) SAHNE NESNELERİ üzerinde çalışan eşidir:
 * her parça grubunun dünya kutusu kameranın sağ/yukarı düzlemine izdüşürülür,
 * raflara montaj sırasıyla (verilen sıra) dizilir; hücreler ayrık olduğu için
 * ortografik izdüşümde örtülme inşa gereği sıfırdır, perspektif için hücre
 * boşluğuna derinliğin bir payı eklenir. Ölçek değişmez.
 *
 *   const plan = yanYanaPlan(THREE, parcalar, kamera, { oran: w / h });
 *   yanYanaUygula(plan, k);      // k: 0 = yerinde, 1 = pano
 *   plan.kutu                     // panonun dünya kutusu (kamera çerçevelemesi için)
 * parcalar: Object3D[] — her biri bir parçanın KÖK grubu, ÇAĞRI ANINDA EV
 * pozunda (patlatma 0) olmalı.
 */

/* İÇ İÇE PARÇALAR: bir parça başka bir parçanın grubunun içinde olabilir (kapı modülü
   gövdenin altında). Kutu yalnız parçanın KENDİ ağlarından ölçülür (alt parçaların
   ağları hariç), konum da dünya hedefinden ebeveyn önce olacak sırayla yazılır;
   yoksa çocuk hem ebeveynle hem kendi kaymasıyla iki kez kayar. */
function kendiKutusu(THREE, o, parcaKumesi) {
  const b = new THREE.Box3(), gecici = new THREE.Box3();
  const gez = (x) => {
    if (x !== o && parcaKumesi.has(x)) return;
    if (x.isMesh && x.geometry && x.visible !== false) {
      if (!x.geometry.boundingBox) x.geometry.computeBoundingBox();
      gecici.copy(x.geometry.boundingBox).applyMatrix4(x.matrixWorld); b.union(gecici);
    }
    for (const c of x.children) gez(c);
  };
  gez(o);
  return b;
}
const derinlik = (o) => { let d = 0; for (let a = o.parent; a; a = a.parent) d++; return d; };

export function yanYanaPlan(THREE, parcalar, kamera, { oran = 1.6, bosOran = 0.22, yukari = null, zemin = null } = {}) {
  const parcaKumesi = new Set(parcalar);
  kamera.updateMatrixWorld();
  const q = kamera.getWorldQuaternion(new THREE.Quaternion());
  const r = new THREE.Vector3(1, 0, 0).applyQuaternion(q);
  const u = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
  const f = new THREE.Vector3(0, 0, -1).applyQuaternion(q);
  const ogeler = [];
  const birlesik = new THREE.Box3();
  for (const o of parcalar) {
    o.updateWorldMatrix(true, true);
    const b = kendiKutusu(THREE, o, parcaKumesi);
    if (b.isEmpty()) continue;
    birlesik.union(b);
    const c = b.getCenter(new THREE.Vector3());
    const h = b.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    const yay = (d) => 2 * (Math.abs(d.x) * h.x + Math.abs(d.y) * h.y + Math.abs(d.z) * h.z);
    ogeler.push({ o, c, w: yay(r), hh: yay(u), dp: yay(f), ev: o.position.clone(), evDunya: o.getWorldPosition(new THREE.Vector3()) });
  }
  if (!ogeler.length) return { ogeler, kutu: birlesik };
  const merkez = birlesik.getCenter(new THREE.Vector3());
  const olcek = ogeler.map((x) => Math.max(x.w, x.hh)).sort((a, b) => a - b)[Math.floor(ogeler.length / 2)];
  const bos = olcek * bosOran;
  const pay = (x) => bos + 0.18 * x.dp;
  const alan = ogeler.reduce((a, x) => a + (x.w + pay(x)) * (x.hh + pay(x)), 0);
  const L = Math.max(Math.sqrt(alan * oran), ...ogeler.map((x) => x.w + pay(x)));
  const satirlar = []; let s = { ogeler: [], en: 0, boy: 0 };
  for (const x of ogeler) {
    const gen = x.w + pay(x);
    if (s.ogeler.length && s.en + gen > L) { satirlar.push(s); s = { ogeler: [], en: 0, boy: 0 }; }
    x.px = s.en + gen / 2; s.en += gen; s.boy = Math.max(s.boy, x.hh + pay(x)); s.ogeler.push(x);
  }
  satirlar.push(s);
  const toplam = satirlar.reduce((a, t) => a + t.boy, 0);
  let y = toplam / 2;
  const kutu = new THREE.Box3();
  for (const t of satirlar) {
    const ym = y - t.boy / 2;
    for (const x of t.ogeler) {
      const hedef = merkez.clone().addScaledVector(r, x.px - t.en / 2).addScaledVector(u, ym);
      x.dunyaFark = hedef.clone().sub(x.c);                    // dünya çerçevesinde kutu merkezi kayması
      const hb = new THREE.Vector3(x.w / 2, x.hh / 2, x.dp / 2);
      kutu.expandByPoint(hedef.clone().addScaledVector(r, hb.x).addScaledVector(u, hb.y));
      kutu.expandByPoint(hedef.clone().addScaledVector(r, -hb.x).addScaledVector(u, -hb.y));
    }
    y -= t.boy;
  }
  /* zemin: pano zeminin içine girmesin — dünya yukarısı boyunca en alt nokta zemin + boşluk */
  if (yukari && zemin != null) {
    const up = new THREE.Vector3(...yukari).normalize();
    let enAlt = Infinity;
    for (const x of ogeler) { const hedef = x.c.clone().add(x.dunyaFark); const yari = 0.5 * (Math.abs(up.x) * 0 + 1) * Math.max(x.hh, x.dp); enAlt = Math.min(enAlt, hedef.dot(up) - yari); }
    const kalk = zemin + bos - enAlt;
    if (kalk > 0) { for (const x of ogeler) x.dunyaFark.addScaledVector(up, kalk); kutu.translate(up.clone().multiplyScalar(kalk)); }
  }
  ogeler.sort((a, b) => derinlik(a.o) - derinlik(b.o));
  return { ogeler, kutu, sag: r, yukari: u, gecici: new THREE.Vector3() };
}

/** k ∈ [0,1]: 0 ev pozu, 1 pano. Ara değerlerde doğrusal (yumuşatmayı çağıran yapar). */
export function yanYanaUygula(plan, k) {
  const v = plan.gecici;
  for (const x of plan.ogeler) {
    if (k <= 0) { x.o.position.copy(x.ev); continue; }
    v.copy(x.evDunya).addScaledVector(x.dunyaFark, k);
    if (x.o.parent) { x.o.parent.updateWorldMatrix(true, false); x.o.parent.worldToLocal(v); }
    x.o.position.copy(v);
  }
}

/** Panoyu kameraya sığdır: sınır küresi / sin(fov/2), dar eksenden. Kamera yönü korunur. */
export function yanYanaKadraj(THREE, plan, kamera, hedefVektor, { pay = 0.92 } = {}) {
  const c = plan.kutu.getCenter(new THREE.Vector3());
  const r = plan.kutu.getSize(new THREE.Vector3()).length() / 2;
  const fy = kamera.fov * Math.PI / 180, fx = 2 * Math.atan(Math.tan(fy / 2) * kamera.aspect);
  const d = r / Math.sin(Math.min(fy, fx) / 2) * pay;
  const yon = kamera.position.clone().sub(hedefVektor).normalize();
  hedefVektor.copy(c);
  kamera.position.copy(c).addScaledVector(yon, d);
  kamera.near = Math.max(0.01, d / 200); kamera.far = Math.max(kamera.far, d * 4); kamera.updateProjectionMatrix();
}
