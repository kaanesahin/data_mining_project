"""Fold içi ön işleme hattını kurar.

Sürekli değişkenlerde medyan, kategoriklerde en sık değerle doldurma ve
ölçekleme yapar; hat yalnızca o fold'un eğitim satırlarına fit edilir.
Sınıflandırma, seçim ve kümeleme aynı arayüzü kullanır (G3'te donar).

Sahip: K1 | Issue: #15 | Gün: G2 (10 Aralık 2026)
"""
