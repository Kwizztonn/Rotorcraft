/* exploded-motion.mjs — HOW a part travels, as pure functions of k.
 * docs/exploded-motion-plan.md §2.
 *
 * No three, no DOM, no per-frame state: every quantity here is a closed
 * form of (k, part). That is what lets the whole motion model be proved
 * without a screen, and it is why scrubbing the slider backwards retraces
 * exactly instead of drifting.
 *
 * The one property everything else is built around: a part must ARRIVE at
 * its declared attitude. Whatever it does on the way, the exploded state
 * is a drawing, and a part left tilted there makes the drawing harder to
 * read.
 */

const TAU = Math.PI * 2;
const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);

/** Default departure spread: the last part starts at 45% of the slider. */
export const SPREAD = 0.45;
/** Peak separation attitude for the smallest parts. */
export const A_MAX_DEG = 16;

/**
 * Deterministic per-part number in [0,1). No Math.random anywhere in this
 * module: two sessions, two machines and an export must produce the same
 * frame, and a random phase would quietly break that.
 */
export function hash01(id) {
  let h = 2166136261 >>> 0;
  const s = String(id);
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  /* FNV-1a alone was NOT enough here. Its high bits barely move between
     short, similar strings, and taking the top 24 of them put 'panel-a',
     'panel-b' and 'bracket' within 0.01 of each other - so a row of
     similar parts all rolled the same way, which is the one thing this
     hash exists to prevent. Measured chi-square over 4000 ids was 128.9
     against a 1% threshold of 21.7.
     The MurmurHash3 finalizer mixes every bit into every other before the
     top bits are taken. */
  h ^= h >>> 16;
  h = Math.imul(h, 2246822507) >>> 0;
  h ^= h >>> 13;
  h = Math.imul(h, 3266489909) >>> 0;
  h ^= h >>> 16;
  return (h >>> 8) / 16777216;
}

/**
 * Smootherstep, 6p^5 - 15p^4 + 10p^3.
 *
 * Chosen over smoothstep because its SECOND derivative also vanishes at
 * both ends: a part does not jerk into motion and does not slam to a stop.
 * Endpoints are exactly 0 and 1, so the assembled and exploded poses stay
 * exact rather than nearly exact.
 */
export const ease = (p) => {
  const x = clamp01(p);
  return x * x * x * (x * (x * 6 - 15) + 10);
};
/** d(ease)/dp = 30p^2(1-p)^2. Zero at both ends, peak 1.875 at p = 0.5. */
export const easeSlope = (p) => {
  const x = clamp01(p);
  return 30 * x * x * (1 - x) * (1 - x);
};

/**
 * The part's own window inside the global k.
 *
 * Outermost parts leave first, which is the reverse of assembly order and
 * therefore the order somebody would actually take the machine apart.
 * `spread = 0` collapses this to the old lockstep behaviour exactly, which
 * is how the validator proves the change is a superset.
 */
export function startFraction(depth, maxDepth, spread = SPREAD) {
  if (spread <= 0 || maxDepth <= 0) return 0;
  return spread * (1 - depth / maxDepth);
}

/** Staggered, eased progress of one part at global k. */
export function partProgress(k, { depth = 0, maxDepth = 1, spread = SPREAD } = {}) {
  const s = startFraction(depth, maxDepth, spread);
  const span = 1 - s;
  const raw = span <= 1e-9 ? (k >= 1 ? 1 : 0) : clamp01((k - s) / span);
  return ease(raw);
}

/** dp/dk of the above. Feeds the travel glint; moves nothing itself. */
export function partSpeed(k, { depth = 0, maxDepth = 1, spread = SPREAD } = {}) {
  const s = startFraction(depth, maxDepth, spread);
  const span = 1 - s;
  if (span <= 1e-9) return 0;
  return easeSlope(clamp01((k - s) / span)) / span;
}

/**
 * Peak separation attitude for a part, in radians.
 *
 * Small parts turn more than large ones: a structural member that tips 15
 * degrees looks broken, and a bracket that does not turn at all looks
 * glued. The square makes the falloff sharp enough that the two biggest
 * parts of any body stay essentially rigid.
 */
export function attitudeAmplitude(sizeMax, gabari, aMaxDeg = A_MAX_DEG) {
  if (!(gabari > 0)) return 0;
  const rel = clamp01((sizeMax || 0) / gabari);
  return (aMaxDeg * Math.PI / 180) * (1 - rel) * (1 - rel);
}

/**
 * Separation attitude at global k.
 *
 * sin(pi*p) is zero at both ends and peaks at mid-travel, so the part
 * leaves its assembled attitude, turns as it withdraws, and returns to its
 * declared attitude EXACTLY as it arrives.
 */
export function attitudeAngle(k, opts) {
  const p = partProgress(k, opts);
  return (opts.amplitude ?? 0) * Math.sin(Math.PI * p);
}

/* ── vector helpers (three-free) ─────────────────────────────────────── */
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** Rotate v about a unit axis by angle (Rodrigues). */
export function rotateAbout(v, axis, angle) {
  const c = Math.cos(angle), s = Math.sin(angle);
  const k = cross(axis, v);
  const d = dot3(axis, v) * (1 - c);
  return [v[0] * c + k[0] * s + axis[0] * d,
    v[1] * c + k[1] * s + axis[1] * d,
    v[2] * c + k[2] * s + axis[2] * d];
}

/**
 * Rotation axis for a part: PERPENDICULAR to its travel.
 *
 * Perpendicular means the part turns as it withdraws. An axis along the
 * travel direction would make it spin on its own path, which reads as a
 * drill rather than a disassembly. The per-part roll about `dir` comes
 * from the id hash, so no two neighbours turn the same way and nothing is
 * random at runtime.
 */
export function attitudeAxis(dir, id, up = [0, 0, 1]) {
  const d = norm(dir && len(dir) > 1e-9 ? dir : [1, 0, 0]);
  let base = cross(d, up);
  if (len(base) < 1e-6) base = cross(d, [1, 0, 0]);
  if (len(base) < 1e-6) base = cross(d, [0, 1, 0]);
  base = norm(base);
  return norm(rotateAbout(base, d, hash01(id) * TAU));
}

/**
 * Everything the binder needs for one part, in one call.
 *
 * `dir` is the part's explosion direction (from core/assembly.mjs) and is
 * only used to place the rotation axis; the translation itself still comes
 * from the assembly, so the two models cannot disagree about WHERE a part
 * ends up.
 */
export function partMotion(k, part, {
  maxDepth = 1, gabari = 1, spread = SPREAD, aMaxDeg = A_MAX_DEG, dir = [0, 0, 1],
} = {}) {
  const depth = part.depth ?? 0;
  const opts = { depth, maxDepth, spread };
  const sizeMax = part.size ? Math.max(...part.size) : 0;
  const amplitude = attitudeAmplitude(sizeMax, gabari, aMaxDeg);
  const progress = partProgress(k, opts);
  return {
    progress,
    speed: partSpeed(k, opts),
    angle: amplitude * Math.sin(Math.PI * progress),
    axis: attitudeAxis(dir, part.id),
    amplitude,
    start: startFraction(depth, maxDepth, spread),
  };
}

/* ── CHOREOGRAPHY (docs/exploded-motion-plan.md §9) ──────────────────────
   The depth stagger above moves every part at once along a straight line
   and only shifts WHEN each starts. Measured on the satellite it read as a
   lockstep swell: the bus stayed a closed box until the very end, and a
   battery on the inside of a radiator slid into the bus before the radiator
   had moved.

   A technical exploded animation is taken apart the way a fitter would:
     1. TOP-DOWN. A subassembly leaves as one piece, carrying what is
        mounted on it; its own parts separate only after it has started
        moving (LAG of its travel). The panel comes off with its battery,
        then the battery lifts off the panel.
     2. REVERSE ASSEMBLY ORDER among siblings: the part installed last
        (highest step) leaves first, SIB later per earlier step. Outer
        shells (panels, decks, fairings) therefore clear the way before the
        tanks that were installed inside them come out.
     3. UN-SEAT, THEN TRAVEL. Each part first backs a short distance off its
        seat along its own exit axis, with a beat, then makes the long move.
   All of it is a pure function of k, so assembly (k -> 0) is the exact
   reverse and scrubbing never drifts. */

/** A child starts when its parent is this far through its own window. */
export const LAG = 0.45;
/** Extra delay per earlier assembly step among siblings (in part-windows). */
export const SIB = 0.3;
/** Share of a part's own window spent un-seating. */
export const SEAT_SPLIT = 0.3;
/** Un-seat distance as a share of the part's own travel, upper bound. */
export const SEAT_MAX = 0.35;

/**
 * Per-part windows [start, end] inside the global k.
 *
 * `stagger` 1 is the full choreography, 0 is lockstep (every window is
 * [0, 1]) - the reduced-motion path and the proof that the choreography is
 * a superset of the old behaviour. `T` is the length of the whole sequence
 * in part-windows, which a caller can use to scale a play duration.
 */
export function schedule(assembly, { stagger = 1, lag = LAG, sib = SIB } = {}) {
  const parts = assembly.parts;
  const t = new Map();
  const byDepth = [...parts].sort((a, b) => (assembly.depth(a.id) - assembly.depth(b.id)) || (a.id < b.id ? -1 : 1));
  /* Sibling step levels: the highest step leaves first. */
  const levelOf = new Map();
  const kids = new Map();
  for (const p of parts) {
    if (p.parent == null) continue;
    if (!kids.has(p.parent)) kids.set(p.parent, []);
    kids.get(p.parent).push(p);
  }
  /* A part NESTED inside its parent (a tank in a tube) leaves only after
     every outer sibling has: it cannot come out through a panel that is
     still bolted on. The nested ones keep their own reverse-step order. */
  const nested = (q) => assembly.direction?.(q.id)?.kaynak === 'ic';
  for (const [, list] of kids) {
    const key = (q) => `${nested(q) ? 1 : 0}:${q.step ?? 1}`;
    const keys = [...new Set(list.map(key))].sort((a, b) => {
      const [na, sa] = a.split(':').map(Number), [nb, sb] = b.split(':').map(Number);
      return (na - nb) || (sb - sa);
    });
    for (const q of list) levelOf.set(q.id, keys.indexOf(key(q)));
  }
  let T = 1;
  for (const p of byDepth) {
    if (p.parent == null) { t.set(p.id, -lag); continue; }
    const parentRoot = assembly.byId(p.parent)?.parent == null;
    const base = parentRoot ? 0 : t.get(p.parent) + lag;
    const s = base + sib * (levelOf.get(p.id) || 0);
    t.set(p.id, s);
    T = Math.max(T, s + 1);
  }
  const s = clamp01(stagger);
  const win = new Map();
  for (const p of parts) {
    const a = p.parent == null ? 0 : s * (t.get(p.id) / T);
    win.set(p.id, { start: a, end: Math.min(1, a + (1 - s) + s / T) });
  }
  return { windows: win, T: s > 0 ? T : 1 };
}

/** Own progress of a part inside its window, raw (not eased). */
export function windowProgress(k, w) {
  const span = w.end - w.start;
  if (span <= 1e-9) return k >= w.end ? 1 : 0;
  return clamp01((k - w.start) / span);
}

/**
 * Un-seat, then travel: own-travel fraction at raw window progress u.
 * Both legs are smootherstep, so the part comes to a brief, deliberate rest
 * between them (velocity exactly zero at the junction) - the beat that
 * makes "it came loose, then it moved" legible. seatFrac 0 is plain ease.
 */
export function exitProfile(u, seatFrac = 0, split = SEAT_SPLIT) {
  const x = clamp01(u);
  if (!(seatFrac > 0) || split <= 0 || split >= 1) return ease(x);
  if (x <= split) return seatFrac * ease(x / split);
  return seatFrac + (1 - seatFrac) * ease((x - split) / (1 - split));
}

/** Un-seat share of every part's own travel. */
export const SEAT_SHARE = 0.2;

/**
 * Un-seat share of a part's own travel, from the assembly's exit record.
 *
 * The SAME share for every part, on purpose. It was first derived per part
 * (a fifth of the gap plus half the clearance), and on the orbiter that
 * let the bus, with a long un-seat leg, catch up with the radiator below
 * it, whose leg was short: two parts leaving the same way in the same
 * window must follow the same profile, or the one behind overtakes the one
 * in front. With one shared profile their spacing only ever grows.
 */
export function seatFraction(exit) {
  if (!exit || !(exit.travel > 0)) return 0;
  return Math.min(SEAT_MAX, SEAT_SHARE);
}

/**
 * The displayed pose at global k: id -> absolute offset [dx,dy,dz] in the
 * assembly frame, plus each part's own raw progress.
 *
 * In the 'assembly' mode offsets COMPOUND down the tree (a part rides on
 * its parent's current offset). The other modes are not hierarchical and
 * scale their absolute offset by the part's own progress, as before.
 */
export function poseAt(k, assembly, sched, { mode = 'assembly', unseat = true, full = null } = {}) {
  const off = new Map(), prog = new Map();
  const order = [...assembly.parts].sort((a, b) => (assembly.depth(a.id) - assembly.depth(b.id)) || (a.id < b.id ? -1 : 1));
  const abs = mode === 'assembly' ? null : (full || assembly.explode(1, { mode }));
  for (const p of order) {
    const w = sched.windows.get(p.id);
    const u = windowProgress(k, w);
    prog.set(p.id, u);
    if (abs) {
      const f = ease(u), o = abs.get(p.id) || [0, 0, 0];
      off.set(p.id, [o[0] * f, o[1] * f, o[2] * f]);
      continue;
    }
    if (p.parent == null) { off.set(p.id, [0, 0, 0]); continue; }
    const ex = assembly.exitOf(p.id);
    const f = exitProfile(u, unseat ? seatFraction(ex) : 0);
    const b = off.get(p.parent);
    off.set(p.id, [b[0] + ex.rel[0] * f, b[1] + ex.rel[1] * f, b[2] + ex.rel[2] * f]);
  }
  return { offsets: off, progress: prog };
}

/**
 * Selection pulse. One part only: two pulsing parts are two focal points,
 * which is none.
 */
export const PULSE_PERIOD = 2.2;
export const selectionPulse = (t, e0 = 1) =>
  e0 * (0.55 + 0.45 * Math.sin(TAU * t / PULSE_PERIOD));

export { TAU, clamp01 };
