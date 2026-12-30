# Hata çıkarım motoru değerlendirmesi

Veri: `test.jsonl`. Tür bazında sayım uyumu (her diktede min(bulunan, gerçek)).

| Hata türü | Gerçek | Bulunan | Kesinlik | Duyarlılık |
|---|---|---|---|---|
| harf_atlama | 795 | 756 | 0.993 | 0.945 |
| harf_ekleme | 351 | 323 | 0.997 | 0.917 |
| bitisik_ayri | 338 | 340 | 0.994 | 1.000 |
| unlu_karismasi | 245 | 242 | 0.996 | 0.984 |
| gorsel_karisma | 220 | 212 | 1.000 | 0.964 |
| yer_degistirme | 203 | 196 | 0.985 | 0.951 |
| aksan_kaybi | 140 | 136 | 1.000 | 0.971 |
| unsuz_benzesmesi | 116 | 112 | 1.000 | 0.966 |
| yazim_kurali | 110 | 121 | 0.909 | 1.000 |
| g_yumusak | 102 | 109 | 0.881 | 0.941 |
| diger_degistirme | 0 | 56 | 0.000 | nan |
| **Toplam** | 2620 | 2603 | 0.965 | 0.958 |
