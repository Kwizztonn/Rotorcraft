/* VERİ DÜZENLEYİCİ — sayfa presetlerinin örnek verisini tarayıcıda düzenletir.
 *
 *   acDuzenleyici({
 *     baslik: 'Yol haritası verisi',
 *     veri,                          // düzenlenecek nesne (kopyası düzenlenir; asıl veri değişmez)
 *     gizli: ['stil', 'duzen'],      // formda gösterilmeyen anahtarlar (yapısal)
 *     secenekler: { durum: [['bitti', 'Bitti'], …] },   // bu anahtarlar seçici olur
 *     uygula(yeniVeri) → [uyarı…],   // sahneyi yeniden çizer; çizicinin uyarılarını döndürür
 *     sifirla(),                     // örneğe dön
 *   })
 *
 * Form veri yapısından üretilir: metin → metin kutusu, sayı → sayı kutusu,
 * nesne → alan grubu, nesne dizisi → satır satır grup (ekle / sil),
 * [anahtar, değer] çiftleri → anahtar sabit, değer düzenlenir. Metin textContent
 * ile yazılır; çizici zaten kaçışlar. Sınırları (ör. en çok 6 adım) çizici bilir:
 * aşım formu engellemez, uyarı olarak gösterilir. */

const ETIKET = {
  ust: 'Üst satır', baslik: 'Başlık', adimlar: 'Adımlar', etiket: 'Etiket', tarih: 'Tarih', durum: 'Durum',
  ufuk: 'Ufuk', bitis: 'Bitiş', kalkis: 'Kalkış', varis: 'Varış', kod: 'Kod', yer: 'Yer', ilerleme: 'İlerleme (0–1)',
  alanlar: 'Alanlar', kocan: 'Koçan', duraklar: 'Duraklar', saat: 'Saat', deger: 'Değer', sayi: 'Sayı', birim: 'Birim',
  yolcu: 'Yolcu', monogram: 'Monogram', metin: 'Metin', damga: 'Damga', kartlar: 'Kartlar', tasiyici: 'Taşıyıcı',
  /* bilim sunumu başlangıcı (deck_starter) */
  sonuclar: 'Ham sonuçlar', etkinlik: 'Etkinlik', yontem: 'Yöntem', tohumlar: 'Tohum sonuçları',
  kapak: 'Kapak', neden: 'Neden önemli', soru: 'Soru', kanit: 'Kanıt', denklem: 'Denklem', kiyas: 'Karşılaştırma',
  sayi: 'Büyük sayı', sinir: 'Sınırlamalar', sonuc: 'Sonuç', kaynaklar: 'Kaynaklar', ek: 'Ek slayt',
  gorunur: 'Slayt', alt: 'Alt başlık', ad: 'Ad', kurum: 'Kurum', olgu: 'Olgu (kısa sayı)', aciklama: 'Açıklama',
  kaynak: 'Kaynak satırı', vurgu: 'Vurgu kelimesi', olcut: 'Ölçüt', olcutKisa: 'Ölçütün kısa adı', iyi: 'Hangi yön iyi',
  ondalik: 'Ondalık basamak', terimler: 'Terimler', satirlar: 'Satırlar', taban: 'Taban', onerilen: 'Önerilen',
  bedel: 'Tür', maddeler: 'Maddeler', iletisim: 'İletişim', baglanti: 'Bağlantı', not: 'Sunucu notunuz',
};
const ad = (k) => ETIKET[k] ?? String(k);
const kopya = (x) => JSON.parse(JSON.stringify(x));
const el = (etiket, ozellik = {}, metin) => { const e = Object.assign(document.createElement(etiket), ozellik); if (metin !== undefined) e.textContent = metin; return e; };
const ciftMi = (x) => Array.isArray(x) && x.length === 2 && typeof x[0] === 'string' && (typeof x[1] === 'string' || typeof x[1] === 'number');

function yolaYaz(nesne, yol, deger) {
  let o = nesne;
  for (let i = 0; i < yol.length - 1; i++) o = o[yol[i]];
  o[yol.at(-1)] = deger;
}

export function acDuzenleyici({ baslik, veri, gizli = [], secenekler = {}, uygula, sifirla }) {
  let taslak = kopya(veri);
  const dlg = el('dialog', { className: 'ps-duzen' });
  dlg.setAttribute('aria-label', baslik);
  const form = el('form', { method: 'dialog' });
  const govde = el('div', { className: 'ps-duzen-govde' });
  const uyari = el('ul', { className: 'ps-duzen-uyari' });
  uyari.setAttribute('aria-live', 'polite');
  const alt = el('div', { className: 'ps-duzen-alt' });
  const bSifirla = el('button', { type: 'button', className: 'btn-secondary' }, 'Örneğe dön');
  const bKapat = el('button', { type: 'button', className: 'btn-secondary' }, 'Kapat');
  const bUygula = el('button', { type: 'submit', className: 'btn-primary' }, 'Uygula');
  alt.append(bSifirla, bKapat, bUygula);
  form.append(el('h2', {}, baslik), govde, uyari, alt);
  dlg.append(form);
  document.body.append(dlg);

  /* formdaki değerleri taslağa geri yaz (satır ekle/sil öncesi de çağrılır) */
  const topla = () => {
    for (const g of form.querySelectorAll('[data-yol]')) {
      const yol = JSON.parse(g.dataset.yol);
      yolaYaz(taslak, yol, g.type === 'number' ? (g.value === '' ? 0 : Number(g.value)) : g.value);
    }
  };

  function alan(k, deger, yol, kap) {
    const kimlik = `ps-d-${yol.join('-')}`;
    if (typeof deger === 'string' || typeof deger === 'number') {
      const l = el('label', { className: 'ps-duzen-alan', htmlFor: kimlik });
      l.append(el('span', {}, ad(k)));
      let g;
      if (secenekler[k]) {
        g = el('select', { id: kimlik });
        for (const [d, a] of secenekler[k]) g.append(el('option', { value: d }, a));
        if (!secenekler[k].some(([d]) => d === deger)) g.append(el('option', { value: deger }, String(deger)));
      } else {
        g = el('input', { id: kimlik, type: typeof deger === 'number' ? 'number' : 'text' });
        if (typeof deger === 'number') { g.step = 'any'; }
      }
      g.value = String(deger);
      g.dataset.yol = JSON.stringify(yol);
      l.append(g);
      kap.append(l);
      return;
    }
    if (Array.isArray(deger)) {
      if (deger.every(ciftMi)) {
        const fs = el('fieldset', { className: 'ps-duzen-grup' });
        fs.append(el('legend', {}, ad(k)));
        deger.forEach(([anahtar, v], i) => alan(anahtar, v, [...yol, i, 1], fs));
        kap.append(fs);
        return;
      }
      if (deger.every((x) => x && typeof x === 'object' && !Array.isArray(x))) {
        const fs = el('fieldset', { className: 'ps-duzen-grup' });
        fs.append(el('legend', {}, `${ad(k)} · ${deger.length}`));
        deger.forEach((oge, i) => {
          const satir = el('div', { className: 'ps-duzen-satir' });
          for (const [kk, vv] of Object.entries(oge)) if (!gizli.includes(kk)) alan(kk, vv, [...yol, i, kk], satir);
          const sil = el('button', { type: 'button', className: 'ps-duzen-sil' }, 'Sil');
          sil.setAttribute('aria-label', `${ad(k)} ${i + 1}. satırı sil`);
          sil.addEventListener('click', () => { topla(); dizi(yol).splice(i, 1); ciz(); });
          satir.append(sil);
          fs.append(satir);
        });
        const ekle = el('button', { type: 'button', className: 'btn-secondary ps-duzen-ekle' }, `${ad(k)}: satır ekle`);
        ekle.addEventListener('click', () => { topla(); const d = dizi(yol); d.push(kopya(d.at(-1) ?? {})); ciz(); });
        fs.append(ekle);
        kap.append(fs);
      }
      return;   // düz metin dizileri ve karışık diziler formda yok (çizici öyle kullanmıyor)
    }
    if (deger && typeof deger === 'object') {
      const fs = el('fieldset', { className: 'ps-duzen-grup ps-duzen-grup--satir' });
      fs.append(el('legend', {}, ad(k)));
      for (const [kk, vv] of Object.entries(deger)) if (!gizli.includes(kk)) alan(kk, vv, [...yol, kk], fs);
      kap.append(fs);
    }
  }
  const dizi = (yol) => yol.reduce((o, k) => o[k], taslak);

  function ciz() {
    govde.replaceChildren();
    for (const [k, v] of Object.entries(taslak)) if (!gizli.includes(k)) alan(k, v, [k], govde);
  }

  const uyarilariYaz = (liste) => {
    uyari.replaceChildren(...(liste ?? []).map((m) => el('li', {}, m)));
  };

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    topla();
    uyarilariYaz(uygula(kopya(taslak)));
  });
  bSifirla.addEventListener('click', () => {
    sifirla();
    taslak = kopya(veri);
    ciz();
    uyarilariYaz([]);
  });
  bKapat.addEventListener('click', () => dlg.close());
  dlg.addEventListener('close', () => dlg.remove());

  ciz();
  dlg.showModal();
  govde.querySelector('input, select')?.focus();
  return dlg;
}

/* Sayfa yardımcısı: stil başına düzenlenmiş veri, oturum boyunca saklanır.
   Depolama yoksa (gizli pencere, engelli) bellek yeter; sayfa yine çalışır. */
export function veriDeposu(anahtar) {
  const bellek = {};
  const tam = (stil) => `sunumatik:${anahtar}:${stil}`;
  return {
    al(stil) {
      if (stil in bellek) return bellek[stil];
      try { const s = sessionStorage.getItem(tam(stil)); return s ? JSON.parse(s) : null; } catch { return null; }
    },
    koy(stil, veri) {
      bellek[stil] = veri;
      try { sessionStorage.setItem(tam(stil), JSON.stringify(veri)); } catch { /* bellek yeter */ }
    },
    sil(stil) {
      delete bellek[stil];
      try { sessionStorage.removeItem(tam(stil)); } catch { /* yok */ }
    },
  };
}
