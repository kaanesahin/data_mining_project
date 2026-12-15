"""Rapor şekillerini sonuç dosyalarından üretir; model eğitmez, deney kaydına yazmaz.

RQ1 sınıflandırma (K2): ROC (ilk 5 model), en iyi modelin confusion matrix'i, metrik - k
-> results/figures/cls_roc_top5, cls_confusion_<model>, rq1_metric_vs_k (.svg ve .png).
RQ1 kümeleme ve Extension 1 (K4): Kaan kendi fonksiyonunu FIGURES listesine ekler.

Çalıştırma: python -m scripts.make_figures

Sahip: K2 #30, K4 #31 | Tarih: 15 Aralık 2026
"""

import argparse

from src.common.io import load_config
from src.evaluation.plots import classification_figures

BASE_CONFIG = "configs/shared/base.yaml"

# Each entry builds one group of figures from cfg and returns the written paths.
FIGURES = {
    "classification": classification_figures,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=sorted(FIGURES), help="build one group only")
    args = parser.parse_args()
    cfg = load_config(BASE_CONFIG)
    for name, build in FIGURES.items():
        if args.only and name != args.only:
            continue
        for path in build(cfg):
            print(path.as_posix())


if __name__ == "__main__":
    main()
