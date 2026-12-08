/**
 * Rotorcraft teaching primitives. Pure module: no DOM, timers or random input.
 * Values are archetypal and intentionally labelled rather than tied to a type certificate.
 */
export const AIRFRAMES = Object.freeze({
  conventional: Object.freeze({
    id: 'conventional', name: 'Klasik helikopter', short: 'Ana rotor + kuyruk rotoru',
    rotors: 1, radiusM: 6.1, massKg: 2850, rpm: 335, cruiseKmh: 235,
    torque: 'Kuyruk rotoru ana rotor torkunu dengeler.',
    controls: 'Kolektif + çevrimsel + kuyruk pedalı', accent: '#f2bd65'
  }),
  coaxial: Object.freeze({
    id: 'coaxial', name: 'Koaksiyel', short: 'Eş eksenli ters dönüş',
    rotors: 2, radiusM: 5.3, massKg: 3600, rpm: 315, cruiseKmh: 250,
    torque: 'Üst ve alt rotorun karşı torkları birbirini götürür.',
    controls: 'İki rotorun diferansiyel kolektifi + çevrimsel', accent: '#70d7c7'
  }),
  tandem: Object.freeze({
    id: 'tandem', name: 'Tandem', short: 'Ön + arka rotor',
    rotors: 2, radiusM: 9.1, massKg: 12200, rpm: 225, cruiseKmh: 270,
    torque: 'Ön ve arka rotor ters yönde dönerek torku dengeler.',
    controls: 'Diferansiyel kolektif + eşlenik çevrimsel', accent: '#ff826e'
  }),
  tiltrotor: Object.freeze({
    id: 'tiltrotor', name: 'Tiltrotor / eVTOL', short: 'Dönen nacelle, kanatlı seyir',
    rotors: 2, radiusM: 5.8, massKg: 15000, rpm: 395, cruiseKmh: 510,
    torque: 'Karşı dönen proprotorlar net gövde torkunu azaltır.',
    controls: 'Kolektif + yüzeyler + nacelle eğimi', accent: '#8cb7ff'
  })
});

export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
export const deg = (r) => r * 180 / Math.PI;
export const rad = (d) => d * Math.PI / 180;

export function diskArea(radiusM, rotorCount = 1) {
  return Math.PI * radiusM * radiusM * rotorCount;
}

export function diskLoading(massKg, radiusM, rotorCount = 1, gravity = 9.80665) {
  return massKg * gravity / diskArea(radiusM, rotorCount);
}

export function inducedVelocityHover(massKg, radiusM, rotorCount = 1, rho = 1.225) {
  const thrust = massKg * 9.80665;
  return Math.sqrt(thrust / (2 * rho * diskArea(radiusM, rotorCount)));
}

export function tipSpeed(radiusM, rpm) {
  return 2 * Math.PI * rpm * radiusM / 60;
}

export function advanceRatio(speedMs, radiusM, rpm) {
  const omegaR = tipSpeed(radiusM, rpm);
  return omegaR > 0 ? speedMs / omegaR : 0;
}

export function tipMach(radiusM, rpm, speedMs = 0, soundSpeed = 340.3) {
  return (tipSpeed(radiusM, rpm) + Math.max(0, speedMs)) / soundSpeed;
}

export function powerEstimate(massKg, radiusM, rotorCount = 1, speedMs = 0, rho = 1.225) {
  const weight = massKg * 9.80665;
  const vi = inducedVelocityHover(massKg, radiusM, rotorCount, rho);
  const mu = advanceRatio(speedMs, radiusM, 330);
  const induced = weight * vi / Math.sqrt(1 + 8 * mu * mu);
  const profile = 0.000012 * rho * diskArea(radiusM, rotorCount) * Math.pow(tipSpeed(radiusM, 330), 3);
  const parasite = 0.5 * rho * 1.15 * Math.pow(speedMs, 3);
  return { induced, profile, parasite, total: induced + profile + parasite };
}

export function swashplateState(collectiveDeg, cyclicLongDeg, cyclicLatDeg, azimuthDeg) {
  const psi = rad(azimuthDeg);
  const pitchDeg = collectiveDeg
    + cyclicLongDeg * Math.cos(psi)
    + cyclicLatDeg * Math.sin(psi);
  return {
    pitchDeg,
    ringTiltXDeg: cyclicLatDeg,
    ringTiltYDeg: -cyclicLongDeg,
    ringLift: collectiveDeg / 18
  };
}

export function flightState(mode, input = {}) {
  const massKg = clamp(Number(input.massKg) || 3000, 200, 30000);
  const radiusM = clamp(Number(input.radiusM) || 6, 1, 15);
  const rotorCount = clamp(Number(input.rotorCount) || 1, 1, 2);
  const speedMs = clamp(Number(input.speedMs) || 0, 0, 100);
  const rpm = clamp(Number(input.rpm) || 330, 100, 700);
  const vi = inducedVelocityHover(massKg, radiusM, rotorCount);
  const state = {
    mode, massKg, radiusM, rotorCount, speedMs, rpm, vi,
    diskLoading: diskLoading(massKg, radiusM, rotorCount),
    mu: advanceRatio(speedMs, radiusM, rpm),
    tipMach: tipMach(radiusM, rpm, speedMs)
  };
  if (mode === 'autorotation') {
    state.verticalSpeed = -Math.max(4.5, vi * 0.72);
    state.flowDirection = 'up';
    state.powerFlow = 'air-to-rotor';
  } else if (mode === 'forward') {
    state.verticalSpeed = 0;
    state.flowDirection = 'aft-down';
    state.powerFlow = 'rotor-to-air';
  } else {
    state.verticalSpeed = 0;
    state.flowDirection = 'down';
    state.powerFlow = 'rotor-to-air';
  }
  return state;
}

export function fmt(value, digits = 1) {
  return Number(value).toLocaleString('tr-TR', {
    minimumFractionDigits: digits, maximumFractionDigits: digits
  });
}
