/* senaryo-seridi.mjs — iç sayfaların alt satırındaki "Hazır senaryo" çipleri.
 *
 * Neden var: bu sayfalarda üstte denetimler (kaydırıcı, seçim), altta da
 * `<a href="?re=..">` çipleri vardı. Çip yalnızca üstteki denetimleri bir
 * senaryoya ayarlıyordu ama ikisi arasında görünür bir bağ yoktu; kullanıcıya
 * "aynı işi yapan iki yer" gibi görünüyordu. Ayrıca her çip yalnız kendi
 * yazdığı parametreleri değiştiriyordu: önceki çipten kalan değerler (Mach,
 * yağmur, yüzey hatası...) sonraki senaryoya sızıyordu.
 *
 * Kural (her sayfada aynı):
 *   - Senaryo = sayfanın senaryo parametrelerinin TAM durumu: çipin href'inde
 *     yazmayan parametre sayfanın varsayılanını alır. Çipe tıklamak, sayfayı o
 *     href ile yeniden açmakla aynı denetim durumunu verir.
 *   - Denetimlerin şu anki durumu bir çipin tam durumuna eşitse o çip etkindir
 *     (aria-current="true"); hiçbirine eşit değilse hiçbir çip etkin değildir.
 *   - Şeridin başında görünür bir etiket ("Hazır senaryo") vardır.
 *
 * Kullanım:
 *   const serit = senaryoSeridi(document.getElementById('presets'), {
 *     varsayilan: { re: 100, c: 'daire' },          // URL birimleriyle
 *     durum: () => ({ re: st.re, c: st.cisim }),     // aynı anahtarlar, URL birimleriyle
 *     uygula: (s) => { st.re = s.re; st.cisim = s.c; bagla(); kur(); },
 *   });
 *   // denetimler değişince işaret kendiliğinden tazelenir (belge düzeyinde
 *   // input/change/click dinlenir); durumu koddan değiştirirsen serit.isaretle().
 */

/** Sayısal karşılaştırma göreli 1e-6 hoşgörüyle (log10/derece–radyan gidiş-dönüşü yuvarlar). */
export function esitDeger(a, b) {
  if (typeof a === 'number' || typeof b === 'number') {
    const x = Number(a), y = Number(b);
    return Number.isFinite(x) && Number.isFinite(y) &&
      Math.abs(x - y) <= 1e-6 * Math.max(1, Math.abs(x), Math.abs(y));
  }
  return String(a) === String(b);
}

/** href'teki sorgudan tam senaryo durumu: yazmayan anahtar varsayılanı alır. */
export function senaryoParametreleri(href, varsayilan) {
  const p = new URLSearchParams(String(href).replace(/^[^?]*\?/, ''));
  const s = { ...varsayilan };
  for (const k of Object.keys(varsayilan)) {
    if (!p.has(k)) continue;
    s[k] = typeof varsayilan[k] === 'number' ? Number(p.get(k)) : p.get(k);
  }
  for (const k of p.keys()) {
    if (!(k in varsayilan)) console.warn(`[senaryo-seridi] "${href}": "${k}" senaryo parametresi değil, yok sayıldı`);
  }
  return s;
}

export function senaryoSeridi(footer, { etiket = 'Hazır senaryo', varsayilan, durum, uygula } = {}) {
  if (!footer) return { isaretle() {}, cipler: [] };
  const anahtarlar = Object.keys(varsayilan);

  const span = document.createElement('span');
  span.className = 'senaryo-etiket';
  span.id = (footer.id || 'senaryo') + '-etiket';
  span.textContent = etiket;
  footer.prepend(span);
  footer.setAttribute('aria-labelledby', span.id);

  const cipler = [...footer.querySelectorAll('a')].map((a) => ({
    a, s: senaryoParametreleri(a.getAttribute('href'), varsayilan),
  }));
  // Aynı tam duruma çıkan iki çip, ikisi birden etkin görünür — yazarken yakala.
  cipler.forEach((c, i) => cipler.slice(0, i).forEach((o) => {
    if (anahtarlar.every((k) => esitDeger(c.s[k], o.s[k]))) {
      console.warn(`[senaryo-seridi] "${o.a.textContent.trim()}" ile "${c.a.textContent.trim()}" aynı senaryo`);
    }
  }));

  function isaretle() {
    const d = durum();
    for (const c of cipler) {
      const on = anahtarlar.every((k) => esitDeger(c.s[k], d[k]));
      if (on) c.a.setAttribute('aria-current', 'true');
      else c.a.removeAttribute('aria-current');
    }
  }

  for (const c of cipler) {
    c.a.addEventListener('click', (e) => {
      e.preventDefault();
      uygula({ ...c.s });
      isaretle();
    });
  }
  // Denetimin kendi işleyicisi (hedefte) önce koşar, durum güncellenir; bu
  // dinleyiciler kabarcıkla belgeye ulaşınca işaret yeniden hesaplanır.
  const tazele = (e) => { if (!footer.contains(e.target)) isaretle(); };
  for (const tur of ['input', 'change', 'click']) document.addEventListener(tur, tazele);

  isaretle();
  return { isaretle, cipler };
}
