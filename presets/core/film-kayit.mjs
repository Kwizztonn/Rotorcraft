/* FİLM KAYDI — tarayıcıda kare-doğru MP4 (H.264) kaydı, BAĞIMLILIKSIZ.
 *
 * Neden: AYAP, HELIOS-NET ve railway_worlds_3d/film.mjs mp4-muxer'ı CDN'den (cdn.jsdelivr.net) içe aktarıyordu —
 * deponun "internet bağımlılığı yok" ilkesine aykırı. Bu modül tek video izli, hızlı başlangıçlı (moov önde) MP4'ü
 * kendisi yazar; kodlama tarayıcının WebCodecs VideoEncoder'ıdır.
 *
 *   mp4Paketle({ ornekler, avcC, W, H, zamanOlcegi })  saf: örnekler → MP4 baytları (Uint8Array). Node'da sınanır.
 *       ornekler: [{ veri: Uint8Array, dts, pts, sure, anahtar }]   (zaman ölçeği biriminde; kod çözme sırası)
 *   filmKaydet({ tuval, W, H, fps, kareSayisi, kareCiz, bitrate, gop, ilerleme, iptal })  tarayıcı: → { blob, codec, kare }
 *       kareCiz(f) tuvale f. kareyi çizer (t = f / fps; saf). Zaman damgaları açık → çizim ne kadar yavaş olursa olsun
 *       süre tam. Kodlayıcı "reclaimed" olursa yeniden kurulur, sonraki kare anahtar kare atılır. Bekleme setTimeout
 *       (rAF değil: gizli sekmede de ilerler — ama gizli bölmede tarayıcı kısar, ~10× yavaş: kayıtta görünür tutun).
 *   halton(i, taban)                       düşük tutarsızlıklı dizi (alt kare titreşimi)
 *   altKareSayisi(donmePx, { esikPx, enCok })  hareket bulanıklığı: kopyalar arası ≤ esikPx olacak kadar alt kare
 *   altKareler(t, n, fps, enstantane)      [{ t, jx, jy }] — 180° enstantane içinde zaman + Halton piksel titreşimi
 *   NAN_TEMIZLE                            ShaderPass tanımı: bit düzeyinde NaN/sonsuz → siyah (isnan() ANGLE/D3D11'de
 *                                          elenir; tek bozuk piksel bloom'la bütün kareyi karartıyordu — AYAP kare 2569)
 *
 * Doğrulama: node scripts/validate-film-kayit.mjs (kutu yapısı, örnek tabloları, ofsetler);
 * kodlanmış dosya: python skills/direct-science-film/scripts/mp4_dogrula.py
 */

/* ---------------- yardımcılar ---------------- */
export function halton(i, taban) { let f = 1, r = 0; while (i > 0) { f /= taban; r += f * (i % taban); i = Math.floor(i / taban); } return r; }

export function altKareSayisi(donmePx, { esikPx = 2.5, enCok = 16, enAz = 1 } = {}) {
  return Math.max(enAz, Math.min(enCok, Math.ceil(Math.max(0, donmePx) / esikPx)));
}

/** n alt kare: enstantane (kare süresinin oranı, 0,5 = 180°) içinde eşit aralık, Halton(2,3) alt piksel titreşimi. */
export function altKareler(t, n, fps, enstantane = 0.5) {
  if (n <= 1) return [{ t, jx: 0, jy: 0 }];
  const acik = enstantane / fps;
  return Array.from({ length: n }, (_, i) => ({ t: Math.max(0, t + ((i + 0.5) / n - 0.5) * acik), jx: halton(i + 1, 2) - 0.5, jy: halton(i + 1, 3) - 0.5 }));
}

export const NAN_TEMIZLE = {
  uniforms: { tDiffuse: { value: null } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ vec4 c = texture2D(tDiffuse, vUv); uvec4 u = floatBitsToUint(c); bool bozuk = any(equal(u & uvec4(0x7f800000u), uvec4(0x7f800000u))); gl_FragColor = bozuk ? vec4(0., 0., 0., 1.) : c; }',
};

/* ---------------- MP4 kutu yazıcı ---------------- */
const metin4 = s => [...s].map(c => c.charCodeAt(0));
const u8 = v => [v & 255];
const u16 = v => [(v >>> 8) & 255, v & 255];
const u32 = v => [(v >>> 24) & 255, (v >>> 16) & 255, (v >>> 8) & 255, v & 255];
const i32 = v => u32(v >>> 0);
const sifir = n => new Array(n).fill(0);
function kutu(tur, ...parcalar) {
  const govde = birlestir(parcalar.map(p => (p instanceof Uint8Array ? p : Uint8Array.from(p))));
  const b = new Uint8Array(8 + govde.length);
  b.set(u32(b.length), 0); b.set(metin4(tur), 4); b.set(govde, 8);
  return b;
}
const tamKutu = (tur, surum, bayrak, ...parcalar) => kutu(tur, [surum, ...u32(bayrak).slice(1)], ...parcalar);
function birlestir(diziler) {
  const n = diziler.reduce((s, d) => s + d.length, 0), out = new Uint8Array(n); let o = 0;
  for (const d of diziler) { out.set(d, o); o += d.length; }
  return out;
}
const MATRIS = [...u32(0x00010000), ...u32(0), ...u32(0), ...u32(0), ...u32(0x00010000), ...u32(0), ...u32(0), ...u32(0), ...u32(0x40000000)];

/**
 * Tek video izli MP4 (moov önde). ornekler kod çözme sırasında; dts/pts/sure zamanOlcegi biriminde tamsayı.
 * pts ≠ dts olan varsa ctts (sürüm 1, işaretli ofset) yazılır. Tek öbek; 4 GB üstü desteklenmez (co64 yok).
 */
export function mp4Paketle({ ornekler, avcC, W, H, zamanOlcegi = 90000 }) {
  if (!ornekler?.length) throw new Error('mp4Paketle: örnek yok');
  if (!(avcC instanceof Uint8Array) || !avcC.length) throw new Error('mp4Paketle: avcC (decoderConfig.description) gerekli');
  const N = ornekler.length, sure = ornekler.reduce((s, o) => s + o.sure, 0);
  const veriBoy = ornekler.reduce((s, o) => s + o.veri.length, 0);
  if (veriBoy > 0xffffffff - 1e6) throw new Error('mp4Paketle: 4 GB üstü desteklenmiyor');

  // stts: ardışık eşit süreler
  const stts = []; for (const o of ornekler) { const son = stts.at(-1); if (son && son[1] === o.sure) son[0]++; else stts.push([1, o.sure]); }
  const ofsetler = ornekler.map(o => o.pts - o.dts), cttsGerek = ofsetler.some(v => v !== 0);
  const ctts = []; if (cttsGerek) for (const v of ofsetler) { const son = ctts.at(-1); if (son && son[1] === v) son[0]++; else ctts.push([1, v]); }
  const anahtarlar = ornekler.map((o, i) => (o.anahtar ? i + 1 : 0)).filter(Boolean);

  const stblKutular = stcoOfset => [
    tamKutu('stsd', 0, 0, u32(1), kutu('avc1', sifir(6), u16(1), sifir(16), u16(W), u16(H), u32(0x00480000), u32(0x00480000), u32(0), u16(1), sifir(32), u16(0x0018), u16(0xffff), kutu('avcC', avcC))),
    tamKutu('stts', 0, 0, u32(stts.length), ...stts.map(([n, d]) => [...u32(n), ...u32(d)])),
    ...(cttsGerek ? [tamKutu('ctts', 1, 0, u32(ctts.length), ...ctts.map(([n, v]) => [...u32(n), ...i32(v)]))] : []),
    ...(anahtarlar.length < N ? [tamKutu('stss', 0, 0, u32(anahtarlar.length), ...anahtarlar.map(u32))] : []),
    tamKutu('stsc', 0, 0, u32(1), u32(1), u32(N), u32(1)),
    tamKutu('stsz', 0, 0, u32(0), u32(N), ...ornekler.map(o => u32(o.veri.length))),
    tamKutu('stco', 0, 0, u32(1), u32(stcoOfset)),
  ];
  const moovYap = stcoOfset => kutu('moov',
    tamKutu('mvhd', 0, 0, u32(0), u32(0), u32(zamanOlcegi), u32(sure), u32(0x00010000), u16(0x0100), sifir(10), MATRIS, sifir(24), u32(2)),
    kutu('trak',
      tamKutu('tkhd', 0, 3, u32(0), u32(0), u32(1), u32(0), u32(sure), sifir(8), u16(0), u16(0), u16(0), u16(0), MATRIS, u32(W * 65536), u32(H * 65536)),
      kutu('mdia',
        tamKutu('mdhd', 0, 0, u32(0), u32(0), u32(zamanOlcegi), u32(sure), u16(0x55c4), u16(0)),
        tamKutu('hdlr', 0, 0, u32(0), metin4('vide'), sifir(12), [...metin4('VideoHandler'), 0]),
        kutu('minf',
          tamKutu('vmhd', 0, 1, u16(0), sifir(6)),
          kutu('dinf', tamKutu('dref', 0, 0, u32(1), tamKutu('url ', 0, 1))),
          kutu('stbl', ...stblKutular(stcoOfset))))));
  const ftyp = kutu('ftyp', metin4('isom'), u32(512), metin4('isom'), metin4('iso2'), metin4('avc1'), metin4('mp41'));
  const moovBoy = moovYap(0).length;                      // stco ofseti moov boyunu değiştirmez (sabit 4 bayt)
  const veriBasi = ftyp.length + moovBoy + 8;
  const moov = moovYap(veriBasi);
  const mdatBas = new Uint8Array(8); mdatBas.set(u32(8 + veriBoy), 0); mdatBas.set(metin4('mdat'), 4);
  return birlestir([ftyp, moov, mdatBas, ...ornekler.map(o => o.veri)]);
}

/* ---------------- WebCodecs kayıt döngüsü (tarayıcı) ---------------- */
const bekle = () => new Promise(r => setTimeout(r, 0));

export async function filmKaydet({ tuval, W, H, fps, kareSayisi, kareCiz, bitrate = 16e6, gop = null, ilerleme, iptal }) {
  if (typeof VideoEncoder === 'undefined') throw new Error('Bu tarayıcıda WebCodecs yok (Chrome/Edge gerekir).');
  const adaylar = W * H > 1920 * 1088 ? ['avc1.640033', 'avc1.640034', 'avc1.4d0033'] : ['avc1.640028', 'avc1.4d0028', 'avc1.42e028'];
  let ayar = null;
  for (const codec of adaylar) {
    const c = { codec, width: W, height: H, bitrate, framerate: fps, avc: { format: 'avc' } };
    if ((await VideoEncoder.isConfigSupported(c)).supported) { ayar = c; break; }
  }
  if (!ayar) throw new Error('H.264 kodlama desteklenmiyor.');
  const OLCEK = 90000, kareSure = OLCEK / fps, anahtarAralik = gop ?? fps * 2;
  const ornekler = []; let avcC = null, hata = null, kodlayici = null, yeniden = 0;
  const kur = () => {
    kodlayici = new VideoEncoder({
      output: (chunk, meta) => {
        const d = meta?.decoderConfig?.description;
        if (d && !avcC) avcC = d instanceof ArrayBuffer ? new Uint8Array(d.slice(0)) : new Uint8Array(d.buffer, d.byteOffset, d.byteLength).slice();
        const veri = new Uint8Array(chunk.byteLength); chunk.copyTo(veri);
        const pts = Math.round(chunk.timestamp * OLCEK / 1e6);
        ornekler.push({ veri, pts, dts: null, sure: Math.round(kareSure), anahtar: chunk.type === 'key' });
      },
      error: e => { hata = e; },
    });
    kodlayici.configure(ayar);
  };
  kur();
  let anahtarZorla = true;
  for (let f = 0; f < kareSayisi; f++) {
    if (iptal?.()) throw new Error('Kayıt iptal edildi.');
    if (hata) {
      // tarayıcı kodlayıcıyı geri aldıysa ("Codec reclaimed") yeniden kur; sonraki kare anahtar
      if (/reclaim/i.test(String(hata?.message || hata)) && yeniden < 3) { yeniden++; hata = null; try { kodlayici.close(); } catch { /* kapalı */ } kur(); anahtarZorla = true; }
      else throw hata;
    }
    await kareCiz(f);
    const kare = new VideoFrame(tuval, { timestamp: Math.round(f * 1e6 / fps), duration: Math.round(1e6 / fps) });
    kodlayici.encode(kare, { keyFrame: anahtarZorla || f % anahtarAralik === 0 }); kare.close(); anahtarZorla = false;
    while (kodlayici.encodeQueueSize > 4) await bekle();
    ilerleme?.(f + 1, kareSayisi);
    await bekle();
  }
  await kodlayici.flush(); kodlayici.close();
  if (hata) throw hata;
  // kod çözme sırası = çıktı sırası; dts kare ızgarasında, pts zaman damgasından (B-kare varsa ctts doğar)
  ornekler.forEach((o, i) => { o.dts = Math.round(i * kareSure); });   // negatif ofset ctts sürüm 1'de işaretli taşınır
  const bayt = mp4Paketle({ ornekler, avcC, W, H, zamanOlcegi: OLCEK });
  return { blob: new Blob([bayt], { type: 'video/mp4' }), codec: ayar.codec, kare: ornekler.length };
}
