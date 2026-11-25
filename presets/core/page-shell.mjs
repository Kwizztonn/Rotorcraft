/* SAYFA PRESET KABUĞU — üç vitrinin ortak iskeleti.
 *
 *   mountShell({
 *     stiller: [{ id, ad }],        // üst gezinti (≤ 7, Hick)
 *     onerilen: ['porcelain-ink', …],// palet seçicinin "Önerilen" grubu; ilki varsayılan
 *     ornekDeste: '../../demo/tatli-deste.html',
 *     ciz(stilId, sahne)            // sahneyi (1920×1080 öğe) doldurur; bir işlev
 *                                   // döndürürse stil değişmeden önce çağrılır (temizlik)
 *     ekEylemler: [{ id, ad, fn }], // isteğe bağlı ikincil düğmeler (birincilden önce)
 *     kopyaMetni: () => string,     // isteğe bağlı: kopyalanacak metin (varsayılan: sahne işaretlemesi)
 *     kopyaAdi: 'İşaretlemeyi kopyala',
 *     ekSeciciler: [{ id, etiket, param, secenekler: [[deger, ad]], degisti(deger) }]
 *                                   // isteğe bağlı gruplar: [[grupAdı, [deger, …]], …] seçenekleri optgroup içinde verir
 *                                   // isteğe bağlı: palet seçicinin yanına ek seçici; değeri
 *                                   // ?<param>= ile URL'de kalır, ilk seçenek varsayılan
 *   })
 *
 * URL: ?stil=<id>&palette=<ad>&export=1
 *   export=1 → html[data-export="true"], html.js yok: bütün girişler son
 *   hâlinde, kontroller gizli (card-presets.css ile aynı sözleşme).
 */

const PALET_JSON = new URL('../color_themes/palette-library.json', import.meta.url);

const secenekHtml = k => {
  const op = ([d, a]) => `<option value="${d}">${a}</option>`;
  if (!k.gruplar) return k.secenekler.map(op).join('');
  return k.gruplar.map(([g, ds]) => `<optgroup label="${g}">${ds.map(d => op(k.secenekler.find(([x]) => x === d))).join('')}</optgroup>`).join('');
};

export function mountShell({ stiller, onerilen, ornekDeste, ciz, ekEylemler = [], kopyaMetni = null, kopyaAdi = 'İşaretlemeyi kopyala', ekSeciciler = [] }) {
  const root = document.documentElement;
  const params = new URLSearchParams(location.search);
  const exportMode = params.get('export') === '1';
  if (exportMode) root.dataset.export = 'true';
  else root.classList.add('js');

  const stilIds = stiller.map(s => s.id);
  let stil = stilIds.includes(params.get('stil')) ? params.get('stil') : stilIds[0];
  let palet = params.get('palette') || onerilen[0];

  document.body.classList.add('ps');
  document.body.innerHTML = `
    <header class="ps-bar">
      <nav class="ps-nav" aria-label="Stiller"></nav>
      <div class="ps-eylem">
        <label>Palet <select id="ps-palet"></select></label>
        ${ekSeciciler.map(k => `<label>${k.etiket} <select id="${k.id}">${secenekHtml(k)}</select></label>`).join('')}
        ${ornekDeste ? `<a class="ps-bag" href="${ornekDeste}">Örnek deste ↗</a>` : ''}
        ${ekEylemler.map(e => `<button class="btn-secondary" id="${e.id}" type="button">${e.ad}</button>`).join('')}
        <button class="btn-primary" id="ps-kopyala" type="button">${kopyaAdi}</button>
        <span class="ps-durum" role="status" aria-live="polite"></span>
      </div>
    </header>
    <main class="ps-kap" aria-label="Önizleme"><div class="ps-sahne"></div></main>`;

  const nav = document.querySelector('.ps-nav');
  const sahne = document.querySelector('.ps-sahne');
  const kap = document.querySelector('.ps-kap');
  const secici = document.querySelector('#ps-palet');
  const durum = document.querySelector('.ps-durum');

  nav.innerHTML = stiller.map(s => `<a href="?stil=${s.id}" data-stil="${s.id}">${s.ad}</a>`).join('');

  const optgroup = (etiket, adlar) =>
    `<optgroup label="${etiket}">${adlar.map(a => `<option value="${a}">${a}</option>`).join('')}</optgroup>`;
  secici.innerHTML = optgroup('Önerilen', onerilen);
  fetch(PALET_JSON).then(r => r.json()).then(j => {
    const digerleri = j.palettes.map(p => p.id).filter(a => !onerilen.includes(a)).sort();
    secici.insertAdjacentHTML('beforeend', optgroup('Tüm paletler', digerleri));
    /* seçenek metni: kimlik (aureolin-bistre-dark) değil, sayfanın dilindeki görünen ad */
    const tr = (document.documentElement.lang || 'tr').startsWith('tr');
    const adi = new Map(j.palettes.map(p => [p.id, (tr ? p.ad : p.name) || p.name || p.id]));
    for (const o of secici.options) if (adi.has(o.value)) o.textContent = adi.get(o.value);
    secici.value = palet;
  }).catch(() => { /* file:// ya da çevrimdışı: önerilenler yeter */ });

  const olcekle = () => {
    const w = kap.clientWidth, h = Math.max(kap.clientHeight, 320);
    const s = Math.min(w / 1920, h / 1080);
    const x = (w - 1920 * s) / 2, y = Math.max(0, (h - 1080 * s) / 2);
    sahne.style.transform = exportMode ? 'none' : `translate(${x}px, ${y}px) scale(${s})`;
  };

  const ekDeger = {};
  for (const k of ekSeciciler) {
    const ilk = k.secenekler[0][0], istenen = params.get(k.param);
    ekDeger[k.param] = k.secenekler.some(([d]) => d === istenen) ? istenen : ilk;
    const el = document.getElementById(k.id);
    el.value = ekDeger[k.param];
    k.degisti?.(ekDeger[k.param]);
    el.addEventListener('change', () => { ekDeger[k.param] = el.value; k.degisti?.(el.value); goster(); });
  }

  const yaz = () => {
    const q = new URLSearchParams(location.search);
    q.set('stil', stil);
    q.set('palette', palet);
    for (const [p, d] of Object.entries(ekDeger)) q.set(p, d);
    history.replaceState(null, '', `?${q}`);
  };

  let temizle = null;
  const goster = () => {
    sahne.dataset.palette = palet;
    document.body.dataset.palette = palet;
    secici.value = palet;
    nav.querySelectorAll('a').forEach(a => {
      if (a.dataset.stil === stil) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    if (typeof temizle === 'function') temizle();
    sahne.replaceChildren();
    temizle = ciz(stil, sahne);
    yaz();
  };

  nav.addEventListener('click', e => {
    const a = e.target.closest('a[data-stil]');
    if (!a) return;
    e.preventDefault();
    stil = a.dataset.stil;
    goster();
  });
  secici.addEventListener('change', () => { palet = secici.value; goster(); });
  for (const e of ekEylemler) document.getElementById(e.id).addEventListener('click', () => e.fn(stil));
  addEventListener('keydown', e => {
    /* Sahnedeki etkileşimli bir öğe (ör. kronoloji) oku kendisi kullandıysa stil değişmez. */
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.target.closest('select, input, textarea, dialog, [contenteditable]')) return;
    const i = stilIds.indexOf(stil);
    if (e.key === 'ArrowRight') { stil = stilIds[(i + 1) % stilIds.length]; goster(); }
    if (e.key === 'ArrowLeft') { stil = stilIds[(i - 1 + stilIds.length) % stilIds.length]; goster(); }
  });
  document.querySelector('#ps-kopyala').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(kopyaMetni ? kopyaMetni(stil) : sahne.innerHTML.trim());
      durum.textContent = 'Kopyalandı';
    } catch {
      durum.textContent = 'Tarayıcı panoya izin vermedi';
    }
    setTimeout(() => { durum.textContent = ''; }, 2400);
  });

  addEventListener('resize', olcekle);
  goster();
  olcekle();
  document.fonts?.ready.then(olcekle);
  return { goster: id => { stil = id; goster(); } };
}
