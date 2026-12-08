// Node module-resolution hook for the kit validator (Team 3, written for this repository).
// Maps the browser import-map names used by the presets to the vendored three.js build:
//   'three'                -> presets/moon_advanced/vendor/three.module.min.js
//   'three/addons/<path>'  -> presets/moon_advanced/vendor/<path>
// Registered by scripts/validate-rotorcraft.mjs through node:module register().
import { dirname, resolve as resolvePath } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const vendor = resolvePath(dirname(fileURLToPath(import.meta.url)), '..', 'presets', 'moon_advanced', 'vendor');

export async function resolve(specifier, context, nextResolve) {
  if (specifier === 'three') {
    return { url: pathToFileURL(resolvePath(vendor, 'three.module.min.js')).href, shortCircuit: true };
  }
  if (specifier.startsWith('three/addons/')) {
    const rest = specifier.slice('three/addons/'.length);
    return { url: pathToFileURL(resolvePath(vendor, rest)).href, shortCircuit: true };
  }
  return nextResolve(specifier, context);
}
