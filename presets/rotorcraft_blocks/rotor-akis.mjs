/* rotor-akis.mjs — rotor akışı ve güç dengesi: saf hesap (DOM yok, three yok, rastgelelik yok).
 *
 * rotorcraft_anatomy / rotorcraft_dynamics / rotorcraft_scenes bu modülü kullanır;
 * scripts/validate-rotorcraft.mjs kapalı biçimli sonuçlara karşı sınar.
 * rotorcraft-model.mjs API'sine dokunmaz, onun üstüne kurulur.
 *
 * Denklemler (README "Kaynaklar"; sayfa/denklem numarası vermiyorum — bu oturumda
 * kitapları açıp okumadım, aşağıdakiler ders kitabı düzeyinde standart sonuçlardır):
 *   v_h  = √(T / 2ρA)                        hover indüklenmiş hızı (momentum teorisi)
 *   v_i  : v_i² (V² + v_i²) = v_h⁴           Glauert, düz uçuş, küçük disk açısı
 *   w(ζ) = v_i (1 + ζ/√(1 + ζ²))            yarı sonsuz girdap silindiri, eksen üstü
 *                                            (ζ = akış yönünde uzaklık / R; disk v_i, uzak iz 2 v_i)
 *   r(ζ) = R √(v_i / w(ζ))                  süreklilik: akım tüpü yarıçapı (uzak izde R/√2)
 *   u_r  = −(r/2) dw/dζ / R                  süreklilik (eksenel simetrik, düzgün eksenel hız)
 *   V(r, ψ) = Ω r + V∞ sin ψ                 pala kesitine dik bağıl hız (ψ = 0 kuyruk yönü)
 *   ters akış: Ω r + V∞ sin ψ < 0  ⇒  çapı μR olan daire (ψ = 270°, geri çekilen yan)
 *   P_i = T v_i,  P_0 = ρA(ΩR)³ σ C_d0 / 8 · (1 + 3μ²),  P_p = ½ ρ f V³
 *   otorotasyon (enerji yöntemi): W · V_d = P_i + P_0 + P_p  ⇒  V_d = P / W
 *   disk eğimi (düz uçuş): tan α = D / W,  D = ½ ρ f V²
 *   yer etkisi (aynı güçte):  T_IGE / T_OGE = 1 / (1 − (R / 4z)²)
 *
 * VARSAYIMLAR (olgu değil): σ = 0,07 (kit veter varsayımıyla aynı), C_d0 = 0,01,
 * eşdeğer düz levha f = 1,15 m² (rotorcraft-model.powerEstimate ile aynı), ideal
 * (κ = 1) indüklenmiş güç, düzgün indüklenmiş hız dağılımı.
 */
import { inducedVelocityHover, tipSpeed, advanceRatio, diskArea } from './rotorcraft-model.mjs';

export const RHO = 1.225;
export const G = 9.80665;
export const VARSAYIM = Object.freeze({ sigma: 0.07, cd0: 0.01, f: 1.15, K: 3 });

/** Hover indüklenmiş hızı v_h = √(T/2ρA) — rotorcraft-model'den. */
export const hoverVi = (kutleKg, R) => inducedVelocityHover(kutleKg, R, 1, RHO);

/** Glauert düz uçuş indüklenmiş hızı (kapalı biçim): v_i² = (−V² + √(V⁴ + 4 v_h⁴)) / 2. */
export function glauertVi(vh, V) {
  const V2 = V * V;
  return Math.sqrt(Math.max(0, (-V2 + Math.sqrt(V2 * V2 + 4 * vh ** 4)) / 2));
}

/** Eksen üstü eksenel hız oranı w/v_i, ζ akış yönünde R cinsinden uzaklık (ζ < 0 akış öncesi). */
export const eksenelOran = (zeta) => 1 + zeta / Math.sqrt(1 + zeta * zeta);
/** dw/dζ / v_i */
export const eksenelTurev = (zeta) => Math.pow(1 + zeta * zeta, -1.5);
/** Akım tüpü yarıçapı oranı r/R (süreklilik). */
export const tupOrani = (zeta) => Math.sqrt(1 / eksenelOran(zeta));

/** Pala kesitine dik bağıl hız (m/s). ψ radyan, 0 = kuyruk yönü, dönüş yönünde artar. */
export const bagilHiz = (r, psi, omega, V) => omega * r + V * Math.sin(psi);
/** Ters akış bölgesi: merkezi (r = μR/2, ψ = 270°), yarıçapı μR/2. */
export const tersAkis = (mu, R) => ({ merkezR: mu * R / 2, yaricap: mu * R / 2, psi: 1.5 * Math.PI });

/** Yer etkisi itki oranı (aynı güç). z: rotor yüksekliği; z/R ≤ 0,25'te tanımsız (null). */
export function yerEtkisi(z, R) {
  const k = R / (4 * z);
  return k >= 1 ? null : 1 / (1 - k * k);
}

/**
 * Bir uçuş rejiminin bütün sayıları.
 * mod: 'hover' | 'ileri' | 'otorotasyon' | 'yer'
 * Dönüş: { W, A, vh, vi, V, mu, omega, uc, P_i, P_0, P_p, P, alfa, Vd, netAkis, gucYonu, kYer, D }
 *   netAkis: disk düzleminden geçen bağıl akış, yukarı +, m/s (hover/ileri < 0, otorotasyon > 0)
 *   gucYonu: 'rotor-hava' (motor rotoru, rotor havayı iter) | 'hava-rotor' (hava rotoru döndürür)
 */
export function rejim(mod, { kutleKg = 3000, R = 5.5, rpm = 385, V = 0, z = null } = {}) {
  const W = kutleKg * G, A = diskArea(R), vh = hoverVi(kutleKg, R);
  const uc = tipSpeed(R, rpm), omega = uc / R;
  const Vs = mod === 'hover' || mod === 'yer' ? 0 : Math.max(0, V);
  const mu = advanceRatio(Vs, R, rpm);
  const vi = Vs > 0 ? glauertVi(vh, Vs) : vh;
  const { sigma, cd0, f, K } = VARSAYIM;
  const P_i = W * vi;
  const P_0 = RHO * A * uc ** 3 * sigma * cd0 / 8 * (1 + K * mu * mu);
  const D = 0.5 * RHO * f * Vs * Vs;
  const P_p = D * Vs;
  const P = P_i + P_0 + P_p;
  const alfa = Math.atan2(D, W);
  let Vd = 0, netAkis = -vi, gucYonu = 'rotor-hava', kYer = null;
  if (mod === 'otorotasyon') {
    Vd = P / W;
    netAkis = Vd - vi;           // bağıl rüzgâr aşağıdan Vd ile gelir, indüklenmiş hız onu v_i kadar yavaşlatır
    gucYonu = 'hava-rotor';
  }
  if (mod === 'yer') kYer = yerEtkisi(z ?? 3.14, R);
  return { mod, W, A, vh, vi, V: Vs, mu, omega, uc, P_i, P_0, P_p, P, alfa, Vd, netAkis, gucYonu, kYer, D, R };
}

/**
 * Rotor çerçevesinde hız alanı (orijin disk merkezi, +z disk normali, +x ileri).
 *   U: serbest akış (rotora göre bağıl rüzgâr) [ux, uy, uz] m/s
 *   indüklenmiş hız −n · v_i · w(ζ)/v_i, ζ = iz ekseni boyunca uzaklık / R
 *   tüp içinde süreklilik radyal hızı, tüp dışında yumuşak sönüm (öğretim yaklaşımı)
 *   zYer: zemin düzlemi (rotor çerçevesinde z), verilirse iz zeminde yana açılır.
 * Diskin merkezinde alan tam olarak U − v_i n'dir (validator bunu sınar).
 */
export function akisAlani({ vi, R, U = [0, 0, 0], zYer = null }) {
  const d0 = [U[0], U[1], U[2] - vi];                      // iz yönü: bağıl rüzgâr + indüklenmiş
  const L = Math.hypot(...d0) || 1, d = d0.map(x => x / L);
  return (p) => {
    const s = (p[0] * d[0] + p[1] * d[1] + p[2] * d[2]) / R;
    const q = [p[0] - s * R * d[0], p[1] - s * R * d[1], p[2] - s * R * d[2]];
    const rr = Math.hypot(...q), rho = rr / R, c = tupOrani(s);
    const g = rho <= c ? 1 : Math.exp(-(((rho - c) / 0.35) ** 2));
    const w = vi * eksenelOran(s) * g;
    const ur = -0.5 * rr * vi * eksenelTurev(s) / R * g;      // içe (büzülme)
    const e = rr > 1e-9 ? q.map(x => x / rr) : [0, 0, 0];
    let v = [U[0] + ur * e[0], U[1] + ur * e[1], U[2] - w + ur * e[2]];
    if (zYer !== null) {
      const hb = 0.45 * R, h = p[2] - zYer;
      if (h < hb) {
        const k = Math.min(1, Math.max(0, 1 - h / hb)) ** 2, hiz = Math.hypot(...v);
        const rx = Math.hypot(p[0], p[1]) || 1;
        v = [v[0] * (1 - k) + k * hiz * p[0] / rx, v[1] * (1 - k) + k * hiz * p[1] / rx, v[2] * (1 - k)];
      }
    }
    return v;
  };
}

/** Çevrimsel kumanda: θ(ψ) = θ0 + θ1c cos ψ + θ1s sin ψ (derece; ψ radyan). */
export const hatve = (t0, t1c, t1s, psi) => t0 + t1c * Math.cos(psi) + t1s * Math.sin(psi);

/**
 * Pala azimutundaki harmonik katsayıları (θ1c, θ1s; ψ = 0 kuyruk yönü) kitin eğik tabla
 * girdisine çevirir. Kit (heli-parcalar.rotorGuncelle) hatveyi hatve çubuğunun azimutunda
 * okur: θ = θ0 + b cos(φ + faz) + y sin(φ + faz), φ = ψ − π (kit açısı +X'ten). Eşitlemek için
 *   θ1c = −b cos faz − y sin faz,  θ1s = b sin faz − y cos faz
 *   ⇒ b = −(θ1c cos faz − θ1s sin faz),  y = −(θ1c sin faz + θ1s cos faz).
 * faz: hatve çubuğunun palaya göre öncü açısı (heli-parcalar LUG_FAZ, rad).
 */
export function cevrimselKit(t1c, t1s, faz) {
  const c = Math.cos(faz), s = Math.sin(faz);
  return { boyuna: -(t1c * c - t1s * s), yanal: -(t1c * s + t1s * c) };
}
/** Kit açısı φ (rad, +X'ten saat tersi) → pala azimutu ψ ∈ [0, 2π) (0 = kuyruk yönü). */
export const kitAzimut = (phi) => (((phi + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
