/* exploded-kit.mjs — an exploded view for ANY three object, in one call.
 * docs/exploded-system-plan.md; usage: presets/exploded_view/README.md.
 *
 *   import { explodeObject } from '../core/exploded-kit.mjs';
 *   const xv = explodeObject(THREE, myObject, { camera, controls, renderer, labelHost });
 *   slider.oninput = () => xv.setExplode(slider.value / 100);
 *   // in the render loop:
 *   xv.update(dt);
 *
 * What it does, in order:
 *   1. derives an assembly graph from the object's NAMED nodes
 *      (core/exploded-scene.mjs) unless you pass your own `assembly` +
 *      `nodes` (a declared catalogue, see adapters/catalog.mjs);
 *   2. solves where every part goes (core/assembly.mjs: hierarchical exit,
 *      overlap-free at k = 1);
 *   3. binds the choreographed motion, labels and trace lines to the scene
 *      (core/exploded-view.mjs);
 *   4. keeps the camera framed on the CURRENT envelope, so the object is
 *      large on screen both assembled and exploded (createCameraRig).
 *
 * Nothing here is page-specific: no DOM except the optional label layer,
 * no globals, no timers. Reduced motion is honoured by default.
 */

import { createAssembly } from './assembly.mjs';
import { assemblyFromScene } from './exploded-scene.mjs';
import { createExplodedView, EXPLODED_CSS } from './exploded-view.mjs';
import * as MOTION from './exploded-motion.mjs';

/** Label gutter width for a stage width - kept in step with exploded-view. */
export const labelGutter = (w) => Math.max(92, Math.min(164, w * 0.26)) + 12 + 22;

/**
 * Camera placement that makes `box` fill the usable part of the viewport.
 *
 * Exact for a perspective camera: every corner of the box is required to
 * project inside the usable rectangle, which is tighter than fitting a
 * bounding sphere (isotropic, so it wastes the long side of a slender
 * body) and tighter than "fit the extents, then add the half-depth" (which
 * charged the full depth to every corner and left the satellite small in
 * a large empty stage).
 *
 * insets are in CSS pixels of the viewport (toolbar, caption, label
 * gutters). The returned `offset` recentres the projection on the usable
 * rectangle (apply with camera.setViewOffset) so the object sits in the
 * middle of what is visible, not of the canvas.
 */
export function fitCameraToBox(THREE, camera, box, {
  direction = null, target = null, insets = {}, width = 1, height = 1, margin = 1.06,
  points = null,
} = {}) {
  const pts = points || box.points || null;
  let centre = box.getCenter(new THREE.Vector3());
  const back = (direction ? direction.clone() : camera.position.clone().sub(target || centre)).normalize();
  if (!(back.lengthSq() > 0)) back.set(0.62, -0.78, 0.42).normalize();
  const up = camera.up.clone();
  const right = new THREE.Vector3().crossVectors(up, back);
  if (right.lengthSq() < 1e-9) right.set(1, 0, 0);
  right.normalize();
  const upv = new THREE.Vector3().crossVectors(back, right).normalize();
  const W = Math.max(1, width), H = Math.max(1, height);
  const L = insets.left ?? 0, R = insets.right ?? 0, T = insets.top ?? 0, B = insets.bottom ?? 0;
  const Wu = Math.max(W * 0.3, W - L - R), Hu = Math.max(H * 0.3, H - T - B);
  const tanV = Math.tan((camera.fov * Math.PI / 180) / 2);
  const tanH = tanV * (W / H);
  const tu = tanH * (Wu / W), tv = tanV * (Hu / H);
  const corners = pts || (() => {
    const a = [];
    for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) a.push(new THREE.Vector3(x, y, z));
    return a;
  })();
  /* Centre the PROJECTED extent, not the 3-D box: seen at an angle, the
     middle of the box is not the middle of the picture. */
  const c = new THREE.Vector3();
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const p of corners) {
    c.copy(p).sub(centre);
    const x = c.dot(right), y = c.dot(upv);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  centre = centre.clone().addScaledVector(right, (x0 + x1) / 2).addScaledVector(upv, (y0 + y1) / 2);
  let D = 0;
  for (const p of corners) {
    c.copy(p).sub(centre);
    const z0 = c.dot(back);
    D = Math.max(D, Math.abs(c.dot(right)) / tu + z0, Math.abs(c.dot(upv)) / tv + z0);
  }
  D *= margin;
  if (!Number.isFinite(D) || D <= 0) return null;
  /* Principal point at the centre of the usable rectangle. */
  const dx = (L - R) / 2, dy = (T - B) / 2;
  return {
    position: centre.clone().add(back.multiplyScalar(D)), target: centre, distance: D,
    offset: { x: -dx, y: -dy, width: W, height: H },
    radius: box.getSize(new THREE.Vector3()).length() / 2,
  };
}

/**
 * The 3/4 viewing direction that shows `points` LARGEST in the usable
 * rectangle, at a fixed elevation.
 *
 * An exploded object is rarely round: a satellite is a cross of 17 m of
 * wing and a 3 m column of decks, a rover spreads flat. Seen from one fixed
 * azimuth, the long arm decides the scale and the part that was opened up
 * ends a fifth of the stage. Azimuths within 20 degrees of a principal
 * axis are skipped (a straight-on view hides depth, which is what an
 * exploded view is about); a near tie goes to the house angle.
 */
export function bestViewDirection(THREE, camera, points, {
  insets = {}, width = 1, height = 1, elevation = 0.43, prefer = null, keepVisible = [],
} = {}) {
  const up = camera.up.clone().normalize();
  const ref = Math.abs(up.z) < 0.9 ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(1, 0, 0);
  const e1 = new THREE.Vector3().crossVectors(up, ref).normalize();
  const e2 = new THREE.Vector3().crossVectors(up, e1).normalize();
  const pref = (prefer || new THREE.Vector3(0.62, -0.78, 0.42)).clone().normalize();
  const box = new THREE.Box3().setFromPoints(points);
  let best = null;
  for (let deg = 0; deg < 360; deg += 15) {
    const off = Math.min(...[0, 90, 180, 270, 360].map(a => Math.abs(deg - a)));
    if (off < 20) continue;
    const a = deg * Math.PI / 180;
    const dir = e1.clone().multiplyScalar(Math.cos(a) * Math.cos(elevation))
      .addScaledVector(e2, Math.sin(a) * Math.cos(elevation)).addScaledVector(up, Math.sin(elevation)).normalize();
    const fit = fitCameraToBox(THREE, camera, box, { direction: dir, insets, width, height, points });
    if (!fit) continue;
    /* Long thin parts (solar wings) must not be seen end-on: the angle
       that shows the satellite largest looked straight down its wings,
       which then vanished. Each long axis costs up to 80 % of scale as it
       turns toward the line of sight. */
    let enUc = 0;
    for (const a of keepVisible) enUc = Math.max(enUc, Math.abs(dir.dot(a)));
    const score = fit.distance * (1 - 0.04 * dir.dot(pref)) * (1 + 0.8 * enUc * enUc);
    if (!best || score < best.score) best = { dir, score };
  }
  return best ? best.dir : pref;
}

/**
 * World directions of the long, thin parts of an assembly (longer than 35 %
 * of the diagonal) - what bestViewDirection must keep side-on.
 */
export function longAxes(THREE, assembly, frame = null) {
  const out = [];
  for (const p of assembly.parts) {
    if (!p.size || p.wet || (p.sentetik && !p.govde) || (assembly.ground && p.parent == null)) continue;
    const m = Math.max(...p.size);
    if (m < assembly.gabari * 0.35) continue;
    const i = p.size.indexOf(m);
    const v = new THREE.Vector3(i === 0 ? 1 : 0, i === 1 ? 1 : 0, i === 2 ? 1 : 0);
    if (frame) v.transformDirection(frame.matrixWorld);
    out.push(v.normalize());
  }
  return out;
}

/**
 * Camera that follows a box. First-order ease (no overshoot), keeps the
 * user's viewing angle, and steps aside the moment the user takes the
 * controls; the next `want()` with `resume: true` hands it back.
 */
export function createCameraRig(THREE, camera, { controls = null, renderer = null, rate = 4.5 } = {}) {
  const posWant = new THREE.Vector3(), tgtWant = new THREE.Vector3();
  let active = false, userHas = false, offset = null;
  const target = () => controls?.target || new THREE.Vector3();
  if (controls?.addEventListener) controls.addEventListener('start', () => { userHas = true; active = false; });
  function viewport() {
    const el = renderer?.domElement;
    return { width: el?.clientWidth || 1, height: el?.clientHeight || 1 };
  }
  function applyOffset() {
    if (!offset) return;
    const { x, y, width, height } = offset;
    if (Math.abs(x) < 0.5 && Math.abs(y) < 0.5) { if (camera.view) camera.clearViewOffset(); return; }
    camera.setViewOffset(width, height, x, y, width, height);
  }
  return {
    /** Frame `box`. immediate: jump; resume: take the camera back from the user. */
    want(box, { insets = {}, immediate = false, resume = false, direction = null } = {}) {
      if (box.isEmpty()) return null;
      if (resume) userHas = false;
      if (userHas && !immediate) return null;
      const vp = viewport();
      const fit = fitCameraToBox(THREE, camera, box, {
        direction: direction || camera.position.clone().sub(target()),
        insets, ...vp,
      });
      if (!fit) return null;
      posWant.copy(fit.position); tgtWant.copy(fit.target);
      offset = fit.offset;
      applyOffset();
      camera.near = Math.max(fit.distance / 400, 1e-3);
      camera.far = fit.distance * 14 + fit.radius * 4;
      camera.updateProjectionMatrix();
      if (immediate) {
        camera.position.copy(posWant);
        target().copy(tgtWant);
        controls?.update?.();
        active = false;
      } else active = true;
      return fit;
    },
    update(dt) {
      if (!active) return;
      const w = 1 - Math.exp(-rate * dt);
      camera.position.lerp(posWant, w);
      target().lerp(tgtWant, w);
      if (camera.position.distanceTo(posWant) < 1e-4 * (1 + posWant.length())) {
        camera.position.copy(posWant); target().copy(tgtWant); active = false;
      }
    },
    get following() { return active; },
    get userHasControl() { return userHas; },
    release() { userHas = true; active = false; },
    /** Süren yumuşak hareketi hedefine ANINDA tamamla (yan yana panosu son bakış açısıyla bir kez kurulsun). */
    finish() {
      if (!active) return false;
      camera.position.copy(posWant); target().copy(tgtWant); controls?.update?.();
      camera.updateMatrixWorld?.(); active = false;
      return true;
    },
    resize() { if (offset) { const vp = viewport(); offset.width = vp.width; offset.height = vp.height; applyOffset(); } },
  };
}

/**
 * The one call.
 *
 * @param THREE   the three namespace
 * @param root    any Object3D whose parts are NAMED nodes (or pass
 *                `assembly` + `nodes` for a declared catalogue)
 * @param opts.camera, opts.controls, opts.renderer   for framing and labels
 * @param opts.labelHost   absolutely positioned DOM layer over the canvas
 * @param opts.axis        primary axis of the object (default +Z)
 * @param opts.maxDepth, opts.minOran, opts.massKg    scene derivation knobs
 * @param opts.traces      dashed centre lines (default true)
 * @param opts.autoFrame   keep the camera on the current envelope (default true)
 * @param opts.insets      { top, bottom, left, right } px covered by UI
 * @param opts.reducedMotion   default: the user's OS setting
 */
export function explodeObject(THREE, root, opts = {}) {
  const {
    camera = null, controls = null, renderer = null, labelHost = null,
    axis = [0, 0, 1], maxDepth = 4, minOran = 0.028, massKg = null,
    traces = true, autoFrame = true, insets = {}, motion = {},
    labelRule = null, maxLabels = 12, injectCss = true,
  } = opts;
  const reduced = opts.reducedMotion ?? (typeof matchMedia === 'function'
    && matchMedia('(prefers-reduced-motion: reduce)').matches);

  let assembly = opts.assembly || null;
  let nodes = opts.nodes || null;
  let derived = null;
  if (!assembly) {
    derived = assemblyFromScene(THREE, root, { maxDepth, minOran, massKg });
    assembly = createAssembly({ units: 'scene', axis, parts: derived.parts });
    nodes = derived.nodes;
  }
  if (labelHost && injectCss && typeof document !== 'undefined' && !document.getElementById('xv-css')) {
    document.head.appendChild(Object.assign(document.createElement('style'), { id: 'xv-css', textContent: EXPLODED_CSS }));
  }
  const view = createExplodedView(THREE, assembly, nodes, {
    labelHost, camera, renderer, labelRule, maxLabels, traces,
    frame: opts.frame,
    inset: { top: insets.top ?? 0, bottom: insets.bottom ?? 0 },
    omega: reduced ? 40 : 6,
    motion: reduced ? { stagger: 0, aMaxDeg: 0, glint: 0, pulse: 0, unseat: false, ...motion } : motion,
  });
  view.setMode('assembly');
  view.jumpExplode(0);

  const rig = camera ? createCameraRig(THREE, camera, { controls, renderer }) : null;
  /* Label gutters are reserved in proportion to how visible the labels
     are, so the object grows into the gutters while it is assembled and
     makes room for the cards as they fade in. */
  function frameInsets(k) {
    const w = renderer?.domElement?.clientWidth || 0;
    const g = labelHost && w ? labelGutter(w) * MOTION.ease((k - 0.3) / 0.4) : 0;
    return { top: insets.top ?? 0, bottom: insets.bottom ?? 0, left: (insets.left ?? 0) + g, right: (insets.right ?? 0) + g };
  }
  let follow = 0;
  const play = { on: false, hold: 0, back: true, phase: 'idle', onPhase: null };

  function frame({ k = view.explodeK(), immediate = false, resume = true } = {}) {
    if (!rig) return null;
    return rig.want(view.envelope(k), { insets: frameInsets(k), immediate, resume });
  }
  if (rig && autoFrame) {
    /* Pick the angle once, on the EXPLODED pose - the state that needs
       the room - then frame the current one from it. */
    const w = renderer?.domElement?.clientWidth || 1, h = renderer?.domElement?.clientHeight || 1;
    const dir = opts.viewDirection || bestViewDirection(THREE, camera, view.envelopePoints(1),
      { insets: frameInsets(1), width: w, height: h, keepVisible: longAxes(THREE, assembly, view.frame) });
    rig.want(view.envelope(0), { insets: frameInsets(0), immediate: true, resume: true, direction: dir });
  }

  return {
    view, assembly, nodes, derived, rig,
    /** 0 = assembled, 1 = fully exploded. Animated. */
    setExplode(k) { view.setExplode(k); follow = 0.5; if (rig && autoFrame) rig.want(view.envelope(view.explodeK()), { insets: frameInsets(view.explodeK()), resume: true }); },
    /** Same, with no animation (exports, reduced motion, tests). */
    jump(k) { view.jumpExplode(k); view.update(0); if (rig && autoFrame) frame({ immediate: true }); view.update(0); },
    /** Explode, hold, and (by default) assemble again - the true reverse. */
    play({ hold = 1.2, back = true, onPhase = null } = {}) {
      Object.assign(play, { on: true, hold, back, onPhase, phase: 'explode' });
      view.setExplode(1); follow = 0.5;
      onPhase?.('explode');
    },
    stop() { play.on = false; play.phase = 'idle'; view.setExplode(view.explodeK()); },
    get playing() { return play.on; },
    frame,
    envelope: (k) => view.envelope(k),
    /** Call once per frame before rendering. */
    update(dt) {
      if (play.on) {
        if (play.phase === 'explode' && !view.isMoving()) { play.phase = 'hold'; play.t = 0; play.onPhase?.('hold'); }
        else if (play.phase === 'hold' && (play.t += dt) >= play.hold) {
          if (play.back) { play.phase = 'assemble'; view.setExplode(0); play.onPhase?.('assemble'); }
          else { play.on = false; play.phase = 'idle'; play.onPhase?.('done'); }
        } else if (play.phase === 'assemble' && !view.isMoving()) { play.on = false; play.phase = 'idle'; play.onPhase?.('done'); }
      }
      const moving = view.isMoving();
      view.update(dt);
      if (rig && autoFrame) {
        /* Follow the CURRENT envelope while the parts move, and a moment
           after, so the last arrivals are framed too. */
        if (moving) follow = 0.5; else follow = Math.max(0, follow - dt);
        if (moving || follow > 0) {
          const k = view.explodeK();
          rig.want(view.envelope(k), { insets: frameInsets(k) });
        }
        rig.update(dt);
      }
    },
    resize() { rig?.resize(); if (rig && autoFrame) frame({ resume: false }); },
    dispose() { view.dispose(); },
  };
}

export { createExplodedView, EXPLODED_CSS };
