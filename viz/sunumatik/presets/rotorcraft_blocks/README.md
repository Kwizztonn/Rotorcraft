# rotorcraft_blocks — helikopter blok stüdyosu

Hafif çift motorlu çok amaçlı bir helikopteri (H145 / Bell 429 / AW109 sınıfı;
marka ve logo yok) **ayrı ayrı tasarlanmış on üç boyutlu bloktan** kurar ve
birleştirir. Üç kip:

- **Bloklar** — tek blok stüdyoda büyük ve döner; panelde görevi, sınıf-tipik
  ölçüleri ve kaynağı.
- **Birleştir** — blokların gerçek takılış yönünden sırayla yerine oturduğu
  montaj; sonunda rotor döner. Kolektif ve iki çevrimsel kaydırıcı eğik tablayı
  gerçekten kaldırır/eğer, palalar hatve alır.
- **Patlat** — `core/exploded-kit.mjs` `explodeObject` ile 12 parçalı
  patlatılmış görünüm (10 blok + 2 motor), etiketli.

## Bloklar (heli-parcalar.mjs)

| # | id | İçerik |
|---|---|---|
| 1 | `govde` | spline (PCHIP) profilinden loft burun ve kabin, delikli kabukta 10 koyu renkli cam + çerçeve, kayar kapı rayı ve kolları, sponsonlar, panel derzleri (yüzeye yapışık oluk boruları), tel kesiciler, pitot, anten, çakar ve arama farı, iç kaplama |
| 2 | `inis-takimi` | bükülmüş çapraz borular, öne kalkık kızaklar, aşınma pabuçları, eyerler, basamak |
| 3 | `kokpit` | 2 pilot + 6 yolcu koltuğu, 4 ekranlı gösterge paneli, orta/tavan konsolu, çevrimsel ve kolektif kollar, pedallar |
| 4 | `kaporta-motor` | menteşeli yan kapaklı kaporta (giriş eleği, egzoz açıklığı), iki turboşaft: redüksiyon dişlisi, elekli giriş, santrifüj kompresör, yanma odası + 10 yakıt memesi, serbest türbin, kıvrık egzoz |
| 5 | `mgb` | döküm dişli kutusu, kaburgalar, iki giriş + serbest tekerlek, kuyruk çıkışı, dört bağlantı çubuğu |
| 6 | `rotor-basligi` | iki plakalı elastomerik başlık: dövme titanyum göbek + hafifletme delikli yıldız plakalar (pahlı ekstrüzyon), lamine küresel elastomerik yataklar (çelik sac + kauçuk), alüminyum kavrama + çift kenet plakası, kadmiyum pala cıvataları (pul, somun), titanyum hatve boynuzu + rotil, körüklü elastomerik sürükleme sönümleyicisi, kademeli kanallı mil + mil somunu; eloksallı sabit tabla (servo kulakları), parlak yatak ek yeri, dört kollu dönen tabla; gerdirme somunlu hatve çubukları, mafsal göbekli makaslar (diz IK), manifoldlu 3 hidrolik servo, kolektifle boy değiştiren kauçuk körük |
| 7 | `ana-palalar` | 4 pala: NACA 2412-tipi kesit (kalınlık %12 → %9,5), −10° doğrusal burulma, uca doğru incelme, ok uçlu anhedral kapak, nikel ön kenar şeridi, trim tabı, 2,5° ön konlama |
| 8 | `kuyruk-konisi` | loft koni, 4 segmentli tahrik mili, disk kaplinler, 3 askı yatağı, mil kaportası (blok görünümünde kesik), strake |
| 9 | `stabilizorler` | süpürülü dikey stabilizör + kuyruk kızağı, uç plakalı yatay stabilizör, seyrüsefer ışıkları |
| 10 | `kuyruk-rotoru` | 90° dişli kutusu, göbek, 4 pala, hatve örümceği |

Çıplak silindir/koni/torna yoktur; hepsi `core/geometry-axis.mjs` yardımcılarıyla.
Dokular `DataTexture` ile üretilir (DOM yok; kit node'da yüklenir).

## Dışa aktarım (anatomy / dynamics / scenes sayfaları için)

```js
import { BLOKLAR, MONTAJ_SIRASI, OLCU, KUYRUK_ORANI, heliMalzemeleri, blokKur, helikopterKur,
         rotorGuncelle, rotorAzimutu, egikTablaPozu, montajPozu, montajToplamSure,
         heliMontajBeyani } from '../rotorcraft_blocks/heli-parcalar.mjs';

const M = heliMalzemeleri();                       // paylaşılan malzemeler (dispose() var)
const heli = helikopterKur({ M });                 // 10 blok, her biri yuvasında ('govde', 'mgb', …)
const bas = blokKur('rotor-basligi', { M });       // tek blok (helikopter çerçevesinde; merkeze alma sizde)
const s = rotorGuncelle(heli, { psi, kolektif: 8, boyuna: 3, yanal: 0, kuyrukHatve: 8 });
// s.palaHatve[4], s.egikTabla { egimXDeg, egimYDeg, yukselmeM }, s.kuyrukPsi = psi × KUYRUK_ORANI
montajPozu(heli, t);                               // koreografi (saf: aynı t → aynı poz)
```

Eksen: +X ileri, +Y sol, +Z yukarı, metre; orijin ana rotor mili, z = 0 kızak altı.
`blokKur` seçenekleri: `kaportaAcik` (kapaklar açık), `milKaportasi: 'tam' | 'kesik'`.
Rig tutamakları `blok.userData.rotorRig` içinde (`donen`, `egikTabla`, `hatveCubuklari`).
`rotorcraft-model.mjs` API'si değişmedi (dört AIRFRAMES, swashplateState, …).

## Ortak modüller (anatomy / dynamics / scenes)

- `heli-studyo.mjs` — bu sayfanın stüdyo dili (renderer, ortam, anahtar/kenar ışık, sönen zemin,
  kadraj), iki yan oluklu etiket katmanı (`core/isaretci.mjs` önderleri), akış parçacıkları
  (`InstancedMesh`, faz altın oran dizisinden — rastgelelik yok), RK2 iz tümleştirici, disk hız alanı.
- `rotor-akis.mjs` — saf hesap: momentum teorisi, Glauert, girdap silindiri + süreklilik hız alanı,
  pala bağıl hızı ve ters akış, güç dengesi, otorotasyon enerji yöntemi, yer etkisi, θ(ψ) ve
  `cevrimselKit` (pala azimutu harmonikleri → kit eğik tabla girdisi). Formüller ve varsayımlar
  dosya başında; `rotorcraft_dynamics/README.md` tablo hâlinde.

## URL

`?kip=bloklar|birlestir|patlat`, `?blok=<id>`, `?t=<sn>` (zamanı dondurur),
`?export=1` (yalnız sahne), `?k=0..1` (patlatma), `?kol= ?boy= ?yan=` (derece),
`?donus=1` (rotor açık). Klavye: ← → blok, boşluk rotor, sekmelerde ← →.

## Kaynaklar (bu oturumda okunan)

- EASA TCDS **EASA.R.005** (A109/A119), Issue 26: ana rotor Ø 11,00 m; kuyruk
  rotoru Ø 2,00 m (sonraki modeller; ilk modellerde 2,03 m); gövde uzunluğu
  11,45 m; yükseklik 3,30 m; %100 NR = **385 dev/dk**.
- EASA TCDS **EASA.IM.R.506** (Bell 429), Issue 5: gövde uzunluğu 11,68 m,
  gövde genişliği **1,63 m**, yükseklik 3,23 m, ana rotor Ø 10,97 m, kuyruk
  rotoru Ø 1,65 m, **dört** ana ve **dört** kuyruk palası.
- Wikipedia, Bell 429 ve AgustaWestland AW109 özellik tabloları: PW207D1 466 kW
  sürekli / 544 kW kalkış; PW206C 418 kW.

## Varsayımlar (doğrulanmadı — olgu değil)

- **Kuyruk/ana devir oranı 5,5**: TCDS'ler kuyruk rotoru devrini vermez. Oran
  eşit uç hızından türetildi: Ω_k/Ω_a = R_a/R_k = 5,5/1,0 (uç hızı
  2π·385/60·5,5 ≈ 222 m/s). Gerçek tiplerde oran farklı olabilir.
- **Pala veteri ≈ 0,30 m**: dolgunluk σ = Nc/(πR) ≈ 0,07 varsayımıyla
  (c = σπR/N). Bu sınıf için σ değerini bu oturumda bir kaynaktan okumadım.
- Kızak izi 2,10 m, motor boyutları, eğik tabla çapı, hatve kolu (0,14 m),
  stabilizör ölçüleri, kabin yerleşimi: **model seçimi**.
- Ekranda rotor 1/14 ağır çekimle döner (385 → 27,5 dev/dk); altyazıda yazılı.

## Sınırlar

Pala çırpması, sürükleme, elastik burulma, aerodinamik yük ve titreşim çözülmez.
Patlatmada çakışma denetimi eksen hizalı kutularladır. Kütle ölçülmediği için
etiketlerde gösterilmez.

## Doğrulama

`node scripts/validate-rotorcraft.mjs` — sayfa sözleşmesine ek olarak kit:
blok listesi ve adları, her bloğun dolu olması (≥ 8 mesh, ≥ 2000 üçgen, NaN
yok), montaj sırasının kapsamı, k = 1'de çakışmasızlık, kuyruk/ana devir oranı
(mesh açısından ölçülür), eğik tabla kolektifte düz / çevrimselde eğik, hatve
çubuğu boyunun her azimutta sabit kalması (tabla eğimi ile pala hatvesi
tutarlılığı) ve beş ters test.
