"""Tam küme kümelerini ham birimlerle özetler (raporun küme tablosu).

EXP-BASE-CLU-01'in kayıtlı etiketlerini ham veriyle birleştirir; model eğitmez, deney kaydına
yazmaz. Oranlar ve ortalamalar yalnızca geçerli cevaplardan hesaplanır (90 ve üzeri kodlar
sayılmaz). "Evet" oranı verilen soruların hepsinde 1 = Yes kodudur (Census ve CAHMI).

Çalıştırma: python -m scripts.describe_clusters
Çıktı: results/tables/clu_full_description.csv

Sahip: K4 (Kaan) | Tarih: 19 Aralık 2026
"""

from pathlib import Path

import pandas as pd

from src.clustering.experiments import FULL_SET_ID, result_paths
from src.common.io import load_config, load_raw

FIRST_CODE = 90  # every special code is 90 or more; real answers end at 23 (ADR-002)
SHARE_YES = {
    "CSHCN_23": "Special health care needs",
    "K2Q31A": "ADD/ADHD, ever diagnosed",
    "K2Q33A": "Anxiety, ever diagnosed",
    "K2Q34A": "Behavior problems, ever diagnosed",
    "K2Q30A": "Learning disability, ever diagnosed",
    "K2Q32A": "Depression, ever diagnosed",
    "K6Q15": "Special education plan, ever",
}
MEANS = {
    "CondCnt_23": "Current health conditions (of 24)",
    "cntdiff": "Functional difficulties (of 12)",
    "ACEct_23": "Adverse childhood experiences (of 10)",
}


def describe(raw: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    """Share of "yes" answers (%) and mean counts in every cluster.

    Parameters
    ----------
    raw : pandas.DataFrame
        Raw data with the columns of ``SHARE_YES`` and ``MEANS``.
    labels : pandas.Series
        One cluster label per row, same index as ``raw``.

    Returns
    -------
    pandas.DataFrame
        One row per variable: ``variable``, ``description``, ``statistic`` (``percent_yes`` or
        ``mean``) and one column ``cluster_<label>`` per cluster.
    """
    rows = []
    for statistic, variables in (("percent_yes", SHARE_YES), ("mean", MEANS)):
        for variable, description in variables.items():
            answers = raw[variable].where(raw[variable] < FIRST_CODE)
            values = 100 * answers.eq(1).where(answers.notna()) if statistic != "mean" else answers
            by_cluster = values.astype(float).groupby(labels).mean().add_prefix("cluster_")
            rows.append(
                {"variable": variable, "description": description, "statistic": statistic}
                | by_cluster.to_dict()
            )
    return pd.DataFrame(rows)


def main() -> None:
    """Describe the clusters of every algorithm and write one table."""
    cfg = load_config()
    raw = load_raw(cfg).set_index(cfg["id_column"])
    labels = pd.read_csv(result_paths(cfg, FULL_SET_ID)["labels"])
    parts = []
    for algorithm, part in labels.groupby("algorithm", sort=False):
        clusters = part.set_index(cfg["id_column"])["cluster"].loc[raw.index]
        parts.append(describe(raw, clusters).assign(algorithm=algorithm))
    table = pd.concat(parts, ignore_index=True)
    table.insert(0, "algorithm", table.pop("algorithm"))
    path = Path(cfg["paths"]["results_tables"]) / "clu_full_description.csv"
    table.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
    print(table.round(2).to_string(index=False))
    print(path.as_posix())


if __name__ == "__main__":
    main()
