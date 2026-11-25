/* Team 3 offshore rotorcraft, built with the sunumatik helicopter kit (rotorcraft_blocks/heli-parcalar.mjs).
 *
 * The kit models a light twin (A109 / Bell 429 class, 11.45 m fuselage). Team 3 is the same layout one size up,
 * so the whole aircraft is scaled uniformly by S = 17.60 / 11.45 and the rotor values are passed in kit units
 * (metres / S) so that, after scaling, they match the Team 3 Rev2 baseline:
 *   main rotor Ø16.40 m, 6 blades, c = 0.49 m, twist −14°/R, 248 rpm; tail rotor Ø3.30 m, 4 blades;
 *   tail hub 10.2 m behind the mast (kit 6.62 m × S). Skids are replaced by wheeled gear
 *   (nose 4.90 m ahead of the mast, mains 1.30 m behind, track 3.70 m).
 * URL: ?view=iso|side|top|front|rear  ?psi=deg  ?export=1  ?explode=1 (blocks pulled apart; screen anchors in window.__T3.anchors)
 *      ?only=kaporta-motor,mgb (show only these kit blocks, cowling open; no gear)
 */
const T3 = { fuselage: 17.60, kitFuselage: 11.45, R: 8.20, RT: 1.65, blades: 6, chord: 0.49, twist: -14, rpm: 248,
  xNose: 4.90, xMain: -1.30, track: 3.70, tyreNose: 0.62, tyreMain: 0.78 };
const S = T3.fuselage / T3.kitFuselage;
globalThis.HELI_OLCU = { anaRotorR: T3.R / S, kuyrukRotorR: T3.RT / S, palaSayisi: T3.blades, palaVeter: T3.chord / S,
  palaBurulmaDeg: T3.twist, anaRotorDevir: T3.rpm };

const q = new URLSearchParams(location.search);
if (q.get('export') === '1') document.documentElement.dataset.export = 'true';
const { THREE, studyoKur } = await import('../rotorcraft_blocks/heli-studyo.mjs');
const kit = await import('../rotorcraft_blocks/heli-parcalar.mjs');

const kap = document.getElementById('sahne');
const ST = studyoKur(kap, { fov: q.get('view') && q.get('view') !== 'iso' ? 10 : 26, pozlama: 1.05, ust: () => 24, alt: () => 24, yorunge: false });
ST.renderer.setClearColor(0xf2f4f6, 0);
ST.zemin.material.color.set(0xc9d1d8);

const M = kit.heliMalzemeleri();
const ONLY = q.get('only') ? q.get('only').split(',') : null;
const heli = kit.helikopterKur({ M, kaportaAcik: !!ONLY });
if (ONLY) for (const b of [...heli.children]) if (b.name && !ONLY.includes(b.name)) heli.remove(b);
for (const id of ['inis-takimi', 'kokpit']) { const b = heli.getObjectByName(id); if (b) b.visible = false; }
const kok = new THREE.Group(); kok.add(heli); heli.scale.setScalar(S);
ST.scene.add(kok);

/* Wheeled gear with sponsons (Team 3 layout). Heights: fuselage belly at kit z 0.55 × S. */
const belly = 0.55 * S;
const tyreMat = new THREE.MeshStandardMaterial({ color: 0x1b1d20, roughness: 0.85 });
const strutMat = new THREE.MeshStandardMaterial({ color: 0x9aa3ab, metalness: 0.8, roughness: 0.35 });
const sponMat = (M.boya || M.govde || Object.values(M).find((m) => m && m.isMaterial));
function wheel(x, y, d) {
  const g = new THREE.Group();
  const t = new THREE.Mesh(new THREE.TorusGeometry(d * 0.36, d * 0.14, 16, 32), tyreMat);
  t.rotation.x = Math.PI / 2; t.position.set(x, y, d / 2); t.castShadow = true; g.add(t);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(d * 0.24, d * 0.24, d * 0.22, 20), strutMat);
  hub.position.set(x, y, d / 2); g.add(hub);
  return g;
}
function strut(a, b, r = 0.05) {
  const v = new THREE.Vector3().subVectors(b, a), L = v.length();
  const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r, L, 12), strutMat);
  c.position.copy(a).addScaledVector(v, 0.5); c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.normalize());
  c.castShadow = true; return c;
}
if (!ONLY) {
kok.add(wheel(T3.xNose, 0, T3.tyreNose));
kok.add(strut(new THREE.Vector3(T3.xNose, 0, T3.tyreNose / 2), new THREE.Vector3(T3.xNose, 0, belly + 0.05)));
for (const s of [1, -1]) {
  const y = s * T3.track / 2;
  kok.add(wheel(T3.xMain, y, T3.tyreMain));
  const sp = new THREE.Mesh(new THREE.CapsuleGeometry(0.34, 2.6, 8, 20), sponMat);
  sp.rotation.z = Math.PI / 2; sp.scale.set(1, 1, 1.25); sp.position.set(T3.xMain + 0.25, s * (T3.track / 2 - 0.05), belly + 0.42);
  sp.castShadow = true; sp.receiveShadow = true; kok.add(sp);
  kok.add(strut(new THREE.Vector3(T3.xMain, y, T3.tyreMain / 2), new THREE.Vector3(T3.xMain, y, belly + 0.25), 0.07));
}
}

/* Rotor pose: hover collective, blades at a fixed azimuth (deterministic frame). */
const psi = THREE.MathUtils.degToRad(Number(q.get('psi') ?? 18));
kit.rotorGuncelle(heli, { psi, kolektif: 9.8, boyuna: 0, yanal: 0, kuyrukHatve: 8 });

/* Exploded layout: fixed, hand-chosen offsets (kit metres, before the S scaling) so the frame is deterministic. */
const EXPLODE = q.get('explode') === '1';
const gear = kok.children.filter((o) => o !== heli);
if (EXPLODE) {
  const OFF = { 'ana-palalar': [0, 0, 4.1], 'rotor-basligi': [0.2, 0, 2.95], 'mgb': [0.9, 0, 1.75], 'kaporta-motor': [-0.5, 0, 0.95],
    'kuyruk-konisi': [-1.7, 0, 0], 'stabilizorler': [-3.1, 0, 0.25], 'kuyruk-rotoru': [-3.1, -1.9, 0.25] };
  for (const [id, d] of Object.entries(OFF)) { const b = heli.getObjectByName(id); if (b) b.position.add(new THREE.Vector3(...d)); }
  heli.position.z += 1.5;                                   /* lift the airframe; the wheeled gear stays on the ground */
}

const YON = { iso: [1.0, -1.25, 0.62], side: [0, -1, 0.0001], top: [0.0001, 0, 1], front: [1, 0, 0.0001], rear: [-1, -0.9, 0.45] };
const yon = new THREE.Vector3(...(YON[q.get('view')] || YON.iso));
kok.updateMatrixWorld(true);
const box = new THREE.Box3().setFromObject(kok);
const pts = [];
for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) pts.push(new THREE.Vector3(x, y, z));
ST.isikYerlestir(box, 0);
ST.kadrajla(pts, yon, { pay: 1.02 });
ST.ciz();
/* Screen anchors (CSS px) of each block's bounding-box centre, for labels drawn outside the page. */
const anchors = {};
const proj = (o) => {
  const c = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3()).project(ST.camera);
  const r = ST.renderer.domElement.getBoundingClientRect();
  return [r.left + (c.x + 1) / 2 * r.width, r.top + (1 - c.y) / 2 * r.height];
};
for (const id of ['govde', 'kaporta-motor', 'mgb', 'rotor-basligi', 'ana-palalar', 'kuyruk-konisi', 'stabilizorler', 'kuyruk-rotoru']) {
  const b = heli.getObjectByName(id); if (b) anchors[id] = proj(b);
}
if (gear.length) anchors['gear'] = proj(gear[gear.length - 3] || gear[0]);
window.__T3 = { S, box: { min: box.min.toArray(), max: box.max.toArray() }, anchors, ready: true };
