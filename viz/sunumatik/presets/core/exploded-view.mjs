/* exploded-view.mjs — applies an assembly graph TO THE SCENE.
 * docs/exploded-view-plan.md §4.4, §5, §6, §7.
 *
 * `core/assembly.mjs` holds the model and never touches three; this file
 * writes that model onto three objects. The split is deliberate: every
 * explosion decision stays verifiable without a screen, and this file
 * only applies what was already decided.
 *
 * Four things live here:
 *   1. EXPLOSION — the pose comes from core/exploded-motion.mjs (pure in
 *      k: choreographed windows, un-seat beat); the global k is slewed
 *      (steady tempo, accel-limited, no overshoot). Nested scene nodes are
 *      placed in the assembly frame. Dashed TRACE lines mark each seat.
 *   2. CALLOUT LABELS — selection is an INFORMATION rule (printing every
 *      label leaves none of them readable). Labels never sit on the body:
 *      they go to two gutters, are packed by their MEASURED height, and
 *      each one is tied to its part by a numbered balloon and a leader.
 *   3. SUBASSEMBLY FOCUS — explode one subtree alone; the rest dims out.
 *   4. SECTION — cut the body with a plane normal to a chosen axis.
 */

import * as MOTION from './exploded-motion.mjs';

const DEG = Math.PI / 180;

/** Compact engineering mass: 1240 -> "1.24 t", 17 -> "17.0 kg", 0.42 -> "420 g". */
export function massText(kg, estimated = false) {
  if (!Number.isFinite(kg) || kg === 0) return estimated ? '~0 kg' : '0 kg';
  const pre = estimated ? '~' : '';
  if (kg >= 1000) return `${pre}${(kg / 1000).toFixed(kg >= 10000 ? 1 : 2)} t`;
  if (kg >= 1) return `${pre}${kg >= 100 ? Math.round(kg) : kg.toFixed(1)} kg`;
  return `${pre}${Math.round(kg * 1000)} g`;
}

/**
 * Subassembly focus: which parts stay lit when one is focused.
 *
 * The focused part, everything mounted ON it, and the chain it hangs from.
 * The chain is included deliberately - a sub-assembly shown with no context
 * is a part the reader cannot place on the object.
 *
 * Pure on purpose: the rule is the thing worth testing, and testing it
 * should not need a renderer.
 *
 * @returns Set of ids, or null when nothing is focused.
 */
export function focusSet(assembly, focusId) {
  if (!focusId || !assembly.byId?.(focusId)) return null;
  const lit = new Set(assembly.subtree(focusId).map(p => p.id));
  for (const p of assembly.chain(focusId)) lit.add(p.id);
  return lit;
}

/**
 * Slewed approach of the global explode level: accelerate, cruise, brake.
 *
 * The first-order follower this replaced (e <- e(1+wt)e^-wt) spends most
 * of a transition in its exponential tail: with the per-part windows of
 * the choreography, the first parts shot off and the last ones crawled in.
 * A slew moves k at a steady rate with limited acceleration and brakes
 * exactly onto the target (braking distance v^2/2a), so every part's own
 * smootherstep window plays at the same tempo and nothing overshoots.
 */
export function slewStep(x, v, target, dt, { vmax = 0.4, amax = 1.6 } = {}) {
  const e = target - x;
  if (Math.abs(e) < 1e-6 && Math.abs(v) < 1e-4) return { x: target, v: 0 };
  const want = Math.sign(e) * Math.min(vmax, Math.sqrt(2 * amax * Math.abs(e)));
  const dv = Math.max(-amax * dt, Math.min(amax * dt, want - v));
  let nv = v + dv;
  let nx = x + nv * dt;
  /* Never past the target: an exploded part must not overshoot its seat. */
  if ((target - nx) * e <= 0) { nx = target; nv = 0; }
  return { x: nx, v: nv };
}

/**
 * Binds an assembly to the scene.
 *
 * nodes: id -> THREE.Object3D (the part's own group; its pose at bind time
 *        is the ASSEMBLED pose that explosion offsets are added to)
 * opts.frame: the Object3D whose LOCAL space the assembly's pos/size are in.
 *        Needed when part nodes are NESTED in each other (scene-derived
 *        bodies): a child then inherits its parent's motion, and the view
 *        places it in world space so the compounding is not applied twice.
 *        Omitted: detected (root part node if it contains the others, else
 *        the root node's parent); flat hierarchies behave exactly as before.
 * opts.labelHost: DOM layer labels are drawn into (no layer -> no labels)
 * opts.traces: dashed centre lines from each part's seat to where it is
 */
export function createExplodedView(THREE, assembly, nodes, {
  labelHost = null, camera = null, renderer = null,
  labelRule = null, omega = 6, maxLabels = 12, inset = { top: 0, bottom: 0 },
  motion = {}, frame = undefined, traces = false, traceColor = 0x9aa8bd,
} = {}) {
  /* Motion settings. `stagger: 0` (or the legacy `spread: 0`) and
     `aMaxDeg: 0` give the lockstep, attitude-free motion the
     reduced-motion path uses. */
  const MO = {
    stagger: motion.stagger ?? (motion.spread === 0 ? 0 : 1),
    aMaxDeg: motion.aMaxDeg ?? MOTION.A_MAX_DEG,
    /* Off by default: at 0.18 (and still at 0.07) a dark body in transit
       read as a BLUE body in a still, which a technical drawing must not
       do. A caller can turn it back on. */
    glint: motion.glint ?? 0,
    pulse: motion.pulse ?? 0.55,
    unseat: motion.unseat ?? true,
    /* Seconds for a full 0 -> 1 sweep; the choreography's own length sets
       the default, so a deep launch vehicle is not rushed. */
    duration: motion.duration ?? null,
  };
  const sched = MOTION.schedule(assembly, { stagger: MO.stagger });
  const sweep = MO.duration ?? Math.max(2.4, Math.min(5.2, 0.85 * sched.T + 0.6));
  /* Legacy omega: a large value (the old reduced-motion setting was 40)
     still means "get there at once". */
  const SLEW = omega >= 30 ? { vmax: 1e3, amax: 1e5 } : { vmax: 1 / sweep, amax: 4 / sweep };

  /* -- frame ------------------------------------------------------------ */
  const rootNode = nodes.get(assembly.root.id) || null;
  const nodeSet = new Set([...nodes.values()].filter(Boolean));
  const containsOthers = (o) => { let found = false; o?.traverse?.(c => { if (c !== o && nodeSet.has(c)) found = true; }); return found; };
  let F = frame;
  if (F === undefined) {
    const nested = [...nodeSet].some(n => { let p = n.parent; while (p) { if (nodeSet.has(p)) return true; p = p.parent; } return false; });
    F = !nested ? null : (rootNode && containsOthers(rootNode) ? rootNode : rootNode?.parent ?? null);
  }
  const FR = F || rootNode?.parent || null;      // the frame traces/envelope use
  FR?.updateMatrixWorld?.(true);

  const base = new Map();
  const baseQuat = new Map();
  const baseFramePos = new Map();
  const baseFrameQuat = new Map();
  const qF = new THREE.Quaternion(), qN = new THREE.Quaternion();
  if (F) F.getWorldQuaternion(qF);
  for (const [id, n] of nodes) {
    if (!n) continue;
    base.set(id, n.position.clone());
    baseQuat.set(id, n.quaternion.clone());
    if (F && n !== F) {
      const w = n.getWorldPosition(new THREE.Vector3());
      baseFramePos.set(id, F.worldToLocal(w));
      n.getWorldQuaternion(qN);
      baseFrameQuat.set(id, qF.clone().invert().multiply(qN));
    }
  }
  /* Nodes in tree order, so a parent is placed before its children. */
  const treeDepth = (o) => { let d = 0; while (o.parent) { d++; o = o.parent; } return d; };
  const order = assembly.parts.filter(p => nodes.get(p.id))
    .sort((a, b) => treeDepth(nodes.get(a.id)) - treeDepth(nodes.get(b.id)));

  let fullOffsets = null;
  let fullMode = null;
  let pose = null;
  const motionOf = new Map();
  for (const q of assembly.parts) {
    const dir = assembly.direction(q.id)?.dir || [0, 0, 1];
    const sizeMax = q.size ? Math.max(...q.size) : 0;
    motionOf.set(q.id, {
      dir, amplitude: MOTION.attitudeAmplitude(sizeMax, assembly.gabari, MO.aMaxDeg),
      axis: MOTION.attitudeAxis(dir, q.id),
    });
  }

  const scratchQ = new THREE.Quaternion();
  const scratchAxis = new THREE.Vector3();
  const wv = new THREE.Vector3();
  let clock = 0;

  /* Emissive is written through a LAZY per-mesh clone. Materials are
     shared between parts in every builder in this repo, so writing
     emissive straight onto them would light up unrelated parts - a bleed
     that is invisible until two parts happen to share one material. */
  function emissiveOf(node, colour, strength) {
    node.traverse(o => {
      if (!o.isMesh || !o.material || Array.isArray(o.material)) return;
      if (!o.userData.__xvMat) {
        o.userData.__xvMat = o.material.clone();
        o.userData.__xvBase = o.material;
        if (o.userData.__xvMat.emissive) o.userData.__xvEmissive = o.userData.__xvMat.emissive.clone();
      }
      const m = o.userData.__xvMat;
      if (!m.emissive) return;
      if (strength <= 0) { o.material = o.userData.__xvBase; return; }
      o.material = m;
      m.emissive.copy(o.userData.__xvEmissive).lerp(colour, 1);
      m.emissiveIntensity = strength;
    });
  }
  const GLOW = new THREE.Color(0xc9a35c);
  const SPEED = new THREE.Color(0x9fc4ef);
  const lit = new Set();

  const state = {
    k: 0, kTarget: 0, kVel: 0, mode: 'assembly',
    step: null,              // null = show everything
    callout: null,           // subtree id to isolate
    selected: null,
    focus: null,
    hover: null,
    section: null,           // { axis:'x'|'y'|'z', at: m, side: 1|-1 }
  };

  const v = new THREE.Vector3();
  const labels = [];         // { el, num, name, spec }
  const leaders = [];        // one SVG group per label: line + dot + balloon
  /* Leaders live in one SVG layer: polylines there are cheap and stay
     crisp at any device pixel ratio, unlike canvas or DOM borders. */
  let svg = null;
  if (labelHost) {
    svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'xv-leaders');
    svg.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible';
    labelHost.appendChild(svg);
  }
  const leaderGroup = new THREE.Group();
  leaderGroup.name = 'exploded-leaders';

  /* -- trace lines --------------------------------------------------------
     The exploded-drawing convention: a thin dashed centre line from where a
     part SEATS on its parent to where it now is. It is what lets a reader
     put the drawing back together in their head. One LineSegments for the
     whole object, in the assembly frame, so it costs one draw call. */
  let traceLines = null;
  const traceIds = assembly.parts.filter(p => p.parent != null && !p.wet).map(p => p.id);
  if (traces && FR) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(traceIds.length * 6), 3));
    const dash = Math.max(assembly.gabari * 0.011, 1e-3);
    const mat = new THREE.LineDashedMaterial({
      color: traceColor, dashSize: dash, gapSize: dash * 0.8,
      transparent: true, opacity: 0, depthWrite: false,
    });
    traceLines = new THREE.LineSegments(g, mat);
    traceLines.name = 'exploded-traces';
    traceLines.frustumCulled = false;
    traceLines.renderOrder = 2;
    traceLines.raycast = () => {};            // never steals a pick
    FR.add(traceLines);
  }
  function updateTraces() {
    if (!traceLines || !pose) return;
    const a = traceLines.geometry.attributes.position.array;
    let i = 0;
    for (const id of traceIds) {
      const p = assembly.byId(id);
      const o = pose.offsets.get(id), po = pose.offsets.get(p.parent);
      const visible = nodes.get(id)?.visible !== false;
      const c = p.pos || [0, 0, 0];
      const s0 = visible ? [c[0] + po[0], c[1] + po[1], c[2] + po[2]] : c;
      const s1 = visible ? [c[0] + o[0], c[1] + o[1], c[2] + o[2]] : c;
      a[i++] = s0[0]; a[i++] = s0[1]; a[i++] = s0[2];
      a[i++] = s1[0]; a[i++] = s1[1]; a[i++] = s1[2];
    }
    traceLines.geometry.attributes.position.needsUpdate = true;
    traceLines.computeLineDistances();
    /* Fade in as parts separate; a line under 4 % of the travel is noise. */
    const fade = MOTION.ease(Math.min(1, Math.max(0, (state.k - 0.04) / 0.3)));
    traceLines.material.opacity = 0.55 * fade;
    /* Side by side: a seat line from the assembled spot to a board cell
       crosses the whole board and says nothing about the joint. */
    traceLines.visible = fade > 0.002 && state.mode !== 'lineup';
  }

  /* -- section plane --------------------------------------------------- */
  const sectionPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
  function applySection() {
    if (!renderer) return;
    if (!state.section) { renderer.clippingPlanes = []; return; }
    const n = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }[state.section.axis] || [0, 0, 1];
    const side = state.section.side ?? -1;
    sectionPlane.normal.set(n[0] * side, n[1] * side, n[2] * side);
    sectionPlane.constant = state.section.at * (side > 0 ? -1 : 1);
    renderer.localClippingEnabled = true;
    renderer.clippingPlanes = [sectionPlane];
  }

  /* -- visibility ------------------------------------------------------ */
  function isVisible(p) {
    if (state.step !== null && (p.step ?? 1) > state.step) return false;
    if (state.callout) {
      const sub = new Set(assembly.subtree(state.callout).map(q => q.id));
      return sub.has(p.id);
    }
    return true;
  }
  /* The lit set is recomputed only when the focus changes, not per frame. */
  let odakKume = null;
  /* Dimmed by the step walk-through, or by being outside a focused
     subassembly. Dimmed rather than HIDDEN (which is what setCallout
     does): a part you cannot see teaches nothing about where the focused
     one sits. */
  const isDimmed = (p) => (state.step !== null && (p.step ?? 1) < state.step)
    || (odakKume ? !odakKume.has(p.id) : false);

  /* -- placement ------------------------------------------------------- */
  const tmpQ = new THREE.Quaternion(), tmpQ2 = new THREE.Quaternion();
  function place(n, id, o, rollQ) {
    if (n === F) return;                        // the frame itself is the reference
    if (!F) {
      /* Flat hierarchy: offsets are in the node's parent space. */
      const b = base.get(id);
      n.position.set(b.x + o[0], b.y + o[1], b.z + o[2]);
      if (rollQ) n.quaternion.copy(baseQuat.get(id)).premultiply(rollQ);
      else if (!n.quaternion.equals(baseQuat.get(id))) n.quaternion.copy(baseQuat.get(id));
      return;
    }
    const bp = baseFramePos.get(id);
    if (n.parent === F) {
      n.position.set(bp.x + o[0], bp.y + o[1], bp.z + o[2]);
      if (rollQ) n.quaternion.copy(baseFrameQuat.get(id)).premultiply(rollQ);
      else n.quaternion.copy(baseQuat.get(id));
      return;
    }
    /* Nested: the target is in the frame; the node's parent has already
       been placed this frame (tree order), so its world matrix is current. */
    wv.set(bp.x + o[0], bp.y + o[1], bp.z + o[2]);
    F.localToWorld(wv);
    n.parent.updateWorldMatrix(true, false);
    n.parent.worldToLocal(wv);
    n.position.copy(wv);
    F.getWorldQuaternion(tmpQ);
    tmpQ2.copy(baseFrameQuat.get(id));
    if (rollQ) tmpQ2.premultiply(rollQ);
    tmpQ.multiply(tmpQ2);                        // desired world orientation
    n.parent.getWorldQuaternion(tmpQ2);
    n.quaternion.copy(tmpQ2.invert().multiply(tmpQ));
  }

  /* -- lineup board plane ---------------------------------------------- */
  /* The side-by-side board faces the camera AS IT IS when the mode is
     chosen: the camera's right and up, carried into the assembly frame.
     Without a camera the assembly's own plane is used (pure, testable). */
  function panoDuzlemi() {
    if (!camera) return assembly.lineupPlane();
    camera.updateMatrixWorld?.();
    const r = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()));
    const u = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.getWorldQuaternion(new THREE.Quaternion()));
    if (FR) {
      const qi = FR.getWorldQuaternion(new THREE.Quaternion()).invert();
      r.applyQuaternion(qi); u.applyQuaternion(qi);
    }
    const W = renderer?.domElement?.clientWidth || 16, H = renderer?.domElement?.clientHeight || 10;
    return { sag: r.toArray(), ust: u.toArray(), oran: Math.max(0.8, Math.min(2.4, W / Math.max(1, H))) };
  }

  /* -- apply ----------------------------------------------------------- */
  function apply() {
    const source = state.callout ? assembly.subtree(state.callout) : assembly.parts;
    const set = new Set(source.map(p => p.id));
    if (fullMode !== state.mode) {
      fullOffsets = state.mode === 'assembly' ? null
        : state.mode === 'lineup' ? assembly.explode(1, { mode: 'lineup', ...panoDuzlemi() })
        : assembly.explode(1, { mode: state.mode });
      fullMode = state.mode;
    }
    pose = MOTION.poseAt(state.k, assembly, sched, { mode: state.mode, unseat: MO.unseat, full: fullOffsets });
    for (const p of order) {
      const n = nodes.get(p.id);
      /* Side by side: a ground root (the 62 m pad under a base) is not a part
         on the board - left in place it covered the middle of the board and
         hid the modules laid out behind it (measured: 100 % occluded). */
      const yerZemin = state.mode === 'lineup' && assembly.ground && p.parent == null;
      const vis = !yerZemin && isVisible(p) && (!state.callout || set.has(p.id));
      n.visible = vis;
      if (!vis) continue;
      const mo = motionOf.get(p.id);
      const u = pose.progress.get(p.id) ?? 0;
      const o = pose.offsets.get(p.id) || [0, 0, 0];
      /* Separation attitude rides ON TOP of the declared pose as a
         quaternion, peaking mid-travel and exactly zero on arrival. Never
         Euler: the order silently reinterprets which way "outward" means,
         which already cost a day in hab-build. */
      const angle = p.parent == null ? 0 : mo.amplitude * Math.sin(Math.PI * MOTION.ease(u));
      let rollQ = null;
      if (Math.abs(angle) > 1e-9) {
        scratchAxis.set(mo.axis[0], mo.axis[1], mo.axis[2]);
        rollQ = scratchQ.setFromAxisAngle(scratchAxis, angle);
      }
      place(n, p.id, o, rollQ);
      /* Travel glint: brightness tracks the part's own motion, so it marks
         something real rather than running off a timer. Off at both ends. */
      const glint = MO.glint > 0 && p.id !== state.selected && p.parent != null
        ? Math.sin(Math.PI * u) * MO.glint : 0;
      if (glint > 0.002) { emissiveOf(n, SPEED, glint); lit.add(p.id); }
      else if (lit.has(p.id) && p.id !== state.selected) { emissiveOf(n, SPEED, 0); lit.delete(p.id); }
      const dim = isDimmed(p);
      n.traverse(o2 => {
        if (!o2.isMesh || !o2.material) return;
        const mm = Array.isArray(o2.material) ? o2.material : [o2.material];
        for (const m of mm) {
          if (m.userData.__opacity === undefined) m.userData.__opacity = m.opacity ?? 1;
          const want = dim ? m.userData.__opacity * 0.22 : m.userData.__opacity;
          if (m.opacity !== want) { m.opacity = want; m.transparent = want < 1; }
        }
      });
    }
    updateTraces();
  }

  /** Part centre at the current pose, in WORLD space (label anchor). */
  function partCentreWorld(p, out) {
    const o = pose?.offsets.get(p.id) || [0, 0, 0];
    const c = p.pos || [0, 0, 0];
    out.set(c[0] + o[0], c[1] + o[1], c[2] + o[2]);
    if (FR) return FR.localToWorld(out);
    return nodes.get(p.id).getWorldPosition(out);
  }

  /**
   * World-space corners of every part's box at explode level k (default:
   * the level on screen), from the declared boxes and the pure pose - so
   * the camera can frame where the parts ARE, or where they are about to
   * be, without reading back world matrices mid-animation.
   *
   * Points, not one box: an exploded object is mostly empty space (a cross
   * of wings and a column of decks), and the corners of its bounding box
   * project far outside anything that is actually there. Fitting the box
   * left the exploded satellite at a fifth of the stage.
   */
  function envelopePoints(k = state.k, { ids = null } = {}) {
    const out = [];
    const ps = k === state.k && pose ? pose
      : MOTION.poseAt(k, assembly, sched, { mode: state.mode, unseat: MO.unseat, full: fullOffsets });
    const pick = ids ? new Set(ids) : null;
    for (const p of assembly.parts) {
      if ((p.sentetik && !p.govde) || p.wet || !p.size) continue;
      if (pick && !pick.has(p.id)) continue;
      /* Ground (a 62 m pad under a base) is not what the reader looks at:
         framing it shrank the lifted modules to specks. It may crop. */
      if (!pick && assembly.ground && p.parent == null) continue;
      const n = nodes.get(p.id);
      if (n && !n.visible) continue;
      const o = ps.offsets.get(p.id) || [0, 0, 0];
      const pc = p.pos || [0, 0, 0];
      for (let sx = -1; sx <= 1; sx += 2) for (let sy = -1; sy <= 1; sy += 2) for (let sz = -1; sz <= 1; sz += 2) {
        const c = new THREE.Vector3(pc[0] + o[0] + sx * p.size[0] / 2, pc[1] + o[1] + sy * p.size[1] / 2, pc[2] + o[2] + sz * p.size[2] / 2);
        if (FR) FR.localToWorld(c);
        out.push(c);
      }
    }
    return out;
  }
  /** World box of the same (carries `.points` for a tight camera fit). */
  function envelope(k = state.k, opts = {}) {
    const pts = envelopePoints(k, opts);
    const box = new THREE.Box3().setFromPoints(pts);
    box.points = pts;
    return box;
  }

  /* -- labels -----------------------------------------------------------
     Gutter width and label count are NOT fixed: on a narrow stage two
     128 px gutters ate two thirds of the width. Both fall out of the
     available box. */
  const gutterWidth = (w) => Math.max(92, Math.min(164, w * 0.26));
  /* A narrow stage cannot carry twelve two-line cards: at 364 px the
     gutters took both sides and names wrapped to four lines each. Below
     the threshold the layer switches to COMPACT - fewer labels, name
     only, no spec line - because a label that cannot be read is worse
     than no label. */
  const COMPACT_BELOW = 560;

  function pickLabels() {
    if (!labelHost) return [];
    if (labelRule) return assembly.parts.filter(p => nodes.get(p.id)?.visible && labelRule(p, state));
    /* Default rule. Printing every label leaves none of them readable, so
       this selects: the current step's parts in step mode, everything in
       a focused subassembly, otherwise the parts that carry the most of
       the object - by size or by mass. The selected part always wins. */
    const big = assembly.gabari * 0.09;
    return assembly.parts.filter(p => {
      const n = nodes.get(p.id);
      if (!n || !n.visible) return false;
      if (p.id === state.selected) return true;
      /* Inside a focus, the subassembly IS the subject: label all of it
         and nothing else, instead of ranking by size across the whole
         object and labelling parts the reader is not looking at. */
      if (odakKume) return odakKume.has(p.id);
      if (state.step !== null) return (p.step ?? 1) === state.step;
      if (state.callout) return true;
      const bySize = p.size ? Math.max(...p.size) >= big : false;
      const byMass = (p.massKg ?? 0) >= 12;
      return bySize || byMass;
    });
  }

  /** One label = a numbered balloon on the part + a card in the gutter. */
  function makeLabel() {
    const el = document.createElement('div');
    el.className = 'xv-label';
    const num = document.createElement('span');
    num.className = 'xv-label__num';
    const text = document.createElement('span');
    text.className = 'xv-label__text';
    const name = document.createElement('span');
    name.className = 'xv-label__name';
    const spec = document.createElement('span');
    spec.className = 'xv-label__spec';
    text.append(name, spec);
    el.append(num, text);
    labelHost.appendChild(el);
    return { el, num, name, spec };
  }

  function makeLeader() {
    const ns = 'http://www.w3.org/2000/svg';
    const g = document.createElementNS(ns, 'g');
    g.setAttribute('class', 'xv-leader');
    const line = document.createElementNS(ns, 'polyline');
    const dot = document.createElementNS(ns, 'circle');
    dot.setAttribute('r', '2.6');
    const ring = document.createElementNS(ns, 'circle');
    ring.setAttribute('r', '8.5');
    ring.setAttribute('class', 'xv-leader__balloon');
    const tag = document.createElementNS(ns, 'text');
    tag.setAttribute('class', 'xv-leader__tag');
    tag.setAttribute('text-anchor', 'middle');
    tag.setAttribute('dy', '3.4');
    g.append(line, dot, ring, tag);
    svg.appendChild(g);
    return { g, line, dot, ring, tag };
  }

  /* -- the body, on screen ------------------------------------------------
     What a leader must not cut across: the projected box of every compact
     part (a part longer than 35 % of the diagonal - a wing - is not body).
     A leader to a part outside it goes around it; a leader to a part inside
     it must come from that part's own side, never across the middle. A
     ground root (a pad) is not a body. */
  let labelRouting = true;
  const labelStats = { total: 0, crossings: 0, inside: 0, body: null };
  const insideRect = (r, x, y) => x > r.x0 && x < r.x1 && y > r.y0 && y < r.y1;
  function segHits(r, x0, y0, x1, y1) {
    /* Liang-Barsky against the rectangle shrunk by 1 px. */
    let t0 = 0, t1 = 1;
    const dx = x1 - x0, dy = y1 - y0;
    const lim = [[-dx, x0 - (r.x0 + 1)], [dx, (r.x1 - 1) - x0], [-dy, y0 - (r.y0 + 1)], [dy, (r.y1 - 1) - y0]];
    for (const [p, q] of lim) {
      if (Math.abs(p) < 1e-12) { if (q < 0) return false; continue; }
      const u = q / p;
      if (p < 0) { if (u > t1) return false; if (u > t0) t0 = u; } else { if (u < t0) return false; if (u < t1) t1 = u; }
    }
    return t1 - t0 > 1e-6;
  }
  /** Screen rectangle of one part at the current pose. */
  function partRect(p, box) {
    if (!p.size || !camera || !pose) return null;
    const o = pose.offsets.get(p.id) || [0, 0, 0], pc = p.pos || [0, 0, 0];
    const c = new THREE.Vector3();
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let sx = -1; sx <= 1; sx += 2) for (let sy = -1; sy <= 1; sy += 2) for (let sz = -1; sz <= 1; sz += 2) {
      c.set(pc[0] + o[0] + sx * p.size[0] / 2, pc[1] + o[1] + sy * p.size[1] / 2, pc[2] + o[2] + sz * p.size[2] / 2);
      if (FR) FR.localToWorld(c);
      c.project(camera);
      const x = (c.x * .5 + .5) * box.width, y = (-c.y * .5 + .5) * box.height;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    return { x0, y0, x1, y1 };
  }
  function bodyRect(box) {
    if (assembly.ground || !camera || !pose) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, n = 0;
    const c = new THREE.Vector3();
    for (const p of assembly.parts) {
      if (p.wet || !p.size || (p.sentetik && !p.govde)) continue;
      const nd = nodes.get(p.id);
      if (nd && !nd.visible) continue;
      const o = pose.offsets.get(p.id) || [0, 0, 0];
      if (Math.max(...p.size) > assembly.gabari * 0.35) continue;    // a wing is not the body
      const pc = p.pos || [0, 0, 0];
      for (let sx = -1; sx <= 1; sx += 2) for (let sy = -1; sy <= 1; sy += 2) for (let sz = -1; sz <= 1; sz += 2) {
        c.set(pc[0] + o[0] + sx * p.size[0] / 2, pc[1] + o[1] + sy * p.size[1] / 2, pc[2] + o[2] + sz * p.size[2] / 2);
        if (FR) FR.localToWorld(c);
        c.project(camera);
        const x = (c.x * .5 + .5) * box.width, y = (-c.y * .5 + .5) * box.height;
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); n++;
      }
    }
    return n ? { x0, y0, x1, y1 } : null;
  }

  function drawLabels() {
    if (!labelHost || !camera || !svg) return;
    /* Labels come in AFTER the parts arrive, not while they fly: a card
       chasing a moving part is noise. Globally they fade in over the back
       half of the slider, and each one waits for its own part to land. */
    const global = MOTION.ease((state.k - 0.42) / 0.36);
    if (global < 0.01) {
      for (const l of labels) l.el.style.display = 'none';
      svg.style.display = 'none';
      legendOff();
      return;
    }
    svg.style.display = '';
    if (state.mode === 'lineup') return drawLineupLabels(global);
    legendOff();
    for (const L of leaders) if (L.g.style.display === 'none') L.g.style.display = '';
    for (const L of labels) { L.el.classList.remove('xv-label--under', 'xv-label--tag'); L.el.title = ''; }

    const box = labelHost.getBoundingClientRect();
    svg.setAttribute('viewBox', `0 0 ${box.width} ${box.height}`);
    const GUTTER = gutterWidth(box.width);
    const compact = box.width < COMPACT_BELOW;
    /* Usable band: the host may sit under a caption or a toolbar, and a
       label packed into that band would be unreadable. */
    const yTop = (inset.top ?? 0) + 10;
    const yBottom = box.height - (inset.bottom ?? 0) - 10;

    /* 1) Project candidates to screen. */
    const cand = [];
    for (const p of pickLabels()) {
      /* Anchored on the part's box CENTRE at the current pose. The node
         origin is often a joint pivot (scene-derived bodies), and a leader
         ending on a hinge point off the part reads as pointing at nothing. */
      partCentreWorld(p, v).project(camera);
      if (v.z >= 1) continue;
      const x = (v.x * .5 + .5) * box.width, y = (-v.y * .5 + .5) * box.height;
      if (x < -40 || x > box.width + 40 || y < -40 || y > box.height + 40) continue;
      const u = p.parent == null ? 1 : (pose?.progress.get(p.id) ?? 0);
      const a = global * MOTION.ease((u - 0.72) / 0.28);
      const r = labelRouting ? partRect(p, box) : null;
      cand.push({ p, hx: x, hy: y, a, r });
    }

    /* 2) Hard cap. This is a legibility rule, not a space one: the parts
          that explain the object are the big and heavy ones, plus
          whatever the reader just clicked. */
    const rowH = compact ? 30 : 46;
    const fits = Math.max(4, Math.floor((yBottom - yTop) / rowH) * 2);
    const cap = Math.min(compact ? 8 : maxLabels, fits);
    if (cand.length > cap) {
      const score = (a) => (a.p.id === state.selected ? 1e9 : 0)
        + (a.p.size ? Math.max(...a.p.size) : 0) * 1000 + (a.p.massKg ?? 0);
      cand.sort((a, b) => score(b) - score(a));
      cand.length = cap;
    }

    /* 3) Balance the gutters. "Whichever half of the screen the part is
          on" was a bad rule: when the body sat right of centre, sixteen
          labels piled into the right gutter and overflowed while the left
          stayed empty. Sorting by screen x and splitting down the middle
          keeps each gutter at half and each label on its own side. */
    cand.sort((a, b) => a.hx - b.hx);
    const bodyR = bodyRect(box);
    const body = labelRouting ? bodyR : null;
    let cut = Math.ceil(cand.length / 2);
    if (body) {
      /* Side by the part's place relative to the BODY, not the median:
         a leader from the right gutter to a part on the left of the bus
         ran straight across the bus. Overflow (more than a gutter holds)
         moves the parts nearest the body's centre line across. */
      const cx = (body.x0 + body.x1) / 2;
      const per = Math.max(2, Math.floor((yBottom - yTop) / rowH));
      cut = cand.filter(a => a.hx < cx).length;
      cut = Math.min(Math.max(cut, cand.length - per), per);
    }
    const groups = [
      { list: cand.slice(0, cut), x: 12, left: true },
      { list: cand.slice(cut), x: box.width - GUTTER - 12, left: false },
    ];
    /* The dot sits on the part's NEAR side (toward its gutter), a fifth of
       the way in, not at its centre: a leader that runs to the middle of a
       part has already crossed whatever lies between that part's edge and
       its centre. */
    if (labelRouting) {
      for (const g of groups) for (const a of g.list) {
        if (!a.r) continue;
        const w = a.r.x1 - a.r.x0;
        a.hx = g.left ? a.r.x0 + Math.min(w * 0.2, 18) : a.r.x1 - Math.min(w * 0.2, 18);
      }
    }

    /* 4) Build the DOM pool BEFORE packing: vertical packing has to know
          each label's real height, and a label that wraps to two lines
          does not fit a one-line slot. */
    const flat = [...groups[0].list, ...groups[1].list];
    while (labels.length > flat.length) labels.pop().el.remove();
    while (labels.length < flat.length) labels.push(makeLabel());
    while (leaders.length > flat.length) leaders.pop().g.remove();
    while (leaders.length < flat.length) leaders.push(makeLeader());

    flat.forEach((q, i) => {
      const L = labels[i];
      const p = q.p;
      L.el.style.display = '';
      L.el.style.maxWidth = `${GUTTER}px`;
      L.el.classList.toggle('xv-label--right', i >= cut);
      L.el.classList.toggle('xv-label--selected', p.id === state.selected);
      L.el.classList.toggle('xv-label--estimated', Boolean(p.tahmini));
      L.el.classList.toggle('xv-label--compact', compact);
      const num = String(i + 1).padStart(2, '0');
      if (L.num.textContent !== num) L.num.textContent = num;
      const name = dilde(p.ad || p.id);
      if (L.name.textContent !== name) L.name.textContent = name;
      /* The spec line carries the one number that matters at a glance,
         and says out loud when that number is an estimate. */
      const bits = [];
      if (p.tech?.no) bits.push(p.tech.no);
      /* 0 kg iki anlam taşır: yerinde üretilen parça (ISRU: fırlatma kütlesi gerçekten 0) ya da kütlesi bilinmeyen
         sentetik gövde (tahmini). İlki açıkça söylenir, ikincisi hiç yazılmaz - "0 kg" eksik veri gibi okunuyordu. */
      if (Number.isFinite(p.massKg) && p.massKg > 0) bits.push(massText(p.massKg * (p.qty ?? 1), p.tahmini));
      else if (p.massKg === 0 && !p.tahmini) bits.push(typeof document !== 'undefined' && (document.documentElement.lang || 'tr').startsWith('en') ? 'made on site · 0 launched' : 'yerinde üretim · 0 fırlatılan');
      if (p.qty > 1) bits.push(`x${p.qty}`);
      const spec = dilde(bits.join('   '));
      if (L.spec.textContent !== spec) L.spec.textContent = spec;
      q.__el = L.el;
      q.__num = num;
      /* measured AT the column it will sit in: left from the previous frame changes the free width,
         so a spec line that wraps there ("centrifugal compressor") was packed as one line and overlapped
         the card below (rotorcraft_blocks: 10 over 12) */
      L.el.style.left = `${(i >= cut ? groups[1] : groups[0]).x}px`;
      q.__h = L.el.offsetHeight || 30;      // MEASURED height
    });

    /* 5) Vertical packing: start at the projected y, push overlaps down,
          lift the whole column if it runs off the bottom, then re-seat
          anything that ran off the top. */
    const GAP = 7;
    const placed = [];
    for (const g of groups) {
      const n = g.list.length;
      if (!n) continue;
      g.list.sort((a, b) => a.hy - b.hy);
      const y = g.list.map(a => a.hy);
      for (let i = 1; i < n; i++) {
        const min = y[i - 1] + (g.list[i - 1].__h + g.list[i].__h) / 2 + GAP;
        if (y[i] < min) y[i] = min;
      }
      const bottom = yBottom - g.list[n - 1].__h / 2;
      const over = y[n - 1] - bottom;
      if (over > 0) for (let i = 0; i < n; i++) y[i] -= over;
      let top = yTop + g.list[0].__h / 2;
      for (let i = 0; i < n; i++) {
        if (y[i] < top) y[i] = top;
        top = y[i] + (g.list[i].__h + (g.list[i + 1]?.__h ?? 0)) / 2 + GAP;
      }
      g.list.forEach((a, i) => placed.push({ ...a, x: g.x, y: y[i], left: g.left }));
    }

    /* 6) Place and draw. The leader leaves the label's INNER edge, makes
          a short shoulder, then runs to a dot on the part - the shoulder
          is what keeps crossing leaders readable, and the numbered
          balloon is what ties a line to its card when they do cross. */
    labelStats.total = placed.length; labelStats.crossings = 0; labelStats.inside = 0;
    labelStats.body = bodyR ? [bodyR.x0, bodyR.y0, bodyR.x1, bodyR.y1].map(v => Math.round(v)) : null;
    for (const q of placed) {
      const el = q.__el;
      el.style.left = `${q.x}px`;
      el.style.top = `${q.y}px`;
      const i = labels.findIndex(t => t.el === el);
      const ux = q.left ? q.x + el.offsetWidth + 3 : q.x - 3;
      const shoulder = q.left ? ux + 14 : ux - 14;
      const bx = q.hx + (q.left ? -13 : 13);
      const L = leaders[i];
      let pts = [[ux, q.y], [shoulder, q.y], [bx, q.hy]];
      if (body && !insideRect(body, bx, q.hy) && segHits(body, shoulder, q.y, bx, q.hy)) {
        /* Around the body, not through it: along its near edge to the top
           or bottom (whichever side the part is on), across, then in. */
        const pad = 7;
        const wy = q.hy < (body.y0 + body.y1) / 2 ? body.y0 - pad : body.y1 + pad;
        const ex = q.left ? body.x0 - pad : body.x1 + pad;
        const fx = Math.min(Math.max(bx, body.x0 - pad), body.x1 + pad);
        pts = [[ux, q.y], [shoulder, q.y], [ex, wy], [fx, wy], [bx, q.hy]];
      }
      L.line.setAttribute('points', pts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' '));
      if (bodyR) {
        let hit = false;
        if (!insideRect(bodyR, bx, q.hy)) for (let s = 0; s < pts.length - 1; s++) if (segHits(bodyR, ...pts[s], ...pts[s + 1])) hit = true;
        /* A part INSIDE the body is reached from its own side: a leader
           from the left gutter to the right half of the bus has crossed
           the bus to get there. */
        if (insideRect(bodyR, q.hx, q.hy)) {
          labelStats.inside++;
          const cxb = (bodyR.x0 + bodyR.x1) / 2;
          if (q.left ? q.hx > cxb : q.hx < cxb) hit = true;
        }
        if (hit) labelStats.crossings++;
      }
      L.dot.setAttribute('cx', String(q.hx));
      L.dot.setAttribute('cy', String(q.hy));
      L.ring.setAttribute('cx', String(bx));
      L.ring.setAttribute('cy', String(q.hy));
      L.tag.setAttribute('x', String(bx));
      L.tag.setAttribute('y', String(q.hy));
      if (L.tag.textContent !== q.__num) L.tag.textContent = q.__num;
      L.g.classList.toggle('xv-leader--selected', q.p.id === state.selected);
      const a = q.p.id === state.selected ? Math.max(q.a, global) : q.a;
      const op = a.toFixed(3);
      if (el.style.opacity !== op) el.style.opacity = op;
      if (L.g.style.opacity !== op) L.g.style.opacity = op;
    }
    return placed;
  }

  /* -- side-by-side labels -----------------------------------------------
     On the board every part has its own cell, so a label belongs UNDER its
     part, not in a gutter at the end of a leader that crosses the board.
     Placement, in order, for each part (largest first, so the parts that
     explain the object get the full name):
       1. the full name centred under the part;
       2. the full name centred over it;
       3. a number tag under (or over) it, with the name in a legend in the
          left gutter - never a label on top of a part or of another label.
     Every candidate rectangle is tested against every part rectangle and
     every label already placed; the tally is in labelStats. */
  function drawLineupLabels(global) {
    for (const L of leaders) L.g.style.display = 'none';
    const box = labelHost.getBoundingClientRect();
    const yTop = (inset.top ?? 0) + 6;
    const yBottom = box.height - (inset.bottom ?? 0) - 6;
    const parts = assembly.parts.filter(p => {
      const n = nodes.get(p.id);
      return n && n.visible && !p.wet && p.size && !(p.sentetik && !p.govde) && !(assembly.ground && p.parent == null);
    });
    const rects = new Map();
    for (const p of parts) { const r = partRect(p, box); if (r) rects.set(p.id, r); }
    const order = parts.filter(p => rects.has(p.id))
      .sort((a, b) => (b.id === state.selected) - (a.id === state.selected)
        || ((rects.get(b.id).x1 - rects.get(b.id).x0) * (rects.get(b.id).y1 - rects.get(b.id).y0)
          - (rects.get(a.id).x1 - rects.get(a.id).x0) * (rects.get(a.id).y1 - rects.get(a.id).y0)));
    while (labels.length < order.length) labels.push(makeLabel());
    while (labels.length > order.length) labels.pop().el.remove();
    const PAD = 3;
    const hit = (a, b) => a.x0 < b.x1 + PAD && a.x1 + PAD > b.x0 && a.y0 < b.y1 + PAD && a.y1 + PAD > b.y0;
    const placed = [];
    const legend = [];
    const free = (r, ownId) => {
      if (r.x0 < 4 || r.x1 > box.width - 4 || r.y0 < yTop || r.y1 > yBottom) return false;
      for (const q of placed) if (hit(r, q)) return false;
      for (const [id, pr] of rects) if (id !== ownId && hit(r, pr)) return false;
      return true;
    };
    labelStats.total = 0; labelStats.crossings = 0; labelStats.inside = 0; labelStats.tags = 0;
    order.forEach((p, i) => {
      const L = labels[i];
      const r = rects.get(p.id);
      const num = String(i + 1).padStart(2, '0');
      L.el.style.display = '';
      L.el.classList.add('xv-label--under');
      L.el.classList.remove('xv-label--right');
      L.el.classList.toggle('xv-label--selected', p.id === state.selected);
      L.el.classList.toggle('xv-label--compact', true);
      if (L.num.textContent !== num) L.num.textContent = num;
      const name = dilde(p.ad || p.id);
      L.el.title = name;
      L.spec.textContent = '';
      const cx = (r.x0 + r.x1) / 2;
      /* önce adın TAMAMI (en çok 300 px), yer yoksa parça genişliğine kırpılmış ad, o da yoksa yalnız numara:
         "Propellant t…", "Payload (op…" boş yer varken de kırpılıyordu ve tam adı hiçbir yerde okunmuyordu */
      const tryAt = (tag, tam = false) => {
        L.el.classList.toggle('xv-label--tag', tag);
        L.name.textContent = tag ? '' : name;
        L.el.style.maxWidth = tag ? '' : tam ? '300px' : `${Math.max(120, Math.min(200, r.x1 - r.x0 + 40))}px`;
        const w = L.el.offsetWidth || 40, h = L.el.offsetHeight || 18;
        for (const y0 of [r.y1 + 5, r.y0 - 5 - h]) {
          const c = { x0: cx - w / 2, x1: cx + w / 2, y0, y1: y0 + h };
          /* tam ad sol şeride (numara listesi: left 12 + en çok 220 px) uzanmaz — liste sonradan kurulur, yeri önceden ayrılır */
          if (tam && c.x0 < 240) continue;
          if (free(c, p.id)) return c;
        }
        return null;
      };
      let c = tryAt(false, true);
      if (!c) c = tryAt(false);
      let tag = false;
      if (!c) { c = tryAt(true); tag = true; }
      if (!c) {
        /* no free spot at all: the tag goes in the legend only */
        L.el.style.display = 'none';
        legend.push({ num, name });
        return;
      }
      if (tag) { legend.push({ num, name }); labelStats.tags++; }
      placed.push(c);
      labelStats.total++;
      L.el.style.left = `${c.x0}px`;
      L.el.style.top = `${c.y0 + (c.y1 - c.y0) / 2}px`;
      const u = p.parent == null ? 1 : (pose?.progress.get(p.id) ?? 0);
      const a = p.id === state.selected ? global : global * MOTION.ease((u - 0.72) / 0.28);
      const op = a.toFixed(3);
      if (L.el.style.opacity !== op) L.el.style.opacity = op;
    });
    /* legend for the tagged parts: one compact column in the left gutter */
    if (!legendEl) {
      legendEl = document.createElement('div');
      legendEl.className = 'xv-legend';
      labelHost.appendChild(legendEl);
    }
    legendEl.style.display = legend.length ? '' : 'none';
    legendEl.style.top = `${yTop}px`;
    legendEl.style.opacity = global.toFixed(3);
    const html = legend.sort((a, b) => a.num.localeCompare(b.num)).map(e => `<div><b>${e.num}</b> ${e.name.replace(/[<&]/g, c => c === '<' ? '&lt;' : '&amp;')}</div>`).join('');
    if (legendEl.__html !== html) { legendEl.innerHTML = html; legendEl.__html = html; }
    labelStats.legend = legend.length;
    return placed;
  }
  let legendEl = null;
  const legendOff = () => { if (legendEl) legendEl.style.display = 'none'; };

  return {
    assembly, nodes, state, leaders: leaderGroup, traces: traceLines,
    /** The choreography (per-part windows and its length T). */
    schedule: sched,
    /** Seconds a full 0 -> 1 sweep takes at the slew rate. */
    sweepSeconds: sweep,
    /** The frame the assembly's coordinates live in (may be null). */
    frame: FR,
    /** Target explosion ratio (0..1). The transition is slewed: steady
        tempo, accel-limited, brakes onto the target without overshoot. */
    setExplode(k) { state.kTarget = Math.max(0, Math.min(1, k)); },
    /** Jump straight there (export path, reduced motion). */
    jumpExplode(k) { state.k = state.kTarget = Math.max(0, Math.min(1, k)); state.kVel = 0; apply(); },
    setMode(m) { state.mode = m; fullMode = null; apply(); },
    /** Re-lay the side-by-side board facing the current camera. */
    relayout() { if (state.mode === 'lineup') { fullMode = null; apply(); } },
    setStep(n) { state.step = n; apply(); },
    setCallout(id) { state.callout = id; apply(); },
    setSelected(id) {
      if (state.selected && state.selected !== id) {
        const prev = nodes.get(state.selected);
        if (prev) emissiveOf(prev, GLOW, 0);
        lit.delete(state.selected);
      }
      state.selected = id;
    },
    /** Hover is a QUESTION, selection is an answer: steady, not pulsing. */
    setHover(id) {
      if (state.hover === id) return;
      if (state.hover && state.hover !== state.selected) {
        const prev = nodes.get(state.hover);
        if (prev) emissiveOf(prev, GLOW, 0);
      }
      state.hover = id;
      if (id && id !== state.selected) {
        const n = nodes.get(id);
        if (n && n.visible) emissiveOf(n, GLOW, 0.3);
      }
    },
    setSection(section) { state.section = section; applySection(); },
    /** Focus a subassembly; null clears it. */
    setFocus(id) {
      state.focus = id || null;
      odakKume = focusSet(assembly, state.focus);
      apply();
    },
    /** The lit ids, for a caller that needs to frame them. */
    focusIds() { return odakKume ? [...odakKume] : null; },
    /** The ANIMATED explode level, which is not the slider's value while
        the view is still easing toward it. */
    explodeK() { return state.k; },
    /** Leader routing around the body (on by default) and its tally:
        { total, crossings, inside, body } from the last drawn frame.
        crossings = leaders to a part OUTSIDE the body that still cut it. */
    setLabelRouting(on) { labelRouting = Boolean(on); },
    labelStats() { return { ...labelStats }; },
    /** True while the explode level is still travelling to its target. */
    isMoving() { return state.k !== state.kTarget || state.kVel !== 0; },
    /** Pure pose at any k (id -> offset in the assembly frame). */
    poseAt(k) { return MOTION.poseAt(k, assembly, sched, { mode: state.mode, unseat: MO.unseat, full: fullOffsets }); },
    /** World box of the parts at level k (default: what is on screen). */
    envelope, envelopePoints,
    /** Called every frame. */
    update(dt) {
      clock += dt;
      if (state.k !== state.kTarget || state.kVel !== 0) {
        const s = slewStep(state.k, state.kVel, state.kTarget, Math.min(dt, 0.1), SLEW);
        state.k = s.x; state.kVel = s.v;
        apply();
      }
      /* Selection pulse. ONE part only: two pulsing parts are two focal
         points, which is none. */
      if (state.selected && MO.pulse > 0) {
        const n = nodes.get(state.selected);
        if (n && n.visible) {
          emissiveOf(n, GLOW, MOTION.selectionPulse(clock, MO.pulse));
          lit.add(state.selected);
        }
      }
      drawLabels();
      return state.k;
    },
    /** Ray pick -> part id, or null. */
    pick(raycaster) {
      const targets = [];
      for (const [, n] of nodes) if (n?.visible) targets.push(n);
      const hits = raycaster.intersectObjects(targets, true);
      const first = hits.find(x => x.object.visible);
      if (!first) return null;
      let o = first.object;
      while (o && !o.userData.partId) o = o.parent;
      return o?.userData?.partId ?? null;
    },
    refresh: apply,
    dispose() {
      for (const [, n] of nodes) {
        n?.traverse?.(o => {
          if (o.userData?.__xvBase) { o.material = o.userData.__xvBase; o.userData.__xvMat?.dispose?.(); }
        });
      }
      for (const l of labels) l.el.remove(); labels.length = 0;
      for (const l of leaders) l.g.remove(); leaders.length = 0;
      svg?.remove(); svg = null;
      if (traceLines) { traceLines.removeFromParent(); traceLines.geometry.dispose(); traceLines.material.dispose(); traceLines = null; }
      if (renderer) renderer.clippingPlanes = [];
    },
  };
}

/* Label text goes through the language layer BEFORE it is measured: dil.js otherwise swaps in the (longer)
   English text after packing, and every frame wrote the Turkish back - cards were packed at their Turkish
   height and overlapped once translated (rotorcraft_blocks: 10 over 12). Node (validators): no window. */
const dilde = (t) => (typeof window !== 'undefined' && window.__dil?.aktif && window.__dil.cevir ? window.__dil.cevir(t) : t);

/** Shared label styling - every showcase gets the same drawing language. */
export const EXPLODED_CSS = `
.xv-label { position: absolute; transform: translateY(-50%); display: grid;
  grid-template-columns: auto 1fr; gap: 0 7px; align-items: start;
  padding: 4px 8px 5px; border-radius: 5px;
  background: rgba(8,10,15,.90); border: 1px solid #2b3240;
  font-size: 11px; line-height: 1.3; color: #d7dce6; }
.xv-label--right { direction: rtl; }
.xv-label--right > * { direction: ltr; }
.xv-label__num { font-size: 9.5px; font-weight: 700; letter-spacing: .04em;
  font-variant-numeric: tabular-nums; color: #8b93a3;
  border: 1px solid #39414f; border-radius: 3px; padding: 1px 3px; margin-top: 1px; }
.xv-label__text { display: block; min-width: 0; }
.xv-label__name { display: block; font-weight: 600; color: #eef1f6;
  overflow-wrap: break-word; hyphens: auto; }
.xv-label--compact { padding: 3px 7px 4px; font-size: 10.5px; }
.xv-label--compact .xv-label__spec { display: none; }
.xv-label__spec { display: block; margin-top: 1px; font-size: 9.5px;
  font-variant-numeric: tabular-nums; letter-spacing: .02em; color: #8b93a3; }
.xv-label--selected { border-color: #c9a35c; background: rgba(28,22,10,.94); }
.xv-label--selected .xv-label__name { color: #f6e7c6; }
.xv-label--selected .xv-label__num { color: #c9a35c; border-color: #7a5f2e; }
.xv-label--estimated .xv-label__spec { color: #b98a4e; }
.xv-label--under { transform: translateY(-50%); grid-template-columns: auto auto; }
.xv-label--under .xv-label__name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.xv-label--tag { padding: 2px 4px; gap: 0; }
.xv-label--tag .xv-label__text { display: none; }
.xv-legend { position: absolute; left: 12px; max-width: 220px; display: grid; gap: 3px;
  padding: 6px 8px; border-radius: 5px; background: rgba(8,10,15,.90); border: 1px solid #2b3240;
  font-size: 11px; line-height: 1.3; color: #d7dce6; pointer-events: none; }
.xv-legend b { font-size: 9.5px; color: #8b93a3; font-variant-numeric: tabular-nums; margin-right: 4px; }
.xv-leader polyline { fill: none; stroke: var(--color-rule, #3d4553); stroke-width: 1; }
.xv-leader circle { fill: var(--color-rule, #3d4553); stroke: none; }
.xv-leader__balloon { fill: rgba(8,10,15,.90); stroke: var(--color-rule, #3d4553); stroke-width: 1; }
.xv-leader__tag { fill: #8b93a3; font: 700 9px "Segoe UI", system-ui, sans-serif;
  letter-spacing: .03em; }
.xv-leader--selected polyline { stroke: var(--color-accent, #c9a35c); }
.xv-leader--selected circle { fill: var(--color-accent, #c9a35c); }
.xv-leader--selected .xv-leader__balloon { fill: rgba(28,22,10,.94); stroke: var(--color-accent, #c9a35c); }
.xv-leader--selected .xv-leader__tag { fill: #f6e7c6; }
`;

export { DEG };
