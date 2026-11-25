/* domain-story.mjs — alan pilotlarının ortak davranışı.
   Sayfanın bütün içeriği (kahraman SVG, kilit sayılar, katman metinleri) scripts/build-domain-expansions.mjs
   tarafından index.html'e DURAĞAN yazılır; bu modül yalnız etkileşimi bağlar:
     · ①–⑤ katman düğmeleri ve çizimdeki numaralı işaretler: katmanı seç / aynı katmana basınca genel bakışa dön
     · klavye: ← / → katmanlar arasında döner (0 = genel bakış)
     · URL durumu: ?katman=N (1–5; 0 genel), ?export=1 poster görünümü (odak yok, yan sütun yok)
   Rastgelelik ve zaman yok: aynı URL her zaman aynı kareyi verir. */
export function mount(config) {
  const q = new URLSearchParams(location.search);
  const exportMode = q.get('export') === '1';
  if (exportMode) document.body.classList.add('export');
  const svg = document.querySelector('.ds-hero svg');
  const tabs = [...document.querySelectorAll('.ds-tabs button')];
  const note = document.querySelector('.ds-note');
  const n = config.topics.length;
  let active = Math.max(0, Math.min(n, Math.trunc(+q.get('katman') || 0)));

  function render() {
    const odak = active > 0 && !exportMode;
    svg.classList.toggle('odak', odak);
    svg.querySelectorAll('[data-k]').forEach((el) => el.classList.toggle('on', odak && el.dataset.k.split(' ').includes(String(active))));
    svg.querySelectorAll('.isaret').forEach((el) => el.classList.toggle('on', odak && +el.dataset.i === active));
    tabs.forEach((b, i) => b.setAttribute('aria-pressed', String(i + 1 === active)));
    if (note) note.textContent = active ? config.topics[active - 1].metin : config.genel;
    const p = new URLSearchParams();
    if (active) p.set('katman', String(active));
    if (exportMode) p.set('export', '1');
    const s = p.toString();
    history.replaceState(null, '', s ? `?${s}` : location.pathname);
  }
  const sec = (k) => { active = active === k ? 0 : k; render(); };
  tabs.forEach((b, i) => b.addEventListener('click', () => sec(i + 1)));
  svg.addEventListener('click', (e) => {
    const m = e.target.closest('.isaret');
    if (m) sec(+m.dataset.i);
  });
  document.addEventListener('keydown', (e) => {
    if (e.target.closest('input, textarea, select, summary') || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowRight') { active = (active + 1) % (n + 1); render(); }
    else if (e.key === 'ArrowLeft') { active = (active + n) % (n + 1); render(); }
    else if (e.key === 'Escape' && active) { active = 0; render(); }
  });
  render();
}
