/* paket-coz.mjs — şifreli preset paketini TARAYICIDA açar (WebCrypto).
 *
 * Üretici: paket/paket-yap.mjs. Burada aynı yapı ters çalışır:
 *   kasa.json → KEK = PBKDF2-HMAC-SHA256(şifre, tuz, tur) → her sarmayı dene
 *   (AES-256-GCM, AAD "sunumatik-kasa") → veri anahtarı (VA)
 *   <id>.smp = "SMP1" | iv(12) | AES-256-GCM(VA, zip, AAD "sunumatik:<id>")
 * Yanlış şifrede GCM kimlik doğrulaması REDDEDER (hangi sarmanın kime ait
 * olduğu ya da şifrenin "yakın" olup olmadığı sızmaz). Şifre ve anahtar
 * yalnız bellekte tutulur; depolamaya, adrese, sunucuya gitmez.
 *
 * API:
 *   const kasa = await kasaYukle(kok)          // kok: 'paket/cikti/'
 *   const va = await kasaAc(kasa, sifre)       // CryptoKey | null (yanlış şifre)
 *   const blob = await paketAc(kok, dizin, id, va)   // application/zip
 */

const metin = new TextEncoder();
const b64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

export async function kasaYukle(kok) {
  const [k, d] = await Promise.all([
    fetch(new URL('kasa.json', kok), { cache: 'no-store' }),
    fetch(new URL('dizin.json', kok), { cache: 'no-store' }),
  ]);
  if (!k.ok || !d.ok) return null;
  return { kasa: await k.json(), dizin: await d.json() };
}

/** Şifre → veri anahtarı. Yanlış şifrede null. */
export async function kasaAc(kasa, sifre) {
  const { kdf, sarmalar } = kasa;
  if (kdf?.ad !== 'PBKDF2-HMAC-SHA256' || !(kdf.tur >= 100000)) throw new Error('kasa biçimi tanınmadı');
  const ham = await crypto.subtle.importKey('raw', metin.encode(String(sifre).normalize('NFC')), 'PBKDF2', false, ['deriveKey']);
  const kek = await crypto.subtle.deriveKey(
    { name: 'PBKDF2', hash: 'SHA-256', salt: b64(kdf.tuz), iterations: kdf.tur },
    ham, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
  for (const s of sarmalar) {
    try {
      const va = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(s.iv), additionalData: metin.encode('sunumatik-kasa') }, kek, b64(s.sarili));
      return await crypto.subtle.importKey('raw', va, { name: 'AES-GCM' }, false, ['decrypt']);
    } catch { /* bu sarma bu şifrenin değil */ }
  }
  return null;
}

export async function paketAc(kok, dizin, id, va) {
  const g = dizin?.paketler?.[id];
  if (!g) throw new Error('paket yok');
  const r = await fetch(new URL(g.dosya, kok), { cache: 'no-store' });
  if (!r.ok) throw new Error(`paket indirilemedi (${r.status})`);
  const kap = new Uint8Array(await r.arrayBuffer());
  if (String.fromCharCode(...kap.subarray(0, 4)) !== 'SMP1') throw new Error('paket biçimi tanınmadı');
  const zip = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: kap.subarray(4, 16), additionalData: metin.encode(`sunumatik:${id}`) }, va, kap.subarray(16));
  return new Blob([zip], { type: 'application/zip' });
}

/** Blob'u dosya olarak kaydettir. */
export function kaydet(blob, ad) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = ad;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
