# Kaynaklar

`configs/profiles.yaml` içindeki `dayanak` alanları bu listedeki numaralara karşılık gelir.

> ⚠️ **Durum:** Bu kaynaklar ön literatür taramasında arama özetlerinden derlendi. Tam metinleri
> okunup künyeler (yazar, yıl, dergi, sayfa) **doğrulanmalı**; "künye doğrulanacak" yazanlar özellikle.
>
> ⚠️ **Sayısal değerler:** Hiçbir kaynak, üretecin kullandığı türden "fırsat başına hata olasılığı"
> vermiyor. Kaynaklar yalnızca hangi hata türlerinin görüldüğünü ve yönlerini (ör. sınıfla azalma)
> destekliyor. Sayılar varsayımdır; uzman kalibrasyonu veya gerçek veriyle güncellenmelidir.

| No | Kaynak | Ne için kullanıldı |
|---|---|---|
| K1 | Güven, S. & Friedmann, N. (2019). Türkçede disleksi ve okuma hataları. *Frontiers in Psychology*, 10:2401. https://www.frontiersin.org/articles/10.3389/fpsyg.2019.02401/full | Saydam yazımlı Türkçede bile doğru uyaranlarla %30'a varan hata oranı görülebiliyor; disleksi alt tipleri heterojen → riskli profilde 1-3 farklı "odak" hata türü |
| K2 | Türkçede ünlü disleksisi çalışması (9-10 yaş, 55 okuyucu; 17'si yaşıtlarından anlamlı ölçüde fazla ünlü hatası yapıyor). https://pmc.ncbi.nlm.nih.gov/articles/PMC6848166 — *künye doğrulanacak* | `unlu_karismasi` risk türü; ünlü değiştirme/atlama/yer değiştirme/ekleme |
| K3 | Türkçede okuma ve yazım doğruluğu karşılaştırması: yazım okumanın gerisinde; Ğ yazım doğruluğunu düşürüyor, okumayı etkilemiyor. *Reading and Writing*. https://link.springer.com/article/10.1007/s11145-022-10259-5 — *künye doğrulanacak* | `g_yumusak` yanıltıcı türü (disleksiye özgü olmayan zorluk) |
| K4 | Treiman, R. ve ark. Statistical learning, letter reversals, and reading. https://pmc.ncbi.nlm.nih.gov/articles/PMC4309997 | Ters çevirme (b-d) tipik gelişen çocuklarda da yaygın; okuma becerisiyle azalıyor |
| K5 | Fischer & Tazouti verisi, aktaran: *Frontiers in Communication* (2021). https://www.frontiersin.org/articles/10.3389/fcomm.2021.719652/full | Dikte ile yazan 356 tipik çocuğun ~%95'i en az bir harfi ters yazmış → `gorsel_karisma` tipik oranı sıfır olamaz |
| K6 | Angelelli, P. ve ark. (2010). Spelling impairments in Italian dyslexic children: phenomenological changes in primary school. *Cortex*. https://pubmed.ncbi.nlm.nih.gov/20688322/ | Saydam yazımda disleksik çocukların yazım hataları sınıfla değişiyor (3. → 5. sınıf) |
| K7 | Çıkılı, Y., Deniz, Ö. & Kaya, F. (2019). ÖÖG tanılı 5. sınıf öğrencisinin dik temel yazı hataları. *OPUS*. https://dergipark.org.tr/en/pub/opus/article/549544 | ÖÖG'de yazım hatası analizi; "Yanlış Yazım Analizi Envanteri" |
| K8 | Disgrafili öğrencilerde dikte ve kopya yazma hataları. *Millî Eğitim*, 49(227) — *künye doğrulanacak* | Mükerrer yazma, binişiklik, ekleme, eksiltme, değiştirme; b-d ve m-n karışması; dikte, kopyaya göre daha çok hata ürettiriyor |
| K9 | Babayiğit — 1. sınıf öğrencilerinin yazım hataları — *künye doğrulanacak* | Harfler arası uygunsuz boşluk, harf eksikliği/fazlalığı, harf değiştirme, hece ekleme |
| K10 | Türkiye'de ÖÖG yaygınlık tahminleri (%5-15) ve dünyada disleksi oranı (%2-10) — Türkçe derlemeler (DergiPark) — *künye doğrulanacak* | `test_gercekci` setinde %10 riskli oranı |
| K11 | Şanlıurfa'da 2021-2022'de 116 ilkokul öğrencisiyle dikte çalışması (tez): 1. sınıfta harf biçimi sorunları, 4. sınıfta imla ve noktalama hataları ağırlıklı — *künye doğrulanacak* | `yazim_kurali` sınıfla azalmayan tür; diğer hatalar sınıfla azalıyor |

## Bulunamayanlar (açık sorular)

- Türkçe dikte metinlerinde hata türlerinin **sınıf düzeyine göre yüzdelik dağılımı** (ör. 2. sınıfta harf atlama oranı). Tezlerin tam metinlerinde olabilir.
- Ötümlü/ötümsüz ünsüz karışmasının (`unsuz_benzesmesi`) iki dilli ya da ağız etkisi altındaki çocuklarda sıklığı.
- Türkiye için güncel ve ulusal bir disleksi yaygınlık oranı (Bingöl, 2003 tam metni kontrol edilmeli).
