# rotorcraft_scenes — beş sahnelik rotorcraft hikâyesi

Eski 2B yer tutucunun beş konusu korunarak üç boyuta taşındı. Her sahnede tek kahraman öğe,
10 saniyelik ölçülü bir kamera hareketi (yumuşak başlangıç/bitiş, sonra sabit) ve alt yazı.

| # | id | Kahraman öğe | Sayı (kaynak) |
|---|---|---|---|
| 1 | `kaldirma` | akım tüpü: büzülen halkalar + akış izleri | v_h = √(T/2ρA) ≈ 11,2 m/s; P_i = T·v_h |
| 2 | `cevrimsel` | eğik itki oku ve bileşenleri (yatay bileşen × 3 çizildi, etikette yazılı) | 60 m/s'de α = atan(D/W) ≈ 4,9° |
| 3 | `tork` | kuyruk rotoru itki oku; gövde tepki torku yayı | Q = P/Ω ≈ 11,0 kN·m, T_k = Q/ℓ ≈ 1,66 kN |
| 4 | `otorotasyon` | disk bölgeleri (tutunma kaybı / sürükleyici / sürüklenen) + yukarı akış | V_d = P/W ≈ 8,8 m/s (30 m/s) |
| 5 | `tiltrotor` | nacelle açısı ve itki yönü (90° → 0°) | — (model yok; yalnız yön) |

Sayılar `rotorcraft_blocks/rotor-akis.mjs`'den (bkz. rotorcraft_dynamics README: denklemler ve
varsayımlar). Kütle 3 000 kg, R = 5,5 m, 385 dev/dk, deniz seviyesi.

## Dürüstlük notları

- **Tiltrotor**: kitte tiltrotor modeli yoktu. Bu klasörde `tiltrotor.mjs` ile sade ama özenli
  ayrı bir blok kuruldu (süperelips gövde, kalın profilli kanat, H-kuyruk, iki nacelle, üç palalı
  ters dönen proprotorlar; `heli-geometri.mjs` araçları ve aynı malzemeler). Ölçüler sınıf-tipik
  model seçimidir (proprotor yarıçapı rotorcraft-model `AIRFRAMES.tiltrotor.radiusM` = 5,8 m).
  Geçiş koridoru, kanat/rotor kaldırma paylaşımı ve stall sınırları **modellenmedi**; sahne yalnız
  itki yönünün nacelle ile döndüğünü gösterir ve bunu alt yazıda söyler.
- **Otorotasyon bölgeleri**: iç %16–25 tutunma kaybı, %25–70 sürükleyici, %70–100 sürüklenen
  halkaları ders kitabı çizimlerindeki tipik düzene göre çizildi; sınırlar pala elemanı
  analiziyle çözülmedi (nitel) — alt yazıda ve maddelerde yazılı.
- **Tork**: P, ideal hover gücüdür (κ = 1, rotor-akis varsayımları); kuyruk kolu ℓ kitteki kuyruk
  rotoru eksen konumudur (x = −6,62 m). Ana rotor üstten saat tersi döner; gövde tepkisi saat yönü.

## Parametreler

`?sahne=kaldirma|cevrimsel|tork|otorotasyon|tiltrotor` (ya da 0..4) · `?t=<sn>` sahne içi
zamanı dondurur (kamera, rotor, akış, nacelle aynı kare) · `?export=1` yalnız sahne.
Klavye: ← → sahne, boşluk hareketi durdurur. `prefers-reduced-motion`: kamera son karede,
rotor ve akış durur.

## Kaynaklar

Leishman, *Principles of Helicopter Aerodynamics*; Johnson, *Helicopter Theory* (standart
sonuçlar; bu oturumda sayfa/denklem numarası doğrulanmadı). Tiltrotor ve otorotasyon bölgeleri
için sayısal kaynak kullanılmadı (nitel).
