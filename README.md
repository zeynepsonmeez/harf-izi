# harf-izi

Türkçe dikte metinlerindeki hata örüntülerinden **disleksi riski taraması** yapan açıklanabilir yapay zekâ prototipi.

> ⚠️ Bu bir **teşhis aracı değildir**. Amaç, uzman değerlendirmesine (ör. RAM) yönlendirilmesi gereken çocukları belirlemeye yardımcı olmaktır.

## Nasıl çalışır?

1. **Girdi:** Çocuğa okunan referans metin + çocuğun yazdığı metin. Yazılan metin elle girilir ya da defter fotoğrafından okunur; fotoğraftan okunan metin öğretmen tarafından onaylanmadan analiz yapılmaz.
2. **Hata çıkarımı:** İki metin karakter düzeyinde hizalanır, farklar hata türlerine ayrılır.
3. **Özellikler:** Hata türlerinin oranları, aynı sınıf düzeyindeki tipik çocuklara göre standartlaştırılır.
4. **Model:** Lojistik regresyon ve random forest; çıktı bir risk skoru ve skoru etkileyen hata türleridir.

## Proje bileşenleri

| Bileşen | İçerik | Klasörler |
|---|---|---|
| Veri | Dikte cümleleri, sentetik hata üreteci, eğitim/test ayrımı | `data/sentences/`, `configs/`, `src/harf_izi/` (turkish, error_ops, generator, split, sentences) |
| Model | Hizalama, özellik çıkarımı, eğitim ve değerlendirme | `src/harf_izi/` (align, features, model), `scripts/` |
| Görüntü işleme | Defter fotoğrafının ön işlenmesi ve yerel model (Gemma 3, Ollama) ile metne çevrilmesi | `src/harf_izi/ocr.py` |
| Arayüz ve sunum | Streamlit ekranı, rapor, literatür | `app/`, `docs/` |

## Hata türleri

**Risk ile ilişkili:** `harf_atlama`, `harf_ekleme`, `yer_degistirme`, `unlu_karismasi`, `gorsel_karisma` (b-d, m-n), `bitisik_ayri`

**Yanıltıcı (disleksi dışı kaynaklar):** `unsuz_benzesmesi` (p-b, t-d, k-g), `g_yumusak` (ğ hataları), `aksan_kaybi` (ç→c, ş→s, ı↔i, ö→o, ü→u; çoğunlukla elle giriş hatası), `yazim_kurali` (de/da/ki/mi bitişik yazma, kesme işareti, cümle başı büyük harf)

Yanıltıcı hatalar hem tipik hem riskli çocuklarda üretilir; böylece model "her hata disleksidir" demeyi öğrenmez.

## Kurulum ve kullanım

```bash
pip install -r requirements.txt
python scripts/check_sentences.py      # cümle havuzunu kontrol et
python scripts/generate_dataset.py     # data/generated/ altına train/val/test üret
python scripts/evaluate_extraction.py  # hata çıkarım motorunu değerlendir -> reports/hata_cikarimi.md
python scripts/train_model.py          # modelleri eğit -> models/ana.joblib, reports/metrikler_ana.md
streamlit run app/app.py               # arayüz
pytest                                 # testleri çalıştır
```

Arayüz arkadaşımızın ilk prototipinden (sesli okuma, hata vurgulama, katkı açıklaması) uyarlanmıştır.

## Veri formatı

`data/generated/{train,val,test}.jsonl`, her satır bir dikte:

```json
{"id": "test_00042", "split": "test", "grade": 3, "label": "riskli",
 "reference": "Dedem bahçede domates topladı.",
 "written": "Dedem bahçde bomates topladı.",
 "errors": [{"type": "harf_atlama", "pos": 11, "ref": "e", "hyp": ""},
            {"type": "gorsel_karisma", "pos": 14, "ref": "d", "hyp": "b"}],
 "sentence_ids": ["g3_039"], "meta": {"focal_types": ["gorsel_karisma"], "confounders": []}}
```

- `errors` üretecin eklediği hataların **doğru cevap anahtarıdır**; hizalama koduyla bulunan hatalar bununla karşılaştırılarak hata çıkarım motoru değerlendirilir. Model **eğitiminde kullanılmaz**.
- `pos` referans metindeki karakter konumudur; `ref == ""` araya eklemedir.

Ayrıntılar ve model tarafı için öneriler: [docs/veri-teslim.md](docs/veri-teslim.md)

## Sınırlılıklar

- `configs/profiles.yaml` içindeki hata türleri ve yönleri kaynaklara dayanır ([docs/kaynaklar.md](docs/kaynaklar.md)); **sayısal oranlar ise varsayımdır**, uzman görüşü veya gerçek veriyle güncellenmeli.
- Sentetik veride alınan başarı, modelin bizim eklediğimiz örüntüleri öğrendiğini gösterir; gerçek çocuklarda çalıştığını kanıtlamaz.

## Commit kuralları

Her anlamlı adımdan sonra küçük commit atın. Mesaj biçimi: `alan: ne yapıldı` (ör. `veri: 4. sınıf cümleleri eklendi`, `model: lojistik regresyon eklendi`).
