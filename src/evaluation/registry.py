"""Resmi deney kaydını tutar.

Her EXP-ID koşusunu başlatır ve bitirir; commit, dirty durumu, config
özetleri, seed ve ortamı experiments/registry.csv'ye yazar. Commit
edilmemiş değişiklik varsa koşuyu reddeder (TI-05).

Sahip: K2 | Issue: #18 | Gün: G2 (10 Aralık 2026)
"""
