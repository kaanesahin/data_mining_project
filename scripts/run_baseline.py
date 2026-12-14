"""Tam geçerli kümede (778 değişken) referans deneyleri çalıştırır.

EXP-BASE-CLU-01: 3 kümeleme algoritması, k = 2-8 (K4, Kaan) -> clu_full*.csv
EXP-BASE-CLU-02: aynısı, yalnızca her yaş formunda sorulan değişkenlerle; ek analiz (K4, Kaan)
-> clu_shared*.csv
EXP-BASE-CLS-01: 12 model + Dummy, 5 fold (K2, Osman) -> cls_full.csv; kendi fonksiyonunu
EXPERIMENTS sözlüğüne ekler.

Çalıştırma: python -m scripts.run_baseline --exp EXP-BASE-CLU-01
Önce kod commit edilmiş olmalı; registry, commit edilmemiş değişiklik varsa deneyi başlatmaz.

Sahip: K2 (Osman) ve K4 (Kaan) | Tarih: 14 Aralık 2026
"""

import argparse

from src.clustering.experiments import run_full_set_clustering, run_shared_questions_clustering
from src.evaluation.experiments import run_full_set_classification

EXPERIMENTS = {
    "EXP-BASE-CLU-01": run_full_set_clustering,
    "EXP-BASE-CLU-02": run_shared_questions_clustering,
    "EXP-BASE-CLS-01": run_full_set_classification,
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
