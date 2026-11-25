/* tr-ek.mjs — sayıya Türkçe çekim eki: okunuşa göre ünlü uyumu ve ünsüz benzeşmesi.
 *
 * Neden: sayfalar "L = ${L}’da", "l = ${l}’in" gibi SABİT ek yazıyordu; L = 21 için "21’da" (doğrusu 21’de),
 * l = 3 için "3’in" (doğrusu 3’ün) üretiyordu. Ek, sayının SON SÖYLENEN sözcüğüne bağlanır: 21 → "bir" → -de;
 * 3 → "üç" → -ün/-te; 9,0 → "sıfır" → -ın/-a/-da; %89,5 → "beş" → -in/-e/-te; 100 → "yüz" → -ün/-e/-de;
 * 1000 → "bin" → -in/-e/-de; 1 000 000 → "milyon" → -un/-a/-da.
 *
 *   ek(21, 'de')  → '21’de'    ek(3, 'in') → '3’ün'    ek('9,0', 'a') → '9,0’a'    ek('%89,5', 'i') → '%89,5’i'
 *   ekSoz(21, 'de') → '’de'   (yalnız ek; sayı metnini çağıran yazar)
 * Ek türleri: 'de' (bulunma: -de/-da/-te/-ta), 'e' (yönelme: -e/-a/-ye/-ya), 'i' (belirtme: -i/-ı/-ü/-u/-yi…),
 *             'in' (ilgi: -in/-ın/-ün/-un/-nin…), 'den' (ayrılma: -den/-dan/-ten/-tan), 'le' (-le/-la/-yle/-yla).
 * Saf; DOM yok; scripts/validate-kuresel-harmonikler.mjs sınar. */

/* son söylenen sözcüğün son ünlüsü (a/e kalınlık, dar/geniş) ve son sesi sert ünsüz mü / ünlü mü */
const SOZ = {
  0: { unlu: 'ı', sert: false, unluBiter: false },  // sıfır
  1: { unlu: 'i', sert: false, unluBiter: false },  // bir
  2: { unlu: 'i', sert: false, unluBiter: true },   // iki
  3: { unlu: 'ü', sert: true, unluBiter: false },   // üç
  4: { unlu: 'ü', sert: true, unluBiter: false },   // dört
  5: { unlu: 'e', sert: true, unluBiter: false },   // beş
  6: { unlu: 'ı', sert: false, unluBiter: true },   // altı
  7: { unlu: 'i', sert: false, unluBiter: true },   // yedi
  8: { unlu: 'i', sert: false, unluBiter: false },  // sekiz
  9: { unlu: 'u', sert: false, unluBiter: false },  // dokuz
  10: { unlu: 'o', sert: false, unluBiter: false }, // on
  20: { unlu: 'i', sert: false, unluBiter: true },  // yirmi
  30: { unlu: 'u', sert: false, unluBiter: false }, // otuz
  40: { unlu: 'ı', sert: true, unluBiter: false },  // kırk
  50: { unlu: 'i', sert: false, unluBiter: true },  // elli
  60: { unlu: 'ı', sert: true, unluBiter: false },  // altmış
  70: { unlu: 'i', sert: true, unluBiter: false },  // yetmiş
  80: { unlu: 'e', sert: false, unluBiter: false }, // seksen
  90: { unlu: 'a', sert: false, unluBiter: false }, // doksan
  100: { unlu: 'ü', sert: false, unluBiter: false }, // yüz
  1000: { unlu: 'i', sert: false, unluBiter: false }, // bin
  1e6: { unlu: 'o', sert: false, unluBiter: false },  // milyon
  1e9: { unlu: 'a', sert: false, unluBiter: false },  // milyar
};
const KALIN = new Set(['a', 'ı', 'o', 'u']), YUVARLAK = new Set(['o', 'u', 'ö', 'ü']);

/** Sayının son söylenen sözcüğü (tam sayı kısmı ya da ondalık son hanesi). */
export function sonSoz(sayi) {
  const ham = String(sayi).trim().replace(/\s/g, '');
  /* üs ile biten sayı (10⁻³, 10⁶): son söylenen sözcük üssün son rakamıdır ("on üzeri eksi üç" → üç) */
  const us = ham.match(/[⁰¹²³⁴⁵⁶⁷⁸⁹]+$/);
  if (us) return SOZ['⁰¹²³⁴⁵⁶⁷⁸⁹'.indexOf(us[0].slice(-1))];
  const s = ham.replace(/^[%≈~×±+−-]+/, '').replace(/[^\d.,]+$/, '');
  if (!s) return SOZ[0];
  const ondalik = s.match(/[.,](\d+)$/);
  if (ondalik) return SOZ[Number(ondalik[1].slice(-1))];           // "9,0" → sıfır · "89,5" → beş
  const tam = s.replace(/[.,]/g, '');
  const n = Number(tam);
  if (!Number.isFinite(n)) return SOZ[0];
  if (n === 0) return SOZ[0];
  if (n % 1e9 === 0) return SOZ[1e9];
  if (n % 1e6 === 0) return SOZ[1e6];
  if (n % 1000 === 0) return SOZ[1000];
  if (n % 100 === 0) return SOZ[100];
  if (n % 10 === 0) return SOZ[(n % 100) === 0 ? 100 : n % 100];   // 20, 30 … 90 (120 → yirmi)
  return SOZ[n % 10];                                               // birler basamağı
}

/** Ekin biçimi: tür ('de' | 'e' | 'i' | 'in' | 'den' | 'le'), sayının okunuşuna göre. */
export function ekSoz(sayi, tur = 'de', { kesme = '’' } = {}) {
  const { unlu, sert, unluBiter } = sonSoz(sayi);
  const kalin = KALIN.has(unlu), yuv = YUVARLAK.has(unlu);
  const dar = kalin ? (yuv ? 'u' : 'ı') : (yuv ? 'ü' : 'i');  // dar ünlü (i/ı/ü/u)
  const genis = kalin ? 'a' : 'e';                            // geniş ünlü (a/e)
  const d = sert ? 't' : 'd';
  switch (tur) {
    case 'de': return `${kesme}${d}${genis}`;
    case 'den': return `${kesme}${d}${genis}n`;
    case 'e': return `${kesme}${unluBiter ? 'y' : ''}${genis}`;
    case 'i': return `${kesme}${unluBiter ? 'y' : ''}${dar}`;
    case 'in': return `${kesme}${unluBiter ? 'n' : ''}${dar}n`;
    case 'le': return `${kesme}${unluBiter ? 'y' : ''}l${genis}`;
    default: throw new Error(`tr-ek: bilinmeyen ek türü ${tur}`);
  }
}

/** Sayı metni + ek: ek(21, 'de') → "21’de". Sayı dize ise olduğu gibi yazılır ("%89,5", "9,0"). */
export const ek = (sayi, tur = 'de', sec) => `${sayi}${ekSoz(sayi, tur, sec)}`;
