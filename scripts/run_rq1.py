"""RQ1 deneylerini koşar.

EXP-RQ1-SEL-01: 60 seçim (3 teknik × 4 k × 5 fold) + konsensüs kümeleri (K2, Osman)
-> results/raw/selection_log.csv, results/tables/consensus_sets.csv.
EXP-RQ1-CLS-01: küçük kümelerde 11 model + Dummy ve ADR-003 hükmü (K2, Osman)
-> results/tables/cls_rq1.csv, rq1_verdict.csv, rq1_answer.csv.
EXP-RQ1-CLU-01: konsensüs kümelerinde kümeleme, tam kümeyle ARI ve ADR-004 hükmü (K4, Kaan)
-> results/tables/clu_rq1.csv, clu_rq1_answer.csv, clu_rq1_flourishing.csv.

Çalıştırma: python -m scripts.run_rq1 --exp EXP-RQ1-SEL-01
Önce kod commit edilmiş olmalı; registry, commit edilmemiş değişiklik varsa deneyi başlatmaz.

Sahip: K2 (Osman) ve K4 (Kaan) | Tarih: 14 Aralık 2026
"""

import argparse

from src.clustering.experiments import run_rq1_clustering
from src.evaluation.experiments import run_rq1_classification, run_selection_experiment

EXPERIMENTS = {
    "EXP-RQ1-SEL-01": run_selection_experiment,
    "EXP-RQ1-CLS-01": run_rq1_classification,
    "EXP-RQ1-CLU-01": run_rq1_clustering,
}


def main(argv: list[str] | None = None) -> None:
    """Run the experiment named on the command line and print its summary table."""
    parser = argparse.ArgumentParser(description="Run one RQ1 experiment.")
    parser.add_argument("--exp", required=True, choices=sorted(EXPERIMENTS), help="experiment id")
    exp_id = parser.parse_args(argv).exp
    tables = EXPERIMENTS[exp_id](exp_id)
    print(tables["summary"].to_string(index=False))
    print(f"{exp_id}: done")


if __name__ == "__main__":
    main()
