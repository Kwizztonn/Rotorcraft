# rotorcraft_anatomy — rotor başlığı anatomisi

Eğik tabla mekanizmasının üç boyutlu yakın planı. Sahne `rotorcraft_blocks` kitinden üç blok
kurar (ana dişli kutusu, rotor başlığı, ana palalar) ve her karede `rotorGuncelle` ile gerçekten
hareket ettirir: sabit tabla servolarla kalkar ve eğilir, dönen tabla milde döner, dört hatve
çubuğu bu eğimi pala kavramalarına taşır, kavramalar elastomerik yatakta hatve ekseninde döner.

## Ne gösterir

- **Yalnız kolektif** sekmesi: tabla mil boyunca kalkar, eğilmez; dört pala aynı hatvede.
- **Çevrimsel** sekmesi: θ₁c ve θ₁s kaydırıcıları tablayı eğer; her pala turda bir kez iner, bir kez çıkar.
- Panelde canlı **θ(ψ) = θ₀ + θ₁c cos ψ + θ₁s sin ψ** eğrisi. Dört pala noktası formülden değil,
  kitin döndürdüğü pala hatvesinden (`rotorGuncelle(...).palaHatve`) okunur; pala 1 şampanya
  (3B'de de pala 1'in hatve çubuğu şampanya).
- Okuma: pala 1 azimutu ve hatvesi, tur boyunca hatve aralığı, tabla eğimi ve yükselmesi,
  hatve çubuğu boyu (tüm girdilerde sabit kalır — tabla eğimi ile pala hatvesinin tutarlılığı).
- Sekiz adlı etiket iki yan oluğa dizilir (sol: sabit parçalar; sağ: dönen parçalar), önder
  çizgileri `core/isaretci.mjs` `onderSvg` ile. 900 px'ten dar ekranda etiketler gizlenir.

## Rotor başlığı bloğu (heli-parcalar.mjs, bu iş kapsamında ayrıntılandırıldı)

Dört palalı, iki plakalı elastomerik başlık referansıyla (belirli bir tipin üretim çizimi değildir):
dövme titanyum göbek gövdesi + hafifletme delikli yıldız plakalar (pahlı `ExtrudeGeometry`),
her kolda lamine küresel elastomerik yatak (çelik ara sac + kauçuk katman), alüminyum kavrama ve
çift kenet plakası, kadmiyum kaplı pala cıvataları (pul + emniyetli somun), titanyum hatve boynuzu
ve rotil, elastomerik sürükleme sönümleyicisi (körüklü), kademeli çaplı kanallı mil ve mil somunu,
eloksallı sabit tabla + servo kulakları, parlak yatak ek yeri, dört kollu dönen tabla, gerdirme
somunlu hatve çubukları, mafsal göbekli makaslar, ölçeksiz gövdeli hidrolik servolar (manifold,
rakor, hortum), tabla kalktıkça boy değiştiren kauçuk körük. Kinematik noktalar (hatve kolu
0,14 m, rotil yarıçapı, `LUG_FAZ`) değişmedi; `validate-rotorcraft.mjs` hatve çubuğu boyunun her
azimutta sabit kaldığını ölçer.

## Azimut ve faz

ψ = 0 kuyruk yönüdür, dönüş yönünde (üstten saat tersi) artar. Kit hatveyi hatve çubuğunun
azimutunda okur (çubuk palayı `LUG_FAZ` ≈ 26,6° önden tutar); sayfa θ₁c, θ₁s katsayılarını
`rotor-akis.mjs` `cevrimselKit()` ile kit girdisine çevirir. Böylece grafikteki eğri ile 3B
palaların hatvesi aynıdır (validator 10⁻⁹ ile sınar).

## Parametreler

`?kip=kolektif|cevrimsel` · `?t0=` `?t1c=` `?t1s=` (derece) · `?t=<sn>` zamanı (rotor azimutunu)
dondurur · `?donus=0|1` · `?export=1` yalnız sahne. Klavye: boşluk döndür/durdur, sekmelerde ← →.
Ekranda rotor 1/40 ağır çekimle döner (385 → 9,6 dev/dk); altyazıda yazılı.

## Kaynaklar ve sınırlar

- θ(ψ) = θ₀ + θ₁c cos ψ + θ₁s sin ψ ve kolektif/çevrimsel ayrımı rotor ders kitaplarının
  standart gösterimidir (ör. Leishman, *Principles of Helicopter Aerodynamics*; Johnson,
  *Helicopter Theory*). Bu oturumda kitapları açıp sayfa/denklem numarası doğrulamadım; numara
  vermiyorum.
- Pala çırpması, sürükleme hareketi, elastik burulma, 90° faz gecikmesi (çırpma cevabı) ve servo
  dinamiği çözülmez. Başlık geometrisi ve malzeme seçimi modeldir; ölçüler sınıf-tipiktir.
- Bağımlılık: `rotorcraft_blocks/heli-parcalar.mjs`, `heli-studyo.mjs`, `rotor-akis.mjs`,
  `rotorcraft-model.mjs`; three.js `moon_advanced/vendor`. Ağ yok.
