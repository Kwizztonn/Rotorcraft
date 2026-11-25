/* assembly.mjs — MONTAJ GRAFİĞİ ve PATLATMA ÇÖZÜCÜSÜ (three'siz, saf).
 * docs/exploded-view-plan.md §3, §4, §8.
 *
 * Patlatılmış görünüm bir çizim efekti değil, bir MONTAJ MODELİDİR.
 * Bu dosya o modeli tutar ve üç.js görmez; böylece ekran görüntüsü
 * olmadan Node'da sınanabilir.
 *
 * Temel fark (mechanism_lab'in genelleştirilmesi): orada parçalar kapsamın
 * MERKEZİNDEN dışa itiliyordu. Burada referans ebeveyndir — parça,
 * bağlandığı yüzeyden çıkar. Montaj hiyerarşisi görüntüden okunur:
 * kök yerinde durur, yapraklar en uzağa gider.
 *
 * API: createAssembly(beyan) → { parts, root, explode(k), subtree, budget,
 *      interfaceCensus, integrationOrder, describe, depth, chain }
 */

export const IFACE_CLASSES = Object.freeze({
  civata: 'Bolted (torqued)',
  kizak: 'Slide rail (slides in at panel level, then locks)',
  ayirma: 'Separation (clamp band or pyrotechnic)',
  akiskan: 'Fluid (welded line, shutoff valve)',
  isil: 'Thermal (gap filler, embedded heat pipe)',
  elektrik: 'Electrical (connector, harness)',
  mentese: 'Hinge and latch (stowed for launch, deploys in flight)',
  kaynak: 'Welded or bonded (not separable)',
  basincli: 'Pressurised passage (seal, clamp, airtight)',
  kelepce: 'Clamp',
});

export const MODES = Object.freeze(['assembly', 'axial', 'radial', 'layered', 'lineup']);

const V = (a = 0, b = 0, c = 0) => [a, b, c];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** Yönü 26 kovadan birine yuvarlar (3×3×3 − 1). Çakışma çözümü bunu kullanır. */
export function directionBucket(dir) {
  const q = (v) => (v > 0.4 ? 1 : v < -0.4 ? -1 : 0);
  let b = [q(dir[0]), q(dir[1]), q(dir[2])];
  if (b[0] === 0 && b[1] === 0 && b[2] === 0) {
    /* hiçbir bileşen baskın değil: en büyüğüne yuvarla */
    const i = [Math.abs(dir[0]), Math.abs(dir[1]), Math.abs(dir[2])].indexOf(Math.max(Math.abs(dir[0]), Math.abs(dir[1]), Math.abs(dir[2])));
    b = [0, 0, 0]; b[i] = dir[i] >= 0 ? 1 : -1;
  }
  return b.join(',');
}

/** Eksen beyanını doğrular: üç sonlu sayı ve sıfır olmayan uzunluk. */
function eksenDogrula(a) {
  if (a == null) return [0, 0, 1];
  if (!Array.isArray(a) || a.length !== 3 || !a.every(Number.isFinite)) {
    throw new TypeError(`createAssembly: axis üç sayıdan oluşan bir dizi olmalı, gelen: ${JSON.stringify(a)}`);
  }
  if (len(a) < 1e-9) throw new RangeError('createAssembly: axis sıfır uzunlukta olamaz');
  return a;
}

/**
 * Montaj grafiğini kurar.
 *
 * beyan: { units, axis, parts:[...], steps:[...] }  (plan §3)
 * Zorunlu parça alanları: id, parent, iface, step, why.
 */
export function createAssembly(beyan) {
  /* Eksen SESSİZCE kabul edilmez. `axis: 'z'` gibi bir dizgi verildiğinde
     norm() NaN üretiyor ve `axial`/`layered` kipleri hiçbir parçayı
     kıpırdatmıyordu — hata görünmüyordu çünkü sıfır ötelenme de geçerli
     bir sonuç gibi duruyor (denetim yakaladı: 0/26 parça hareket etti).
     Sessiz yanlış yerine yüksek sesli hata. */
  const axis = norm(eksenDogrula(beyan.axis));
  const steps = beyan.steps || [];
  const ham = beyan.parts || [];
  if (!ham.length) throw new Error('assembly: parça listesi boş');

  const byId = new Map();
  for (const p of ham) {
    if (!p.id) throw new Error('assembly: kimliksiz parça');
    if (byId.has(p.id)) throw new Error(`assembly: kimlik iki kez: ${p.id}`);
    byId.set(p.id, p);
  }

  /* ── ağaç ──────────────────────────────────────────────────────────── */
  const cocuklar = new Map();
  let kok = null;
  for (const p of ham) {
    if (p.parent == null) { if (kok) throw new Error(`assembly: ikinci kök: ${p.id}`); kok = p; }
    else if (!byId.has(p.parent)) throw new Error(`assembly: '${p.id}' bulunmayan '${p.parent}' parçasına bağlı`);
    const k = p.parent ?? '__kok__';
    if (!cocuklar.has(k)) cocuklar.set(k, []);
    cocuklar.get(k).push(p);
  }
  if (!kok) throw new Error('assembly: kök yok (parent: null olan bir parça gerekir)');

  const derinlikCache = new Map();
  function depth(id) {
    if (derinlikCache.has(id)) return derinlikCache.get(id);
    let d = 0, p = byId.get(id), gorulen = new Set();
    while (p && p.parent != null) {
      if (gorulen.has(p.id)) throw new Error(`assembly: döngü: ${p.id}`);
      gorulen.add(p.id);
      p = byId.get(p.parent); d++;
      if (d > ham.length) throw new Error(`assembly: döngü (derinlik taştı): ${id}`);
    }
    derinlikCache.set(id, d);
    return d;
  }
  for (const p of ham) depth(p.id);                    // döngüyü kurulumda yakala

  function chain(id) {
    const z = [];
    let p = byId.get(id);
    while (p) { z.push(p); p = p.parent != null ? byId.get(p.parent) : null; }
    return z;
  }
  function subtree(id) {
    const out = [], yigin = [byId.get(id)];
    while (yigin.length) {
      const p = yigin.pop();
      if (!p) continue;
      out.push(p);
      for (const c of (cocuklar.get(p.id) || [])) yigin.push(c);
    }
    return out;
  }

  /* ── gabari ────────────────────────────────────────────────────────── */
  let kutu = { min: V(Infinity, Infinity, Infinity), max: V(-Infinity, -Infinity, -Infinity) };
  for (const p of ham) {
    const s = p.size || V(0.1, 0.1, 0.1), c = p.pos || V();
    for (let i = 0; i < 3; i++) {
      kutu.min[i] = Math.min(kutu.min[i], c[i] - s[i] / 2);
      kutu.max[i] = Math.max(kutu.max[i], c[i] + s[i] / 2);
    }
  }
  const gabari = len(sub(kutu.max, kutu.min)) || 1;

  /* An orthonormal pair perpendicular to the primary axis, for the parts
     that have no direction of their own. */
  const yardimci = Math.abs(axis[2]) < 0.9 ? V(0, 0, 1) : V(1, 0, 0);
  const dikU = norm([
    axis[1] * yardimci[2] - axis[2] * yardimci[1],
    axis[2] * yardimci[0] - axis[0] * yardimci[2],
    axis[0] * yardimci[1] - axis[1] * yardimci[0]]);
  const dikV = norm([
    axis[1] * dikU[2] - axis[2] * dikU[1],
    axis[2] * dikU[0] - axis[0] * dikU[2],
    axis[0] * dikU[1] - axis[1] * dikU[0]]);
  let icSayac = 0;
  const icSirasi = new Map();
  const yanalKip = (beyan.nested ?? 'fan') !== 'axial';

  /* ── AYRILMA DOĞRULTUSU (plan §4.1) ────────────────────────────────── */
  const yari = (q) => { const s = q.size || V(0.1, 0.1, 0.1); return [s[0] / 2, s[1] / 2, s[2] / 2]; };
  const yon = new Map();
  for (const p of ham) {
    let d = null, kaynak = '';
    if (p.dir && len(p.dir) > 1e-9) { d = norm(p.dir); kaynak = 'beyan'; }
    if (!d && p.ports && p.parent != null) {
      /* ebeveyne bakan arayüz noktasının normali — montajın tersi */
      /* Only a MOUNTING port says how a part comes off. The fallback to
         ports[0] took the habitat's line-routing ports for mounts: the
         antenna mast's data port points up, so the mast was sent DOWN
         through the pad, and the main module left sideways off the
         foundation it sits on. */
      const kapi = p.ports.find(q => q.tur === 'montaj' || (q.parent != null && q.parent === p.parent));
      if (kapi?.dir && len(kapi.dir) > 1e-9) { d = norm(mul(kapi.dir, -1)); kaynak = 'arayüz'; }
    }
    if (!d && p.parent == null) {
      /* The root never moves in the assembly mode; it still needs a unit
         direction for the attitude model and the other modes. */
      const rel = p.pos || V();
      d = len(rel) > gabari * 0.012 ? norm(rel) : axis.slice();
      kaynak = 'kök';
    }
    if (!d) {
      /* The CONTACT FACE, not the centre-to-centre line. A battery bolted
         to the inside of a 1.7 m radiator sits 0.3 m off the panel's centre
         in-plane and 0.14 m off it through the panel, so the old
         normalised centre offset sent it sliding ALONG the panel - through
         its neighbours - instead of lifting off it. Dividing the offset by
         the summed half-sizes on each axis gives ~1 on the axis the two
         boxes touch across and much less on the others; cubing that ratio
         lets the contact face dominate while a part sitting on a corner
         (thrusters on a deck corner) still leaves diagonally. */
      const ust = byId.get(p.parent);
      const rel = sub(p.pos || V(), ust.pos || V());
      const hp = yari(p), hq = yari(ust);
      const r = [0, 1, 2].map(i => rel[i] / Math.max(hp[i] + hq[i], 1e-9));
      const rMax = Math.max(Math.abs(r[0]), Math.abs(r[1]), Math.abs(r[2]));
      if (rMax > 0.08 && len(rel) > gabari * 0.004) {
        d = norm(r.map(v => v * v * v));
        kaynak = 'konum';
      }
    }
    if (!d) {
      /* Concentric with its parent: a tank inside a thrust tube, a
         blanket around a bus, propellant inside a tank.

         Along the primary axis, in one bucket, these stacked end to end
         (satellite 9.45x). Along the axis with the hierarchical solver
         they still form one tall column - measured 16.4 m on a 3.2 m bus,
         the bus parts tiny on screen. So the default is SIDEWAYS AND UP on
         a golden-angle fan (no two nested parts share a direction), and
         two other rules make that sideways exit legitimate instead of a
         pass through the panels:
           - placement puts the nested part FIRST and pushes the outer
             siblings beyond it (below), so the panels end further out;
           - the choreography takes nested parts out LAST
             (core/exploded-motion.mjs, schedule), after the panels have
             gone - so the tank leaves into space the panels vacated.
         Measured on the choreographed path: satellite 35 -> 5 box pairs
         that ever interpenetrate more than when assembled, none > 2 % of
         the diagonal. `nested: 'axial'` keeps the column for a caller
         that wants a stacked drawing. */
      if (yanalKip) {
        const a = (icSayac++) * 2.39996322972865332;      // golden angle, rad
        const yanal = add(mul(dikU, Math.cos(a)), mul(dikV, Math.sin(a)));
        d = norm(add(mul(yanal, 0.82), mul(axis, 0.57)));
      } else {
        const ust = p.parent != null ? byId.get(p.parent) : null;
        const eks = ust ? dot(sub(p.pos || V(), ust.pos || V()), axis) : 0;
        const sayi = icSirasi.get(p.parent) || 0;
        icSirasi.set(p.parent, sayi + 1);
        const isaret = Math.abs(eks) > gabari * 0.004 ? Math.sign(eks) : (sayi % 2 === 0 ? 1 : -1);
        d = mul(axis, isaret);
      }
      kaynak = 'ic';
    }
    yon.set(p.id, { dir: d, kaynak });
  }

  /* ── GROUND ROOT: lift in tiers ────────────────────────────────────────
     A surface base stands on a 62 x 50 m pad that is 0.16 m thick. The
     contact-face rule already sent its modules up, but each kept a little
     sideways drift and every lift was sized like any other joint, so at
     full explode the site looked like the assembled site: the modules
     hovered a few metres over a pad that filled the frame.
     When the root is GROUND - flat along the primary axis (its thickness
     under 5 % of its largest side) - what stands on it lifts straight up
     the axis, by at least its own height plus a gap (tier 1), and whatever
     sits ON TOP of a lifted part rises further, straight up as well
     (tier 2, 3...). Sideways-mounted parts (a tunnel off a module) keep
     their own direction and ride their tier. */
  const kokH = yari(kok);
  const kokEks = 2 * (Math.abs(axis[0]) * kokH[0] + Math.abs(axis[1]) * kokH[1] + Math.abs(axis[2]) * kokH[2]);
  const zemin = kokEks <= 0.05 * 2 * Math.max(kokH[0], kokH[1], kokH[2]) && 2 * Math.max(kokH[0], kokH[1], kokH[2]) >= gabari * 0.5;
  const zemindeMi = (p) => zemin && p.parent === kok.id;
  if (zemin) {
    for (const p of ham) {
      if (p.parent == null || p.wet) continue;
      const ys = yon.get(p.id);
      if (ys.kaynak === 'beyan') continue;
      if (zemindeMi(p) || (ys.kaynak !== 'ic' && dot(ys.dir, axis) > 0.7)) yon.set(p.id, { dir: axis.slice(), kaynak: ys.kaynak });
    }
  }

  /* ── JOINT GEOMETRY (shared by the nested-exit choice and the solver) ── */
  const TABAN = gabari * 0.10, KADEME = gabari * 0.11;     // axial/layered kipleri
  /* Gap numbers, measured on satellite / habitat / launch vehicle / the
     three derived craft (scripts/validate-assembly.mjs §N):
       1.25 x the joint's scale (below) - a 3 cm panel is a 1.9 m panel,
         its joint has to open by something the eye reads as "panel-sized",
         not by its thickness;
       floor 3.5 % of the diagonal - the smallest bracket still visibly
         leaves;
       ceiling 20 % of the diagonal - a 25 m tank on a 74 m stack does not
         get to throw everything above it 18 m. */
  const GAP_MIN = gabari * 0.035, GAP_MAX = gabari * 0.2, GAP_K = 1.25;
  /* A synthetic root (scene-derived bodies) is an empty frame unless the
     adapter found geometry of its own on it (`govde`): then it is a real
     body like any other root. */
  const sentetikMi = (p) => Boolean(p.sentetik) && !p.govde;

  /** Travel along d for p's box to clear q's box (0 if already clear). */
  function cikisYolu(pc, hp, qc, hq, d) {
    let enAz = Infinity;
    for (let i = 0; i < 3; i++) {
      if (Math.abs(d[i]) < 0.05) continue;
      const s = d[i] > 0 ? 1 : -1;
      const t = (hp[i] + hq[i] - s * (pc[i] - qc[i])) / Math.abs(d[i]);
      enAz = Math.min(enAz, Math.max(0, t));
    }
    return Number.isFinite(enAz) ? enAz : 0;
  }
  /** { clearance, gap } of p leaving q along d. */
  function eklem(p, q, d, icMi) {
    const h = yari(p), hq = yari(q);
    /* The joint's scale is the SMALLER of the two members across it. A
       thrust tube on a 9 cm separation ring is a ring-sized joint; sizing
       it by the tube lifted the whole satellite 1.8 m off its ring before
       anything else happened. */
    const olcu = (hh) => Math.max(
      2 * (Math.abs(d[0]) * hh[0] + Math.abs(d[1]) * hh[1] + Math.abs(d[2]) * hh[2]),
      Math.max(hh[0], hh[1], hh[2]));
    const s = sentetikMi(q) ? olcu(h) : Math.min(olcu(h), olcu(hq));
    /* A nested part already travels its clearance out of the parent; it
       only needs a modest gap on top. */
    const g = Math.min(GAP_MAX, Math.max(GAP_MIN, (icMi ? 0.5 : GAP_K) * s));
    /* A synthetic root is a frame, not a body: its box is the whole object,
       so "clear the parent" would throw every part off the object. */
    const t0 = sentetikMi(q) ? 0 : cikisYolu(p.pos || V(), h, q.pos || V(), hq, d);
    /* Tier lift off ground: at least the part's own height plus a gap, so
       the reader sees daylight under every module. */
    if (zemin && Math.abs(dot(d, axis)) > 0.99) {
      const boy = 2 * (Math.abs(axis[0]) * h[0] + Math.abs(axis[1]) * h[1] + Math.abs(axis[2]) * h[2]);
      return { clearance: t0, gap: Math.max(g, Math.min(GAP_MAX, boy + GAP_MIN)) };
    }
    return { clearance: t0, gap: g };
  }

  /* ── NESTED EXIT: leave through the side that is OPEN ─────────────────
     The golden-angle fan alone picked a nested part's side blindly. On the
     orbiter the bus blanket (as big as the bus) went out through the face
     the instrument panel had just left from, and its box swept through the
     panel. Now each nested part tries the fan directions (rising and
     sinking) and both ends of the primary axis, sweeps its box along each
     candidate path, and takes the path that crosses the fewest sibling
     boxes (at their own exploded spots) - ties go to the fan order, so two
     nested siblings still split up. Deterministic: candidates and order are
     fixed. */
  const adaylar = [];
  {
    for (let i = 0; i < 10; i++) {
      const a = i * 2.39996322972865332;
      const yanal = add(mul(dikU, Math.cos(a)), mul(dikV, Math.sin(a)));
      adaylar.push(norm(add(mul(yanal, 0.82), mul(axis, i % 2 === 0 ? 0.57 : -0.57))));
    }
    adaylar.push(axis.slice(), mul(axis, -1));
  }
  /* Called twice: first against a push-free guess of where everything
     ends up, then once more against the placement that guess produced -
     the guess misses pushes (on the orbiter the radiator ended under the
     bus, not where the guess had it, and the blanket chose that side). */
  function icYonSec(gercek) {
    if (!yanalKip) return;
    const secilen = new Map();                 // parent -> dirs already used by nested children
    /* A first, push-free guess at where everything ends up (hierarchical
       sum of clearance + gap), so a candidate path can be tested against
       the whole object as it will be, seen from the parent: siblings that
       have left, an ancestor ring below, an uncle panel beside. */
    const derinSira = [...ham].sort((a, b) => depth(a.id) - depth(b.id));
    const onTahmin = new Map();
    const tahminEt = () => {
      if (gercek) { for (const [id, v] of gercek) onTahmin.set(id, v); return; }
      for (const x of derinSira) {
        if (x.parent == null) { onTahmin.set(x.id, V()); continue; }
        const ys = yon.get(x.id);
        const e = x.wet ? { clearance: 0, gap: 0 } : eklem(x, byId.get(x.parent), ys.dir, ys.kaynak === 'ic');
        onTahmin.set(x.id, add(onTahmin.get(x.parent), mul(ys.dir, e.clearance + e.gap)));
      }
    };
    tahminEt();
    /* Biggest nested part first: the shell that wraps everything (a bus
       blanket) gets first pick, which is the open end of the axis. */
    const hacim = (x) => (x.size ? x.size[0] * x.size[1] * x.size[2] : 0);
    const icler = ham.filter(p => yon.get(p.id).kaynak === 'ic' && !p.wet)
      .sort((a, b) => (hacim(b) - hacim(a)) || (a.id < b.id ? -1 : 1));
    for (const p of icler) {
      const q = byId.get(p.parent);
      const kendiAgaci = new Set(subtree(p.id).map(x => x.id));
      const engeller = ham.filter(x => !kendiAgaci.has(x.id) && x !== q && !x.wet && !sentetikMi(x))
        .map(x => ({ c: add(x.pos || V(), sub(onTahmin.get(x.id), onTahmin.get(q.id))), h: yari(x) }));
      const hp = yari(p);
      const kullanilan = [...(secilen.get(p.parent)?.values() || [])];
      let en = null;
      adaylar.forEach((d, idx) => {
        const e = eklem(p, q, d, true);
        const t = e.clearance + e.gap;
        let carp = 0;
        for (const o of engeller) {
          for (let s = 1; s <= 12; s++) {
            const c = add(p.pos || V(), mul(d, t * s / 12));
            let ic = true;
            for (let i = 0; i < 3; i++) if (Math.abs(c[i] - o.c[i]) >= hp[i] + o.h[i]) { ic = false; break; }
            if (ic) { carp++; break; }
          }
        }
        const ayni = kullanilan.filter(u => dot(u, d) > 0.9).length;
        /* ONE nested part per end of the axis. Every extra one stacks on
           the column, and on the satellite three of them (blanket, frame,
           harness) made a 12 m tower that shrank the bus on screen and
           pulled every label leader across it. */
        const eksende = Math.abs(dot(d, axis)) > 0.99;
        const skor = carp * 10 + ayni * (eksende ? 40 : 3) + idx * 0.01;
        if (!en || skor < en.skor) en = { d, skor };
      });
      yon.set(p.id, { dir: en.d, kaynak: 'ic' });
      if (!secilen.has(p.parent)) secilen.set(p.parent, new Map());
      secilen.get(p.parent).set(p.id, en.d);
      if (!gercek) tahminEt();
    }
  }

  /* ── PATLATMA ÇÖZÜCÜSÜ (plan §4.3, yeniden türetildi) ─────────────────
     The previous solver packed parts per direction BUCKET with absolute
     offsets and a fixed growth budget (acilim * 0.12). It bounded the
     envelope, but measured on the real catalogues it also left the body
     closed: the satellite's side panels moved a few tens of cm, the bus
     stayed a box, 15 box pairs still overlapped at k = 1 and on 9 joints the
     PARENT outran the child (a magnetometer was overtaken by its own boom).

     This solver is HIERARCHICAL, which is how an exploded drawing is laid
     out by hand: a part leaves its parent by its own travel, and carries
     everything mounted on it. Absolute offset = parent's offset + own exit,

       own exit = clearance out of the parent's box (a tank inside a tube
                  has to come all the way out)  +  a GAP of the order of the
                  joint's own size (eklem() above),

     then the bottom-up placement below pushes parts further along their
     own line until no two boxes overlap at k = 1. */
  const sirali = [...ham].sort((a, b) => (depth(a.id) - depth(b.id)) || (a.id < b.id ? -1 : 1));
  const kendi = new Map();          // id -> own travel (scalar, along dir)
  const bosluk = new Map();         // id -> gap part of it
  const ayrilma = new Map();        // id -> clearance part of it
  const goreli = new Map();         // id -> Map(descendantId -> offset relative to id's own displacement)
  const mutlak = new Map();
  icYonSec(null);
  yerlestir();
  if (yanalKip && ham.some(p => yon.get(p.id).kaynak === 'ic' && !p.wet)) { icYonSec(mutlak); yerlestir(); }

  function yerlestir() {
    kendi.clear(); bosluk.clear(); ayrilma.clear(); goreli.clear(); mutlak.clear();
    for (const p of sirali) {
      if (p.parent == null) { kendi.set(p.id, 0); continue; }
      /* Propellant is not a part: it rides inside its tank. Pulling a 22 m
         liquid column out of a stage reads as a second tank. */
      if (p.wet) { ayrilma.set(p.id, 0); bosluk.set(p.id, 0); kendi.set(p.id, 0); continue; }
      const ys = yon.get(p.id);
      const e = eklem(p, byId.get(p.parent), ys.dir, ys.kaynak === 'ic');
      ayrilma.set(p.id, e.clearance);
      bosluk.set(p.id, e.gap);
      kendi.set(p.id, e.clearance + e.gap);
    }

    /* ── PLACEMENT, BOTTOM-UP ─────────────────────────────────────────────
       A greedy "find an overlapping pair, push one of them" pass was tried
       first and is the reason this is not one: on the launch vehicle the
       second-stage engine and the grid fins pushed each other up the stack
       for 120 sweeps (530 m), because a push that fixes one pair can always
       re-open another.

       Laid out like a tree instead. Deepest parents first: a parent's
       children are placed one by one, each child carrying its WHOLE already
       exploded subtree, pushed along its own exit line until that subtree
       clears the parent's box and every sibling subtree placed before it.
       When the parent is in turn placed among its own siblings, it carries
       all of that as one rigid piece. Every level only ever pushes along a
       fixed line away from fixed obstacles, so it terminates, and the
       result is overlap-free by construction (the validator still checks).

       Siblings are placed INNERMOST first (smallest projection on their own
       exit line): the tank inside the tube is placed before the deck above
       it, so the deck ends up beyond the tank and the tank never has to pass
       the deck on its way out. That is the old no-overtaking rule, kept. */
    const cocukListesi = (id) => (cocuklar.get(id) || []);
    const PAY = GAP_MIN * 0.5;       // clear air between any two placed boxes
    const kutuCakisir = (ca, ha, cb, hb, pay) => {
      for (let i = 0; i < 3; i++) if (Math.abs(ca[i] - cb[i]) >= ha[i] + hb[i] + pay - 1e-12) return false;
      return true;
    };
    const engelMi = (q) => !q.wet;
    for (const p of [...sirali].reverse()) {
      const alt = new Map([[p.id, V()]]);
      const kids = cocukListesi(p.id).slice();
      const d0 = (c) => yon.get(c.id).dir;
      kids.sort((x, y) => (dot(sub(x.pos || V(), p.pos || V()), d0(x)) - dot(sub(y.pos || V(), p.pos || V()), d0(y)))
        || (x.id < y.id ? -1 : 1));
      /* Obstacles: the parent's own box (unless it is a synthetic frame),
         then each placed sibling subtree. */
      const engeller = [];
      if (!sentetikMi(p) && engelMi(p)) engeller.push({ c: p.pos || V(), h: yari(p) });
      const yerlesen = [];
      for (const c of kids) {
        const d = yon.get(c.id).dir;
        const icAgac = goreli.get(c.id);           // c's own subtree, relative to c
        let t = kendi.get(c.id);
        if (!c.wet) {
          /* NO OVERTAKING. Box clearance at k = 1 is not enough: on the
             orbiter the bus (behind) travelled 0.87 m and the radiator under
             it (in front, same way) 0.34 m, so both ends were clear but the
             bus passed straight through the radiator on the way. A sibling
             leaving the same way as one placed before it, in its lane, ends
             beyond it. */
          const hc = yari(c), sc = dot(c.pos || V(), d);
          const boyD = (hh, dd) => Math.abs(dd[0]) * hh[0] + Math.abs(dd[1]) * hh[1] + Math.abs(dd[2]) * hh[2];
          for (const e of yerlesen) {
            const de = yon.get(e.id).dir;
            if (dot(de, d) < 0.8) continue;
            const he = yari(e), pe = e.pos || V(), pc = c.pos || V();
            let seritte = true;
            for (let i = 0; i < 3; i++) {
              if (Math.abs(d[i]) >= 0.5) continue;
              if (Math.abs(pe[i] - pc[i]) >= he[i] + hc[i]) { seritte = false; break; }
            }
            if (!seritte) continue;
            const onun = dot(pe, d) + kendi.get(e.id) * dot(de, d);
            const gerek = onun + boyD(he, d) + boyD(hc, d) + PAY - sc;
            if (t < gerek) t = gerek;
          }
          for (let tur = 0; tur < 400; tur++) {
            let ek = 0;
            for (const [xid, r] of icAgac) {
              const x = byId.get(xid);
              if (!engelMi(x)) continue;
              const cx = add(add(x.pos || V(), r), mul(d, t)), hx = yari(x);
              for (const e of engeller) {
                if (!kutuCakisir(cx, hx, e.c, e.h, PAY)) continue;
                const hh = [hx[0] + PAY / 2, hx[1] + PAY / 2, hx[2] + PAY / 2];
                const eh = [e.h[0] + PAY / 2, e.h[1] + PAY / 2, e.h[2] + PAY / 2];
                ek = Math.max(ek, cikisYolu(cx, hh, e.c, eh, d) + 1e-6);
              }
            }
            if (ek <= 0) break;
            t += ek;
          }
        }
        kendi.set(c.id, t);
        yerlesen.push(c);
        for (const [xid, r] of icAgac) {
          const rr = add(r, mul(d, t));
          alt.set(xid, rr);
          const x = byId.get(xid);
          if (engelMi(x)) engeller.push({ c: add(x.pos || V(), rr), h: yari(x) });
        }
      }
      goreli.set(p.id, alt);
    }
    for (const p of sirali) {
      mutlak.set(p.id, p.parent == null ? V() : add(mutlak.get(p.parent), mul(yon.get(p.id).dir, kendi.get(p.id))));
    }
  }
  const itmeSayisi = ham.filter(p => p.parent != null && kendi.get(p.id) > ayrilma.get(p.id) + bosluk.get(p.id) + 1e-9).length;

  /** Own exit of a part relative to its parent, for the motion layer. */
  function exitOf(id) {
    const p = byId.get(id);
    if (!p || p.parent == null) return { dir: yon.get(id)?.dir || axis.slice(), travel: 0, clearance: 0, gap: 0, rel: V() };
    const d = yon.get(id).dir, t = kendi.get(id);
    return { dir: d, travel: t, clearance: ayrilma.get(id), gap: bosluk.get(id), rel: mul(d, t) };
  }

  /* ── KİP ÇÖZÜCÜSÜ: axial / radial / layered de çakışmasız ─────────────
     2026-10 ölçümü (scripts/olc-patlatma.mjs, uydu, k = 1): montaj kipinde
     6 kutu çakışması (5'i ıslak yakıt, kasıtlı), axial 28, radial 40,
     layered 46. Bu üç kip yalnız bir YÖN ve sabit bir mesafe veriyordu:
     axial'da aynı adımdaki her parça aynı miktar kayıyor (iç içe olanlar
     iç içe kalıyordu), radial'da merkezdeki parça hiç kımıldamıyordu,
     layered katları grup adının özetinden (rastgele) seçiyordu.

     Artık her kip bir yön ve TABAN mesafe önerir; çözücü parçaları
     içten dışa sırayla yerleştirir, her birini kendi çizgisi boyunca
     önceki parçaların ve kökün kutularından kurtulana dek iter. Montaj
     kipiyle aynı ilke: sabit engellerden sabit bir çizgide uzaklaşma,
     dolayısıyla sonlanır ve sonuç inşa gereği çakışmasızdır. */
  const kipOnbellek = new Map();
  const merkez = (() => {
    const c = [0, 0, 0]; let n = 0;
    for (const q of ham) { if (q.wet || sentetikMi(q)) continue; const pp = q.pos || V(); c[0] += pp[0]; c[1] += pp[1]; c[2] += pp[2]; n++; }
    return n ? mul(c, 1 / n) : V();
  })();
  const kutuCakisirK = (ca, ha, cb, hb, pay) => {
    for (let i = 0; i < 3; i++) if (Math.abs(ca[i] - cb[i]) >= ha[i] + hb[i] + pay - 1e-12) return false;
    return true;
  };
  function kipCoz(mode) {
    if (kipOnbellek.has(mode)) return kipOnbellek.get(mode);
    const PAY = GAP_MIN * 0.5;
    const out = new Map();
    /* katmanlı: gruplar eksen boyunca ortalama konumlarına göre sıralanır; kat = sıra − orta */
    const grupSira = new Map();
    if (mode === 'layered') {
      const g = new Map();
      for (const q of ham) {
        if (q.wet) continue;
        const k = q.group || 'yok'; const e = g.get(k) || { t: 0, n: 0 };
        e.t += dot(q.pos || V(), axis); e.n++; g.set(k, e);
      }
      const sirali = [...g.entries()].sort((x, y) => (x[1].t / x[1].n) - (y[1].t / y[1].n) || (x[0] < y[0] ? -1 : 1));
      const orta = (sirali.length - 1) / 2;
      sirali.forEach(([k], i) => grupSira.set(k, i - orta));
    }
    const oneri = (q, i) => {
      const r = sub(q.pos || V(), merkez);
      if (mode === 'axial') {
        const sira = (q.step ?? 1) - 1;
        return { d: axis.slice(), t: TABAN + sira * KADEME * 1.6 };
      }
      if (mode === 'radial') {
        const yan = sub(r, mul(axis, dot(r, axis)));
        let d;
        if (len(yan) > gabari * 0.02) d = norm(yan);
        else { const a = i * 2.39996322972865332; d = norm(add(mul(dikU, Math.cos(a)), mul(dikV, Math.sin(a)))); }
        return { d, t: gabari * 0.25 };
      }
      /* layered */
      const kat = grupSira.get(q.group || 'yok') ?? 0;
      const yon = kat >= 0 ? axis.slice() : mul(axis, -1);
      return { d: yon, t: Math.abs(kat) * KADEME * 2.2 };
    };
    const adaylar = ham.filter(q => !q.wet && q.parent != null);
    const sirali = adaylar.map((q, i) => ({ q, i, ...oneri(q, i) }))
      .sort((x, y) => (x.t - y.t) || (len(sub(x.q.pos || V(), merkez)) - len(sub(y.q.pos || V(), merkez))) || (x.q.id < y.q.id ? -1 : 1));
    const engeller = [];
    if (!sentetikMi(kok)) engeller.push({ c: kok.pos || V(), h: yari(kok) });
    for (const e of sirali) {
      const { q, d } = e; let t = e.t;
      const hq = yari(q), pc = q.pos || V();
      for (let tur = 0; tur < 400; tur++) {
        const cx = add(pc, mul(d, t));
        let ek = 0;
        for (const o of engeller) {
          if (!kutuCakisirK(cx, hq, o.c, o.h, PAY)) continue;
          const hh = [hq[0] + PAY / 2, hq[1] + PAY / 2, hq[2] + PAY / 2];
          const oh = [o.h[0] + PAY / 2, o.h[1] + PAY / 2, o.h[2] + PAY / 2];
          ek = Math.max(ek, cikisYolu(cx, hh, o.c, oh, d) + 1e-6);
        }
        if (ek <= 0) break;
        t += ek;
      }
      out.set(q.id, mul(d, t));
      engeller.push({ c: add(pc, mul(d, t)), h: hq });
    }
    for (const q of ham) if (!out.has(q.id)) out.set(q.id, V());
    /* ıslak parça tankıyla gider */
    for (const q of ham) if (q.wet && q.parent != null) out.set(q.id, out.get(q.parent) || V());
    kipOnbellek.set(mode, out);
    return out;
  }

  /* ── DİZİLİM (lineup): parçalar yan yana, bir pano üzerinde ───────────
     Patlatma tek bakış açısından parçaları önden çekemez: uydunun iç
     elektroniği (PCDU, PPU, batarya) tam patlatmada bile %80–100 örtülü
     ölçüldü. Dizilim, her parçaya bakış düzleminde (sag, ust) KENDİ
     hücresini verir: hücreler ayrık olduğu için ortografik izdüşümde
     örtülme inşa gereği sıfırdır; perspektif için hücre arası boşluğa
     derinliğin bir payı eklenir. Sıra montaj adımıdır (soldan sağa,
     yukarıdan aşağı okunur), adım içinde büyükten küçüğe. Ölçek
     değişmez: parçalar gerçek boylarıyla durur. */
  const dizilimOnbellek = new Map();
  function dizilim({ sag = null, ust = null, oran = 1.6 } = {}) {
    const r = norm(sag || dikU);
    const u0 = ust || axis;
    let u = sub(u0, mul(r, dot(u0, r)));
    if (len(u) < 1e-6) u = Math.abs(r[2]) < 0.9 ? [0, 0, 1] : [0, 1, 0];
    u = norm(sub(u, mul(r, dot(u, r))));
    const f = [r[1] * u[2] - r[2] * u[1], r[2] * u[0] - r[0] * u[2], r[0] * u[1] - r[1] * u[0]];
    const anahtar = [...r, ...u, oran].map(v => v.toFixed(3)).join(',');
    if (dizilimOnbellek.has(anahtar)) return dizilimOnbellek.get(anahtar);
    const boyU = (h, d) => 2 * (Math.abs(d[0]) * h[0] + Math.abs(d[1]) * h[1] + Math.abs(d[2]) * h[2]);
    const ogeler = ham.filter(q => !q.wet && !sentetikMi(q) && !(zemin && q.parent == null))
      .map(q => { const h = yari(q); return { q, w: boyU(h, r), hh: boyU(h, u), dp: boyU(h, f) }; })
      .sort((a, b) => ((a.q.step ?? 1) - (b.q.step ?? 1)) || (b.w * b.hh - a.w * a.hh) || (a.q.id < b.q.id ? -1 : 1));
    const out = new Map();
    for (const q of ham) out.set(q.id, V());
    if (!ogeler.length) { dizilimOnbellek.set(anahtar, out); return out; }
    const olcek = ogeler.map(o => Math.max(o.w, o.hh)).sort((a, b) => a - b)[Math.floor(ogeler.length / 2)];
    const bos = Math.max(GAP_MIN, olcek * 0.22);
    /* perspektif payı: yakın yüz, merkezden derinliğin yarısı kadar öne taşar */
    const pay = (o) => bos + 0.18 * o.dp;
    const alan = ogeler.reduce((a, o) => a + (o.w + pay(o)) * (o.hh + pay(o)), 0);
    const L = Math.max(Math.sqrt(alan * oran), ...ogeler.map(o => o.w + pay(o)));
    const satirlar = []; let satir = { ogeler: [], en: 0, boy: 0 };
    for (const o of ogeler) {
      const gen = o.w + pay(o);
      if (satir.ogeler.length && satir.en + gen > L) { satirlar.push(satir); satir = { ogeler: [], en: 0, boy: 0 }; }
      o.x = satir.en + gen / 2; satir.en += gen; satir.boy = Math.max(satir.boy, o.hh + pay(o));
      satir.ogeler.push(o);
    }
    satirlar.push(satir);
    const toplamBoy = satirlar.reduce((a, s) => a + s.boy, 0);
    let yImlec = toplamBoy / 2;
    for (const s of satirlar) {
      const yMerkez = yImlec - s.boy / 2;
      for (const o of s.ogeler) {
        const x = o.x - s.en / 2;
        const hedef = add(merkez, add(mul(r, x), mul(u, yMerkez)));
        out.set(o.q.id, sub(hedef, o.q.pos || V()));
      }
      yImlec -= s.boy;
    }
    /* Zeminli montaj (habitat pedi): pano pedin içine düşmesin; bütün pano eksen boyunca pedin üstüne kalkar. */
    if (zemin) {
      const hk = yari(kok), kc = kok.pos || V();
      let kalk = 0;
      for (const o of ogeler) {
        const c = add(o.q.pos || V(), out.get(o.q.id));
        const hh = yari(o.q).map(v => v + bos / 2);
        if (kutuCakisirK(c, hh, kc, hk, 0)) kalk = Math.max(kalk, cikisYolu(c, hh, kc, hk, axis) + 1e-6);
      }
      if (kalk > 0) for (const o of ogeler) out.set(o.q.id, add(out.get(o.q.id), mul(axis, kalk)));
    }
    for (const q of ham) if (q.wet && q.parent != null) out.set(q.id, out.get(q.parent) || V());
    dizilimOnbellek.set(anahtar, out);
    return out;
  }

  /* ── KİP'e göre yer değiştirme ─────────────────────────────────────── */
  function offsetFor(p, k, mode, opts = {}) {
    if (k === 0) return V();
    if (mode === 'lineup') return mul(dizilim(opts).get(p.id) || V(), k);
    /* KÖK YERİNDE DURUR. Montaj hiyerarşisi ancak sabit bir referansa
       göre okunur; kök de kayarsa bütün cisim ötelenir ve dahası kök,
       kendi çocuklarına yaklaşabilir (denetim bunu "en küçük mesafe
       monoton artmıyor" diye yakaladı). `radial` kipi mechanism_lab
       uyumluluğu içindir ve orada merkez kavramı farklıdır. */
    if (p.parent == null && mode !== 'radial') return V();
    if (mode === 'axial' || mode === 'radial' || mode === 'layered') return mul(kipCoz(mode).get(p.id) || V(), k);
    /* assembly (varsayılan) */
    return mul(mutlak.get(p.id), k);
  }

  /* ── bütçeler ──────────────────────────────────────────────────────── */
  const adet = p => p.qty ?? 1;
  const kutle = p => adet(p) * (p.massKg ?? 0);

  function budget() {
    const gruplar = {};
    let toplam = 0, tahminVar = false;
    for (const p of ham) {
      const m = kutle(p);
      if (p.wet) continue;                              // ıslak kütle (yakıt) ayrı
      toplam += m;
      if (p.tahmini) tahminVar = true;
      const g = p.group || 'yok';
      gruplar[g] = (gruplar[g] || 0) + m;
    }
    const islak = ham.filter(p => p.wet).reduce((a, p) => a + kutle(p), 0);
    return {
      kuruKg: Number(toplam.toFixed(2)),
      islakKg: Number(islak.toFixed(2)),
      toplamKg: Number((toplam + islak).toFixed(2)),
      tahmini: tahminVar,
      gruplar: Object.entries(gruplar).map(([g, kg]) => ({ grup: g, kg: Number(kg.toFixed(2)), pay: kg / (toplam || 1) }))
        .sort((a, b) => b.kg - a.kg),
      parca: ham.length, adet: ham.reduce((a, p) => a + adet(p), 0),
      derinlik: Math.max(...ham.map(p => depth(p.id))),
    };
  }

  function centerOfMass({ wet = true } = {}) {
    let M = 0, c = V();
    for (const p of ham) {
      if (!wet && p.wet) continue;
      const m = kutle(p);
      if (!(m > 0)) continue;
      M += m; c = add(c, mul(p.pos || V(), m));
    }
    if (!(M > 0)) return { x: 0, y: 0, z: 0, kg: 0, yanalMm: 0 };
    const k = mul(c, 1 / M);
    /* birincil eksene dik bileşen: fırlatıcı arayüzünün umursadığı şey */
    const boyuna = dot(k, axis);
    const yanal = len(sub(k, mul(axis, boyuna)));
    return { x: k[0], y: k[1], z: k[2], kg: Number(M.toFixed(2)), yanalMm: Number((yanal * 1000).toFixed(1)) };
  }

  /** Montaj karmaşıklığının okunur ölçüsü: hangi arayüzden kaç tane. */
  function interfaceCensus() {
    const say = {};
    for (const p of ham) {
      if (p.parent == null) continue;
      say[p.iface] = (say[p.iface] || 0) + adet(p);
    }
    return Object.entries(say).map(([k, n]) => ({ iface: k, ad: IFACE_CLASSES[k] || k, adet: n }))
      .sort((a, b) => b.adet - a.adet);
  }

  function integrationOrder() {
    const nolar = [...new Set(ham.map(p => p.step ?? 1))].sort((a, b) => a - b);
    return nolar.map(no => {
      const s = steps.find(x => x.no === no) || { no, ad: `Step ${no}`, aciklama: '' };
      const parcalar = ham.filter(p => (p.step ?? 1) === no);
      return { ...s, parcalar, kg: Number(parcalar.reduce((a, p) => a + kutle(p), 0).toFixed(2)) };
    });
  }

  return {
    beyan, axis, steps, parts: ham, root: kok, gabari,
    byId: (id) => byId.get(id) || null,
    children: (id) => (cocuklar.get(id) || []).slice(),
    depth, chain, subtree,
    direction: (id) => yon.get(id),
    exitOf,
    /** True when the root is flat ground (a pad): its parts lift in tiers,
        and a camera should frame the lifted stack rather than the pad. */
    ground: zemin,
    /** How many collision pushes the solver needed (diagnostic). */
    pushes: itmeSayisi,
    /** k=0 montajlı, k=1 tam ayrık. Dönen: id → [dx,dy,dz]. */
    explode(k, { mode = 'assembly', sag = null, ust = null, oran = 1.6 } = {}) {
      const out = new Map();
      for (const p of ham) out.set(p.id, offsetFor(p, k, mode, { sag, ust, oran }));
      return out;
    },
    /** Dizilim panosunun varsayılan düzlemi: montajın dik ekseni (sağ) ve birincil ekseni (yukarı). */
    lineupPlane: () => ({ sag: dikU.slice(), ust: axis.slice() }),
    /** Tek parçanın ötelemesi. */
    offsetOf(id, k, mode = 'assembly') { return offsetFor(byId.get(id), k, mode); },
    budget, centerOfMass, interfaceCensus, integrationOrder,
    describe() {
      const b = budget(), c = centerOfMass();
      return {
        parca: b.parca, adet: b.adet, derinlik: b.derinlik, adim: integrationOrder().length,
        kuruKg: b.kuruKg, islakKg: b.islakKg, toplamKg: b.toplamKg, tahmini: b.tahmini,
        kutleMerkezi: [c.x, c.y, c.z].map(v => Number(v.toFixed(3))),
        eksendenSapmaMm: c.yanalMm,
        arayuzler: interfaceCensus(),
        gabari: Number(gabari.toFixed(3)),
      };
    },
  };
}

export { norm, len, sub, add, mul, dot };
