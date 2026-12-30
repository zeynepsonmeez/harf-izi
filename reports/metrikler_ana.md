# Model metrikleri (ana)

Veri: `data\generated`. Eşik doğrulama setinde duyarlılık ≥ 0,90 olacak şekilde seçildi.

> ⚠️ Sentetik veri sonuçlarıdır; gerçek çocuklardaki başarıyı göstermez.

| Model | Set | Duyarlılık | Özgüllük | PPV | F1 | ROC-AUC | PR-AUC | TN/FP/FN/TP |
|---|---|---|---|---|---|---|---|---|
| lojistik_regresyon | val | 0.900 | 0.305 | 0.564 | 0.694 | 0.812 | 0.837 | 61/139/20/180 |
| lojistik_regresyon | test | 0.920 | 0.325 | 0.577 | 0.709 | 0.803 | 0.838 | 65/135/16/184 |
| lojistik_regresyon | test_gercekci | 0.920 | 0.319 | 0.130 | 0.229 | 0.792 | 0.441 | 287/613/8/92 |
| random_forest | val | 0.900 | 0.325 | 0.571 | 0.699 | 0.811 | 0.836 | 65/135/20/180 |
| random_forest | test | 0.895 | 0.355 | 0.581 | 0.705 | 0.787 | 0.826 | 71/129/21/179 |
| random_forest | test_gercekci | 0.930 | 0.349 | 0.137 | 0.239 | 0.795 | 0.444 | 314/586/7/93 |
