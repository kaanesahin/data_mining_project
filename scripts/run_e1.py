"""Extension 1 deneyini çalıştırır (EXP-E1-01).

RQ1'in seçim kaydını (results/raw/selection_log.csv) okur; önce EXP-RQ1-SEL-01 çalışmış
olmalı. Çıktılar: e1_jaccard.csv, core_set.csv, core_set_sizes.csv, consensus_sets.csv.
Seçim, karışık etiketlerle 5 kez tekrarlandığı için yaklaşık 10 dakika sürer.

Çalıştırma: python -m scripts.run_e1 --exp EXP-E1-01
Önce kod commit ve push edilmiş olmalı.

Sahip: K4 (Kaan) | Tarih: 14 Aralık 2026
"""

import argparse

from src.extension1.stability import run_stability


def main(argv: list[str] | None = None) -> None:
    """Run the experiment and print its two summary tables."""
    parser = argparse.ArgumentParser(description="Run the Extension 1 experiment.")
    parser.add_argument("--exp", required=True, choices=["EXP-E1-01"], help="experiment id")
    exp_id = parser.parse_args(argv).exp
    tables = run_stability(exp_id)
    print(tables["summary"].round(3).to_string(index=False))
    print()
    print(tables["core_sizes"].round(3).to_string(index=False))
    print(f"{exp_id}: done")


if __name__ == "__main__":
    main()
