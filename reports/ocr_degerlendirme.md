# Okuma modülü değerlendirmesi (sentetik defter görüntüleri)

Model: `gemma3:4b`, 15 görüntü, fontlar: Inkfree, segoepr, comic.

> ⚠️ Bilgisayar fontuyla basılmış metin gerçek çocuk el yazısından çok daha kolay okunur; bu sonuçlar bir üst sınırdır.

| Ölçüt | Değer |
|---|---|
| Karakter hata oranı (CER) | 0.033 |
| Korunan çocuk hatası (düzeltilmeden okunan) | 65/83 (78.3%) |
| Okuma kaynaklı sahte hata (dikte başına) | 5.07 |

| Font | Ortalama CER |
|---|---|
| Inkfree | 0.044 |
| segoepr | 0.027 |
| comic | 0.037 |

## Örnekler

- **Yazılan:** Yağmur birdenbaşladı. Yarın dedemlere gideceğiz. Defne resim yapıyor. Dulutların ardındna üneş çıktı.
  **Okunan:** Yağmur birdenbasağıldı. Yarın dedemlere gideceğiz. Define resim yapılıyor. Dulutların arkındna üneş çıktı.
- **Yazılan:** Sıınıfta sessizce otuuruk. Boyalarımı katuya kodyum. yarın dedemlere gideceğiz. Akulda yeni arkadaşlar edindim. Kırmızı elma çoktatlı. Ördekler gölde yüzüyor.
  **Okunan:** Sınıfta sessizce oturuk. Boyalarımı katıya kodyum. yarın dedemlere gideceğiz. Akulda yeni arkadaşlar edindim. Kırmızı elma çoktatlı. Ördekler gölde yüzüyor.
- **Yazılan:** Sınıf başkanımız teneffüste herkesi bahçed oyuna çağırdı. Ödevimi zamanında teslim edebilmek için akşama kadar çalıştım. Doğal gaz kaçağı olduğunda hemen pencereleri açmalıyız. Göüln üzerindeki ince buz tadakası güneşte parlıyordu.
  **Okunan:** Sınıf başkanımlız teneffüsşte herkesi bahçed siz oyuna çağırdı. Ödevimi zamanında teslim edebilmek için aksama kadar çalıştıım. Doğal gaz kaçağı olduğunda hemen pencererileri açmalıyz. Gözün üzerindeki ince buz tadakası güneşte parlıyordu.
- **Yazılan:** Mavibalin göğe uçtu. Karbe şim çok gülüd. Baabmm akşam evedındü. kırmmızı elmaçok tatlı.
  **Okunan:** Mavibalin göğe uçtu. Karbe sim çok gülüdü. Baabmm akşam evedindiü. kırmmızı elmaçok tatlı.
- **Yazılan:** Kumdan yaptığımız kaleyi dalgalar bir anda yıktı. Kardeşim de bu yıl okula başladığı için çok heyecanlı. Ödeevimi zamanında teslim edebilmek için akşama kadar çalıştım. Sınıf başkanımız teneffüstee hekresi bahçede oyuna çağırdı. Annemle birlikte yaptığımız kekin kokuusu bütün evi sardı. Dedemle birlikte tarlada buğday hasadına yardım etti.
  **Okunan:** Kumdandan yaptığımız kaleyi dalgalar bir anda yıktı. Kardeşim de bu yıl okula başladığı için çok heyecanlı. Ödeevimi zamanında teslim edebilmek için aksama kadar çalıştım. Sınıf başkanımsız teneffüste hekresi bahçede oyuna çağırdı. Annemle birlikte yaptığımız kekin kokusu bütün evi sardı. Dedemle birlikte tarlada buğday hasadına yardım etti.
