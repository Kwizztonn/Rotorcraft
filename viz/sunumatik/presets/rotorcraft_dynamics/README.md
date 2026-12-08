# rotorcraft_dynamics — uçuş rejimleri

`rotorcraft_blocks` kitinden kurulan tam helikopter ve rotor diskinden geçen akış. Dört rejim:
**hover**, **ileri uçuş**, **otorotasyon**, **yer etkisi**. Sayılar `rotorcraft_blocks/rotor-akis.mjs`
ve `rotorcraft-model.mjs`'den gelir; ekranda gösterilen her büyüklük panelde formülüyle yazılıdır.

## Ne gösterir

- **Akış izleri**: hız alanında RK2 ile tümleştirilen yörüngeler; her iz üstünde parçacıklar eşit
  zaman aralığıyla yürür (sık çizgi = yavaş, seyrek = hızlı), çizgi rengi yerel hız. Rotor ve akış
  aynı 1/8 ağır çekimle (oranlar korunur).
  - hover: diskte v_h, uzak izde 2 v_h, akım tüpü R/√2'ye büzülür (aşağı)
  - ileri uçuş: Glauert v_i, disk α = atan(D/W) kadar öne eğik; bağıl rüzgâr oku
  - otorotasyon: bağıl rüzgâr aşağıdan ve önden; diskten net akış **yukarı** (V_d − v_i > 0)
  - yer etkisi: iz zeminde yana açılır; aynı güçte itki oranı panelde
- **Disk üzerinde hız alanı**: pala kesitine dik bağıl hız V(r, ψ) = Ωr + V∞ sin ψ (sıralı renk:
  koyu → açık), ilerleyen pala (ψ = 90°) ΩR + V∞, geri çekilen (ψ = 270°) ΩR − V∞; ters akış
  dairesi (çapı μR, geri çekilen yanda) ayrı tonda halka.
- **Güç dengesi**: P_i + P_0 + P_p yığılı çubuk; yön metni "Motor → rotor → hava" ya da
  otorotasyonda "İrtifa → hava → rotor" (W·V_d = P).
- Kuvvet okları `core/isaretci-3b.mjs` ile: itki (disk normali), ağırlık, bağıl rüzgâr.

## Denklemler (rotor-akis.mjs)

| Büyüklük | Formül |
|---|---|
| hover indüklenmiş hız | v_h = √(T / 2ρA) (momentum teorisi) |
| ileri uçuş indüklenmiş hız | v_i² (V² + v_i²) = v_h⁴ ⇒ v_i² = (−V² + √(V⁴ + 4v_h⁴)) / 2 (Glauert, küçük disk açısı) |
| eksen üstü iz hızı | w(ζ) = v_i (1 + ζ / √(1 + ζ²)) (yarı sonsuz girdap silindiri) |
| akım tüpü | r(ζ) = R √(v_i / w(ζ)) (süreklilik) |
| pala bağıl hızı | V(r, ψ) = Ωr + V∞ sin ψ; ters akış: çapı μR olan daire |
| güç | P_i = T v_i (ideal, κ = 1), P_0 = ρA(ΩR)³ σC_d0/8 · (1 + 3μ²), P_p = ½ρfV³ |
| disk eğimi | tan α = D / W, D = ½ρfV² |
| otorotasyon iniş hızı | W · V_d = P_i + P_0 + P_p (enerji yöntemi, birinci mertebe) |
| yer etkisi | T_IGE / T_OGE = 1 / (1 − (R/4z)²) (aynı güç; Cheeseman–Bennett) |

## Varsayımlar (olgu değil)

- σ = 0,07 (kitin veter varsayımıyla aynı; doğrulanmadı), C_d0 = 0,01, f = 1,15 m²
  (rotorcraft-model.powerEstimate ile aynı eşdeğer düz levha), κ = 1 (ideal indüklenmiş güç).
- Kütle varsayılanı 3 000 kg bir öğretim noktasıdır; R = 5,5 m ve 385 dev/dk kitin TCDS
  kaynaklı ölçüleridir (bkz. rotorcraft_blocks README).
- İz biçimi bir öğretim yaklaşımıdır: düzgün indüklenmiş hız, eksen üstü girdap silindiri
  rampası ve süreklilik radyal hızı; tüp dışında yumuşak sönüm. Büyüklükler momentum teorisinden,
  alanın ayrıntısı değil. Zeminde iz yana çevrilir (görüntü sınır koşulu), görüntü yöntemi çözülmez.
- Otorotasyonda disk eğimi ve rotor devri sabit; momentum teorisi dikey otorotasyonda (çalkantılı
  iz durumu) geçersiz olduğundan otorotasyon hızı 20–60 m/s aralığıyla sınırlı.
- `rotorcraft-model.flightState('autorotation')` ayrı ve daha kaba bir iniş kestirimi verir
  (−max(4,5; 0,72 v_i)); bu sayfa onun yerine enerji yöntemini gösterir, model API'si değişmedi.

## Kaynaklar

Ders kitabı düzeyindeki standart sonuçlar: J. G. Leishman, *Principles of Helicopter Aerodynamics*;
W. Johnson, *Helicopter Theory*; yer etkisi için Cheeseman & Bennett (1955). Bu oturumda kitapları
ve makaleyi açıp sayfa/denklem numarası doğrulamadım; numara vermiyorum.

## Parametreler

`?kip=hover|ileri|otorotasyon|yer` · `?kutle=` (kg) · `?hiz=` (m/s) · `?z=` (m, rotor yüksekliği)
· `?t=<sn>` akış ve rotor fazını dondurur · `?export=1` yalnız sahne. Klavye: sekmelerde ← →,
boşluk akışı durdurur/oynatır.

## Doğrulama

`node scripts/validate-rotorcraft.mjs`: momentum teorisi, Glauert özdeşliği, diskte/uzak izde
alan, akım tüpü, otorotasyonda akış yönü ve enerji dengesi, ilerleyen/geri çekilen pala hızı ve
ters akış dairesi, yer etkisi oranı + bozuk fizik ters testleri.
