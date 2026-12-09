"""Sabit fold'larla çapraz doğrulama yürütür.

Her fold'da ön işleme hattı yalnızca eğitim satırlarına fit edilir; fold
metrikleri ve OOF olasılıkları üretilir. Fold başına değişken listesi
desteği G4'te #26 ile eklenir (TI-02, TI-03).

Sahip: K2 | Issue: #18 | Gün: G2 (10 Aralık 2026)
"""
