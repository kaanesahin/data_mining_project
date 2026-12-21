"""Bütün analiz zincirini tek komutla, doğru sırayla yeniden üretir.

Sıra: veri betimleme -> RQ1 değişken seçimi -> kümeleme -> Extension 1 -> sınıflandırma ->
sampling ek analizi -> tablolar ve şekiller. Her adım, elle çalıştırılan komutun aynısıdır
(``python -m scripts.<script> --exp <EXP-ID>``) ve ayrı bir süreçte çalışır; bir adım hata
verirse zincir durur.

Deney kaydı: resmi kayıt (experiments/registry.csv) her EXP-ID'yi bir kez kabul eder ve temiz
olmayan ağaçta deney başlatmaz. run_all.py bu yüzden kaydı ``NSCH_REPRO_REGISTRY`` ile ayrı bir
dosyaya, varsayılan olarak git dışındaki data/processed/repro_registry.csv'ye yönlendirir (her
çalıştırmada sıfırdan). Resmi kayıt değişmez; yeniden üretimin commit'i ve dirty durumu yine
kaydedilir. Sonuç dosyaları results/ altında yeniden yazılır; ``git status`` ve ``git diff`` ile
repodaki resmi sonuçlarla karşılaştırılabilir.

Süre: birkaç çekirdekli bir dizüstünde yaklaşık 45-60 dakika (en uzun adımlar EXP-RQ1-CLS-01 ve
EXP-E1-01).

Çalıştırma:  python -m scripts.run_all              (hepsi)
             python -m scripts.run_all --list       (adımları göster)
             python -m scripts.run_all --from EXP-BASE-CLS-01   (yarıda kalanı sürdür)

Sahip: K2 (Osman) | Tarih: 21 Aralık 2026
"""

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from src.evaluation.registry import REPRO_REGISTRY_ENV

DEFAULT_REGISTRY = Path("data/processed/repro_registry.csv")


@dataclass(frozen=True)
class Step:
    """One command of the chain; ``exp_id`` is empty for steps that do not use the registry."""

    name: str
    module: str
    exp_id: str = ""

    def command(self) -> list[str]:
        args = [sys.executable, "-m", self.module]
        return [*args, "--exp", self.exp_id] if self.exp_id else args


# The order follows the inputs: every step only reads files written by the steps before it.
STEPS = [
    Step("data profile", "scripts.profile_data"),
    Step("leakage scan", "scripts.leakage_scan"),
    Step("RQ1 feature selection", "scripts.run_rq1", "EXP-RQ1-SEL-01"),
    Step("clustering, all features", "scripts.run_baseline", "EXP-BASE-CLU-01"),
    Step("Extension 1, stability", "scripts.run_e1", "EXP-E1-01"),
    Step("RQ1 clustering, reduced sets", "scripts.run_rq1", "EXP-RQ1-CLU-01"),
    Step("cluster description table", "scripts.describe_clusters"),
    Step("classification, all features", "scripts.run_baseline", "EXP-BASE-CLS-01"),
    Step("RQ1 classification, reduced sets", "scripts.run_rq1", "EXP-RQ1-CLS-01"),
    Step("sampling: class balance", "scripts.run_baseline", "EXP-BASE-CLS-02"),
    Step("sampling: learning curve", "scripts.run_baseline", "EXP-BASE-CLS-03"),
    Step("figures", "scripts.make_figures"),
    Step("Figure 1, workflow", "scripts.make_workflow_figure"),
    Step("Data.xlsx", "scripts.build_data_xlsx"),
]


def select_steps(start: str | None) -> list[Step]:
    """All steps, or the steps from the one whose name or EXP-ID is ``start``."""
    if start is None:
        return list(STEPS)
    for position, step in enumerate(STEPS):
        if start in (step.name, step.exp_id):
            return STEPS[position:]
    raise ValueError(f"No step {start!r}; see python -m scripts.run_all --list.")


def run(steps: list[Step], registry: Path) -> None:
    """Run the steps one after the other; stop at the first one that fails."""
    env = {**os.environ, REPRO_REGISTRY_ENV: str(registry)}
    for number, step in enumerate(steps, start=1):
        label = f"[{number}/{len(steps)}] {step.name}" + (
            f" ({step.exp_id})" if step.exp_id else ""
        )
        print(label, flush=True)
        result = subprocess.run(step.command(), env=env, check=False)
        if result.returncode != 0:
            raise SystemExit(f"{label} failed with exit code {result.returncode}; chain stopped.")
    print(f"All {len(steps)} steps done. Registry of this run: {registry}")
    print("Compare with the official results: git status results/  and  git diff --stat results/")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--list", action="store_true", help="print the steps and stop")
    parser.add_argument("--from", dest="start", help="start at this step name or EXP-ID")
    parser.add_argument(
        "--registry", type=Path, default=DEFAULT_REGISTRY, help="registry file of this run"
    )
    args = parser.parse_args(argv)
    steps = select_steps(args.start)
    if args.list:
        for number, step in enumerate(steps, start=1):
            print(f"{number:2d}. {step.name:34s} {' '.join(step.command()[1:])}")
        return
    if args.start is None and args.registry.exists():
        args.registry.unlink()  # a full run starts a new reproduction registry
    args.registry.parent.mkdir(parents=True, exist_ok=True)
    run(steps, args.registry)


if __name__ == "__main__":
    main()
