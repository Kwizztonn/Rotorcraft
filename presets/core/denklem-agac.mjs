/* Denklem ağacı yürüteci — bağımlılıksız (üretilmiş atomlar.mjs'i İÇE AKTARMAZ),
   böylece atom listesi atomlar henüz üretilmeden de toplanabilir. */

/* Bir veri ağacındaki bütün atomları toplar: 'ifade' dizileri (düğüm ağacı) ve
 * 'tex' alanları (tek atom). Üreteç bu listeyi node ile alır. */
export function atomlariTopla(veri, kume = new Set()) {
  const dugum = d => {
    if (d == null) return;
    if (typeof d === 'string') { kume.add(d); return; }
    if (Array.isArray(d)) { d.forEach(dugum); return; }
    if ('t' in d) kume.add(d.t);
    if (d.pay) dugum(d.pay);
    if (d.payda) dugum(d.payda);
  };
  const gez = o => {
    if (o == null || typeof o !== 'object') return;
    if (Array.isArray(o)) { o.forEach(gez); return; }
    for (const [k, v] of Object.entries(o)) {
      if (k === 'ifade') dugum(v);
      else if (k === 'tex' && typeof v === 'string') kume.add(v);
      else gez(v);
    }
  };
  gez(veri);
  return kume;
}
