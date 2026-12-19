"""Geçerli değişkenlerin tamamıyla referans deneyleri çalıştırır.

EXP-BASE-CLU-01: 3 kümeleme algoritması, k = 2-8 (K4, Kaan) -> clu_full*.csv
EXP-BASE-CLS-01: 11 model + Dummy, 5 fold (K2, Osman) -> cls_full.csv; kendi fonksiyonunu
EXPERIMENTS sözlüğüne ekler.
EXP-BASE-CLS-02: sampling ek analizi, eğitim fold'unda sınıf dengeleme (K2) -> cls_balanced*.csv
EXP-BASE-CLS-03: sampling ek analizi, öğrenme eğrisi (K2) -> cls_learning_curve.csv ve şekli

Çalıştırma: python -m scripts.run_baseline --exp EXP-BASE-CLU-01
Önce kod commit edilmiş olmalı; registry, commit edilmemiş değişiklik varsa deneyi başlatmaz.

Sahip: K2 (Osman) ve K4 (Kaan) | Tarih: 14 Aralık 2026
"""

import argparse

from src.clustering.experiments import run_full_set_clustering
from src.evaluation.experiments import (
    run_balanced_classification,
    run_full_set_classification,
    run_learning_curve,
)

EXPERIMENTS = {
    "EXP-BASE-CLU-01": run_full_set_clustering,
    "EXP-BASE-CLS-01": run_full_set_classification,
    "EXP-BASE-CLS-02": run_balanced_classification,
    "EXP-BASE-CLS-03": run_learning_curve,
}


def main(argv: list[str] | None = None) -> None:
    """Run the experiment named on the command line and print its summary table."""
    parser = argparse.ArgumentParser(description="Run one full-set experiment.")
    parser.add_argument("--exp", required=True, choices=sorted(EXPERIMENTS), help="experiment id")
    exp_id = parser.parse_args(argv).exp
    tables = EXPERIMENTS[exp_id](exp_id)
    print(tables["summary"].to_string(index=False))
    print(f"{exp_id}: done")


if __name__ == "__main__":
    main()
