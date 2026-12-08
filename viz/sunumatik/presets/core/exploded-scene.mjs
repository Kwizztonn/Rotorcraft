/* exploded-scene.mjs — HERHANGİ BİR three nesnesinden montaj grafiği türetir.
 * docs/exploded-view-plan.md §9.
 *
 * Moved here from presets/exploded_view/adapters/scene.mjs so that the
 * one-call kit (core/exploded-kit.mjs) can derive an assembly from any
 * object without a core module importing from a showcase folder. The old
 * path re-exports this file; nothing that imported it changes.
 *
 * Katalog adaptörü (catalog.mjs) beyan edilmiş bir cisim içindir: parça
 * listesi, kütleler ve arayüzler zaten yazılıdır. Ama elimizdeki
 * cisimlerin çoğu beyan edilmemiştir — craft_blocks araçları, bir
 * mekanizma, dışarıdan gelen bir glTF. Bu adaptör onları da patlatılabilir
 * yapar ve BUNU YAPARKEN NE UYDURDUĞUNU SÖYLER.
 *
 * Türetme kuralları:
 *   • Parça = sahne grafiğinde ADI olan düğüm (Group ya da Mesh). Ad yoksa
 *     düğüm kendi ebeveyninin bir parçasıdır, ayrı parça değildir.
 *   • Ebeveyn = en yakın parça-atası. Böylece montaj ağacı sahne
 *     hiyerarşisinden gelir, uydurulmaz.
 *   • Konum = düğümün sınır kutusunun KÖK uzayındaki merkezi. Grup
 *     orijinleri çoğu zaman gövdenin merkezinde değildir; patlatma yönü
 *     merkezden çıkar, orijinden değil.
 *   • Kütle = beyan edilmemişse sınır hacmiyle orantılı TAHMİN. Tahmin
 *     `tahmini: true` ile damgalanır ve bütçe onu ayrı toplar; hiçbir yerde
 *     ölçülmüş kütle gibi gösterilmez.
 *   • Arayüz = addan çıkarılan sınıf (yoksa 'civata'), yalnızca bir
 *     VARSAYIMDIR; `arayuzTahmini: true` taşır.
 */

/* Addan arayüz sınıfı tahmini. Eşleşme yoksa cıvata varsayılır: en
   yaygın ve en zararsız varsayım odur (sökülebilir, yön vermez). */
const AD_ARAYUZ = [
  [/(kilit|latch|lock|clamp|kelepce)/i, 'kelepce'],
  [/(mentese|hinge|kapak|hatch|door)/i, 'mentese'],
  [/(conta|seal|port|dock|basinc)/i, 'basincli'],
  [/(kablo|cable|harness|konnektor|connector|wire)/i, 'elektrik'],
  [/(boru|pipe|hat|line|valf|valve|akiskan|fluid|feed)/i, 'akiskan'],
  [/(ayirma|separat|stage|pyro|bolt.?cut)/i, 'ayirma'],
  [/(ray|rail|slide|kizak)/i, 'kizak'],
  [/(kaynak|weld|bond|yapistir)/i, 'kaynak'],
];

/* Kütle sınıfı → görünür hacim başına eşdeğer yoğunluk (kg/m³).
   Uzay yapıları büyük ölçüde BOŞTUR: bir tankın sınır hacmi ile kütlesi
   arasındaki oran suyun yoğunluğu değil, onda biri mertebesindedir. Bu
   sayılar bir ölçüm değil, büyüklük mertebesi ayarıdır — tahminin
   tahmin olduğu bu yüzden ilan edilir. */
export const EFEKTIF_YOGUNLUK = Object.freeze({
  hafif: 45,       // panel, anten, ısıl örtü — neredeyse yüzey
  yapi: 160,       // gövde kabuğu, çerçeve, şasi
  yogun: 420,      // motor, batarya, tekerlek göbeği, reaktör
  varsayilan: 160,
});

const YOGUN_AD = /(motor|engine|nozul|nozzle|batarya|battery|reaktor|reactor|gobek|hub|tekerlek|wheel|pompa|pump|turbo)/i;
const HAFIF_AD = /(panel|anten|antenna|dish|canak|radyator|radiator|kanat|wing|bayrak|flag|mli|ortu|blanket|film)/i;

function yogunlukSinifi(ad) {
  if (YOGUN_AD.test(ad)) return 'yogun';
  if (HAFIF_AD.test(ad)) return 'hafif';
  return 'yapi';
}

function arayuzTahmin(ad) {
  for (const [re, sinif] of AD_ARAYUZ) if (re.test(ad)) return sinif;
  return 'civata';
}

/* craft_blocks düğüm adları İngilizce ve kısadır (`RockerL`, `HgaAz`):
   API adı olarak doğru, etiket olarak okunmaz. Karşılığı olmayan ad
   OLDUĞU GİBİ kalır — uydurma bir çeviri, yanlış bir etiketten daha
   kötüdür çünkü yanlış olduğu anlaşılmaz. */
export const CRAFT_ADLARI = Object.freeze({
  rover: 'Rover body', chassis: 'Chassis', body: 'Body', deck: 'Deck',
  rockerL: 'Rocker arm, left', rockerR: 'Rocker arm, right',
  bogieL: 'Bogie, left', bogieR: 'Bogie, right', differential: 'Differential bar',
  steerFL: 'Steering, front left', steerFR: 'Steering, front right',
  steerRL: 'Steering, rear left', steerRR: 'Steering, rear right',
  armJ1: 'Arm joint 1 (shoulder)', armJ2: 'Arm joint 2 (elbow)', armJ3: 'Arm joint 3 (wrist)',
  mastPan: 'Mast pan axis', mastTilt: 'Mast tilt axis', mast: 'Camera mast',
  hgaAz: 'High-gain antenna, azimuth', hgaEl: 'High-gain antenna, elevation',
  panelL: 'Solar wing, left', panelR: 'Solar wing, right', panel: 'Solar wing',
  gimbal: 'Gimbal', nozzle: 'Nozzle', engine: 'Engine', tank: 'Tank',
  stage1: 'First stage', stage2: 'Second stage', interstage: 'Interstage',
  fairing: 'Payload fairing', booster: 'Booster', boosterL: 'Booster, left',
  boosterR: 'Booster, right', leg: 'Landing leg', legs: 'Landing legs',
  dish: 'Dish antenna', radiator: 'Radiator', wheel: 'Wheel', hub: 'Hub',
});

/** Ad → görünür etiket: 'craft:rover' → 'rover', 'sol-on-tekerlek' → 'Sol ön tekerlek'. */
function etiketle(ad) {
  const ham = String(ad).replace(/^craft:/, '');
  const bilinen = CRAFT_ADLARI[ham] || CRAFT_ADLARI[ham.replace(/#\d+$/, '')];
  if (bilinen) return bilinen;
  /* camelCase'i de ayır: 'mastTilt' → 'mast Tilt' → 'Mast tilt'. */
  const s = ham.replace(/[-_]+/g, ' ').replace(/([a-z\d])([A-Z])/g, '$1 $2').trim();
  return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
}

/**
 * Sahne nesnesinden montaj beyanı üretir.
 *
 * @param THREE  three ad alanı (Box3/Vector3 için)
 * @param root   kök Object3D
 * @param opts.maxDepth   kaç kat aşağı inilecek (varsayılan 3). Derinlik
 *                        arttıkça parça sayısı patlar ve etiket okunmaz
 *                        olur; üç kat çoğu araç için doğru ayrıntıdır.
 * @param opts.minOran    kökün en büyük boyutuna göre en küçük parça oranı;
 *                        bunun altındaki düğümler ebeveynine katılır.
 * @param opts.massKg     bilinen TOPLAM kütle. Verilirse tahminler bu
 *                        toplama ÖLÇEKLENİR; verilmezse ham tahmin kalır.
 * @param opts.group      düğüm → grup adı işlevi (öbekleme için)
 * @returns { parts, nodes, tahmin }  — parts doğrudan createAssembly'ye,
 *          nodes doğrudan createExplodedView'e verilir.
 */
export function assemblyFromScene(THREE, root, {
  maxDepth = 3, minOran = 0.035, massKg = null, group = null, adAyikla = null,
} = {}) {
  root.updateMatrixWorld(true);
  /* Every box is measured in the ROOT'S OWN frame. Positions already were
     (they go through the inverse root matrix) but sizes came straight from
     world-space Box3s, so a root sitting under a scaled group got its
     positions in one unit and its sizes in another - and the explosion
     solver compares the two. */
  const tersKok = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const kokKutu = new THREE.Box3().setFromObject(root).applyMatrix4(tersKok);
  const kokBoyut = kokKutu.getSize(new THREE.Vector3());
  const gabari = Math.max(kokBoyut.x, kokBoyut.y, kokBoyut.z) || 1;
  const esik = gabari * minOran;

  const kutu = new THREE.Box3(), merkez = new THREE.Vector3(), boyut = new THREE.Vector3();

  /* 1) Aday düğümler: adı olan ve yeterince büyük olanlar. */
  const adaylar = [];
  const gez = (o, derinlik, ebeveynId) => {
    let benimId = ebeveynId;
    const ad = adAyikla ? adAyikla(o) : o.name;
    if (ad && derinlik > 0 && derinlik <= maxDepth) {
      kutu.setFromObject(o);
      if (kutu.isEmpty()) return;
      kutu.applyMatrix4(tersKok);
      kutu.getSize(boyut);
      if (Math.max(boyut.x, boyut.y, boyut.z) >= esik) {
        kutu.getCenter(merkez);
        benimId = ad;
        adaylar.push({ o, id: ad, parent: ebeveynId, derinlik,
          pos: [merkez.x, merkez.y, merkez.z], size: [boyut.x, boyut.y, boyut.z] });
      }
    }
    for (const c of o.children) gez(c, derinlik + 1, benimId);
  };
  for (const c of root.children) gez(c, 1, null);

  /* 1b) Each part's OWN box: its geometry without the subtrees of the
        parts nested under it. A rig pivot's full box contains everything
        it carries - the steering bracket's box IS the wheel's box - so the
        wheel looked concentric with the bracket, was classified "nested"
        and left on a fan direction instead of straight out of its hub.
        A pure pivot with no geometry of its own keeps its full box. */
  const mb = new THREE.Box3();
  const kendiKutu = (a, adayNesne) => {
    const oz = new THREE.Box3();
    const gez2 = (o) => {
      if (o !== a.o && adayNesne.has(o)) return;
      if (o.isMesh && o.geometry) {
        /* An InstancedMesh's geometry box is ONE unplaced instance (a
           1.46 m spoke template on a 0.4 m wheel); its own box covers the
           instances. */
        if (o.isInstancedMesh) { if (!o.boundingBox) o.computeBoundingBox(); mb.copy(o.boundingBox); }
        else { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); mb.copy(o.geometry.boundingBox); }
        mb.applyMatrix4(o.matrixWorld).applyMatrix4(tersKok);
        oz.union(mb);
      }
      for (const c of o.children) gez2(c);
    };
    gez2(a.o);
    return oz;
  };
  /* A pivot with no geometry of its own is not a part: exploding it moves
     nothing you can see, and its full box (everything it carries) made the
     part under it look concentric with it. It is dropped; what hangs from
     it attaches to the next part up. */
  {
    const hepsi = new Set(adaylar.map(a => a.o));
    for (let i = adaylar.length - 1; i >= 0; i--) {
      const oz = kendiKutu(adaylar[i], hepsi);
      if (oz.isEmpty() && adaylar.length > 1) adaylar.splice(i, 1);
    }
  }
  const adayNesne = new Set(adaylar.map(a => a.o));
  for (const a of adaylar) {
    const oz = kendiKutu(a, adayNesne);
    if (oz.isEmpty()) continue;
    oz.getSize(boyut);
    if (Math.max(boyut.x, boyut.y, boyut.z) < esik * 0.25) continue;
    oz.getCenter(merkez);
    a.pos = [merkez.x, merkez.y, merkez.z];
    a.size = [boyut.x, boyut.y, boyut.z];
    a.kendiKutusu = true;
  }

  /* 2) Aynı ad birden çok kez geçebilir (dizi elemanları). Ada sıra eki
        verilir; kimlik benzersiz olmak ZORUNDA, yoksa montaj grafiği iki
        farklı gövdeyi tek parça sanar. */
  const sayac = new Map();
  for (const a of adaylar) {
    const n = (sayac.get(a.id) || 0) + 1;
    sayac.set(a.id, n);
    a.benzersiz = n === 1 ? a.id : `${a.id}#${n}`;
  }
  const idHarita = new Map(adaylar.map(a => [a.o, a.benzersiz]));

  /* 3) Ebeveyn kimliğini benzersiz kimliğe çevir (en yakın aday-ata). */
  for (const a of adaylar) {
    let p = a.o.parent;
    a.parentId = null;
    while (p && p !== root) {
      if (idHarita.has(p)) { a.parentId = idHarita.get(p); break; }
      p = p.parent;
    }
  }

  /* 4) Kütle tahmini: sınır hacmi × efektif yoğunluk. */
  let hamToplam = 0;
  for (const a of adaylar) {
    const hacim = a.size[0] * a.size[1] * a.size[2];
    const sinif = yogunlukSinifi(a.id);
    /* İç içe parçaların hacmi iki kez sayılmasın: ebeveynin hacminden
       çocuklarınki düşülür. Düşülmezse toplam kütle katlanır. */
    a.__hacim = hacim;
    a.__sinif = sinif;
  }
  for (const a of adaylar) {
    let cocukHacim = 0;
    /* An own box already excludes the parts mounted on it. */
    if (!a.kendiKutusu) for (const b of adaylar) if (b.parentId === a.benzersiz) cocukHacim += b.__hacim;
    a.__netHacim = Math.max(a.__hacim - cocukHacim, a.__hacim * 0.08);
    hamToplam += a.__netHacim * EFEKTIF_YOGUNLUK[a.__sinif];
  }
  const olcek = massKg && hamToplam > 0 ? massKg / hamToplam : 1;

  const parts = adaylar.map(a => ({
    id: a.benzersiz,
    ad: etiketle(a.id),
    parent: a.parentId,
    pos: a.pos,
    size: a.size,
    massKg: Number((a.__netHacim * EFEKTIF_YOGUNLUK[a.__sinif] * olcek).toFixed(3)),
    iface: arayuzTahmin(a.id),
    group: group ? group(a.o, a.benzersiz) : a.__sinif,
    step: a.derinlik,
    /* Damga: bu satırdaki kütle ve arayüz ÖLÇÜLMEDİ, türetildi. */
    tahmini: true,
    arayuzTahmini: true,
    why: `Derived from the scene graph at depth ${a.derinlik}. Mass is ESTIMATED from a bounding `
      + `volume of ${a.__netHacim.toExponential(2)} m³ at ${EFEKTIF_YOGUNLUK[a.__sinif]} kg/m³ `
      + `(${a.__sinif} class); it is not a measured value.`,
  }));

  /* Montaj grafiği TEK KÖKLÜDÜR ve bu keyfi değil: patlatma yönü
     ebeveyne göre türetilir, kök de yerinde durur. Sahne grafiğinde ise
     kökün altında genelde birden çok adlı düğüm bulunur (gezginde
     `rockerL`, `rockerR`, gövde… hepsi köksüz kalıyordu ve
     createAssembly "ikinci kök" diye atıyordu).

     Çözüm bir istisna değil, bir BEYAN: cismin bütününü temsil eden
     sentetik bir kök eklenir. Kütlesi sıfırdır çünkü kendisi bir parça
     değil, parçaların ortak çerçevesidir. */
  const koksuz = parts.filter(p => p.parent === null);
  if (koksuz.length !== 1) {
    kokKutu.getCenter(merkez);
    /* The geometry the root carries that belongs to no named part - the
       rover's chassis box, the orbiter's bus - is a real body, and the
       explosion has to clear it. Without its own box the synthetic root
       was an empty frame and parts could land inside the chassis. */
    const kokKendi = kendiKutu({ o: root }, new Set(adaylar.map(a => a.o)));
    const govdeVar = !kokKendi.isEmpty();
    const kokMerkez = govdeVar ? kokKendi.getCenter(new THREE.Vector3()) : merkez.clone();
    const kokOlcu = govdeVar ? kokKendi.getSize(new THREE.Vector3()) : kokBoyut;
    const kokId = root.name || 'govde';
    const sentetik = {
      id: kokId,
      ad: etiketle(kokId),
      parent: null,
      pos: [kokMerkez.x, kokMerkez.y, kokMerkez.z],
      size: [kokOlcu.x, kokOlcu.y, kokOlcu.z],
      govde: govdeVar,
      massKg: 0,
      iface: 'civata',
      group: 'cerceve',
      step: 0,
      tahmini: true,
      arayuzTahmini: true,
      sentetik: true,
      why: `The scene graph had ${koksuz.length} rootless nodes. An assembly graph has to be `
        + 'single-rooted, so this frame was GENERATED to stand for the body as a whole. '
        + 'It is not a part, which is why its mass is zero.',
    };
    for (const p of koksuz) p.parent = kokId;
    parts.unshift(sentetik);
  }

  const nodes = new Map(adaylar.map(a => [a.benzersiz, a.o]));
  for (const a of adaylar) a.o.userData.partId = a.benzersiz;
  /* Sentetik kökün düğümü cismin kendisidir: görünür kalır ama patlatma
     onu yerinde tutar. */
  if (!nodes.has(parts[0].id) && parts[0].sentetik) nodes.set(parts[0].id, root);

  return {
    parts, nodes,
    tahmin: {
      kutleTahmini: true,
      arayuzTahmini: true,
      toplamKg: Number(parts.reduce((s, p) => s + p.massKg, 0).toFixed(2)),
      olceklendi: Boolean(massKg),
      gabari,
      not: massKg
        ? `A total of ${massKg} kg was declared; part masses were scaled to that total (factor ${olcek.toFixed(4)}).`
        : 'No mass was declared anywhere: every mass here is estimated from bounding volume, so the absolute values are NOT meaningful - only their rough proportions are.',
    },
  };
}

/**
 * craft_blocks araçları için ince sarmalayıcı: rig eklemlerini adım
 * numarasına çevirir, böylece "sırayla montaj" oynatımı eklem ağacını
 * izler.
 */
export function assemblyFromCraft(THREE, root, opts = {}) {
  const sonuc = assemblyFromScene(THREE, root, opts);
  const rig = root.userData?.rig;
  if (!rig || !rig.joints) return sonuc;
  const eklemAdlari = new Set(Object.values(rig.joints).map(j => j.node));
  for (const p of sonuc.parts) {
    const ham = p.id.split('#')[0];
    if (eklemAdlari.has(ham)) {
      p.group = 'hareketli';
      /* Eklemli parça en sonda takılır: hareketli bir bağlantı, sabit
         yapının üstüne oturur. */
      p.step = (p.step ?? 1) + 1;
    }
  }
  sonuc.tahmin.eklemSayisi = eklemAdlari.size;
  return sonuc;
}
