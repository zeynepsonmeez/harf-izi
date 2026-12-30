# Veri teslimi: 1. kişi (veri) → 2. kişi (model)

## Veriyi üret

Üretilen veri git'e girmez; aynı seed ile her seferinde birebir aynısı üretilir:

```bash
pip install -e ".[dev]"
python scripts/generate_dataset.py                                         # ana set
python scripts/generate_dataset.py --overlap 0.5 --out data/generated/overlap05   # zor set
```

## Dosyalar (`data/generated/`)

| Dosya | Dikte | Riskli oranı | Ne için |
|---|---|---|---|
| `train.jsonl` | 2000 | %50 | Eğitim |
| `val.jsonl` | 400 | %50 | Eşik seçimi, hiperparametre |
| `test.jsonl` | 400 | %50 | Son değerlendirme (dengeli) |
| `test_gercekci.jsonl` | 1000 | %10 | Gerçekçi yaygınlıkta PPV / özgüllük |
| `meta.json` | — | — | Yapılandırmanın kopyası, cümle-bölüm eşlemesi, özet istatistikler |

Cümleler bölümler arasında **paylaşılmaz** (sınıf başına 106 eğitim / 22 doğrulama / 22 test cümlesi). `test_gercekci` de yalnızca test cümlelerinden üretilir.

## Alanlar

| Alan | Model girdisi mi? | Açıklama |
|---|---|---|
| `reference` | ✅ | Çocuğa okunan metin |
| `written` | ✅ | Çocuğun yazdığı metin |
| `grade` | ✅ | Sınıf düzeyi (2, 3, 4); özellikleri sınıfa göre standartlaştırmak için |
| `label` | 🎯 hedef | `tipik` / `riskli` |
| `errors` | ❌ | **Doğru cevap anahtarı.** Hizalama ve hata sınıflandırma kodunu değerlendirmek için; model eğitiminde **kullanma** |
| `meta.focal_types`, `meta.confounders` | ❌ | Analiz için (ör. iki dilli çocuklarda yanlış pozitif oranı) |
| `sentence_ids`, `id`, `split` | ❌ | İzlenebilirlik |

`errors` içindeki her kayıt: `{"type", "pos", "ref", "hyp"}`. `pos` referanstaki karakter konumu, `ref == ""` araya ekleme, `hyp == ""` atlama.

## Hata türleri

Risk ile ilişkili: `harf_atlama`, `harf_ekleme`, `yer_degistirme`, `unlu_karismasi`, `gorsel_karisma`, `bitisik_ayri`
Yanıltıcı: `unsuz_benzesmesi`, `g_yumusak`, `aksan_kaybi`, `yazim_kurali`

Kurallar ve harf grupları: `src/harf_izi/turkish.py`, `src/harf_izi/error_ops.py`. Hizalama kodu aynı tanımları kullanırsa sınıflandırma tutarlı olur. Bilinen belirsizlik: `ğ` atlaması hem `harf_atlama` hem `g_yumusak` gibi görünür; üreteç bunu `g_yumusak` olarak etiketler.

## 2. kişi için öneriler

1. **Önce hata çıkarım motorunu değerlendir:** Hizalamayla bulduğun hataları `errors` ile karşılaştır (tür bazında kesinlik/duyarlılık). Model sonuçlarından önce bunu raporlamak güvenilirliği artırır.
2. **Sızıntıya dikkat:** Özellikleri yalnızca `reference`, `written` ve `grade`'den çıkar.
3. **Eşiği `val` üzerinde seç**, `test` ve `test_gercekci` üzerinde yalnızca bir kez raporla.
4. **Metrikler:** Duyarlılık, özgüllük, F1 ve karışıklık matrisine ek olarak `test_gercekci` üzerinde PPV ve sabit duyarlılıkta (ör. %90) özgüllüğü raporla.
5. **Zorluk testi:** Aynı modeli `overlap05` setinde de dene; ayrımın ne kadar düştüğünü göster.
6. **Adillik:** `meta.confounders` içinde `iki_dilli_veya_agiz` olan tipik çocuklarda yanlış pozitif oranına ayrıca bak.

## Sınırlılık

Sentetik veride alınan başarı, modelin üretecin eklediği örüntüleri öğrendiğini gösterir; gerçek çocuklarda çalıştığını kanıtlamaz. Parametrelerin dayanakları ve varsayımları: `docs/kaynaklar.md`.
