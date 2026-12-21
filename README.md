# CENG 464 — NSCH 2023: RQ1 + Extension 1

## Purpose

This repository holds the code, data, results and report drafts of our CENG 464 Data Mining project. We use the 2023 National Survey of Children's Health (NSCH) file provided by the course (32,934 children, 155 columns) to predict and describe flourishing (`flourishing_all4`).

- **RQ1:** Can a few selected features (10, 25, 50 or 100 of 132) predict flourishing as well as all features (classification), and do they give the same groups of children (clustering)?
- **Extension 1:** Are the selected features stable across folds and techniques, and which features do all techniques agree on?
- **Additional analysis:** class balancing and a learning curve (sampling in the training folds).

The decision records in `docs/decisions/` (ADR-001 to ADR-006) fix every rule before the experiment it governs was run.

## Setup

Requirements: Python 3.11 (we used 3.11.9) and Git. Run all commands from the repository root.

```bash
git clone https://github.com/kaanesahin/data_mining_project.git
cd data_mining_project
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash); on Linux or macOS: source .venv/bin/activate
pip install -r requirements.txt      # exact versions, e.g. scikit-learn 1.9.1, pandas 3.1.2
```

Check the installation (both should pass; they also run on every push in GitHub Actions):

```bash
ruff check .
pytest -q
```

The data file is already in the repository: `data/raw/nsch_2023_ml_ready_strict.csv`. Its SHA256 is in `data/metadata/dataset_version.md`; every experiment records the checksum of the file it used in `experiments/registry.csv`.

## Folder structure

| Folder | Contents |
|---|---|
| `configs/` | All settings: `shared/base.yaml` (paths, seed 42, special codes), `shared/models.yaml` (11 classifiers + Dummy), `shared/sampling.yaml`, `rq1/rq1.yaml`, `clustering/clustering.yaml`, `extension1/e1.yaml` |
| `data/raw/` | Course data file (`nsch_2023_ml_ready_full.csv` is the first version, kept only for the archive) |
| `data/metadata/` | Data dictionary, exclusion table, feature types, the 5 folds (`folds.csv`), data profile |
| `data/processed/` | Generated files that are not under version control (e.g. Data.xlsx, all predictions of EXP-RQ1-CLS-01) |
| `src/common/` | Loading, special codes, exclusion, folds, preprocessing |
| `src/rq1/` | Feature selection (MI, L1, RF) and consensus sets |
| `src/evaluation/` | Classifiers, metrics (incl. GPS), cross-validation, sampling, experiment registry, classification figures |
| `src/clustering/` | Clustering runner, experiments, profiles, figures |
| `src/extension1/` | Selection stability (Jaccard, references) |
| `scripts/` | Command-line entry points (see below) |
| `experiments/registry.csv` | One row per official experiment run: commit, data and config checksums, seed, environment, status |
| `results/` | `raw/` (fold metrics, predictions, selection log), `tables/` (summary tables), `figures/` (SVG and PNG) |
| `reports/draft/` | Report sections in Markdown |
| `docs/` | Decision records, methodology, literature, worklogs, AI usage log, validation reports |
| `tests/` | Unit, integration, validation, regression and system tests |
| `archive/` | First data version (1,978 children) and its results; not used in the report |

## Running the analysis

**Everything at once.** This reproduces every table and figure in the right order (about 45 to 60 minutes):

```bash
python -m scripts.run_all            # all 14 steps
python -m scripts.run_all --list     # show the steps
python -m scripts.run_all --from EXP-BASE-CLS-01   # resume from a step
```

`run_all` writes its experiment log to `data/processed/repro_registry.csv`, so the official `experiments/registry.csv` is not changed. The results in `results/` are rewritten; compare them with the committed ones with `git status results/` and `git diff --stat results/`. On another computer the last digits of some floating-point scores can differ: when we re-ran EXP-RQ1-SEL-01 on a Linux machine, every selected feature and its rank were identical, and the L1 coefficients differed by at most 1 part in 10 billion.

**Step by step.** Each official experiment can also be run on its own. Every step reads files written by the steps above it.

| # | Command | Writes |
|---|---|---|
| 1 | `python -m scripts.profile_data` | `data/metadata/data_profile.csv` |
| 2 | `python -m scripts.leakage_scan` | `results/tables/leakage_scan.csv` |
| 3 | `python -m scripts.run_rq1 --exp EXP-RQ1-SEL-01` | `results/raw/selection_log.csv`, `results/tables/consensus_sets.csv`, `selection_summary.csv` |
| 4 | `python -m scripts.run_baseline --exp EXP-BASE-CLU-01` | `results/tables/clu_full*.csv`, cluster labels |
| 5 | `python -m scripts.run_e1 --exp EXP-E1-01` | `results/tables/e1_jaccard.csv`, `core_set*.csv` |
| 6 | `python -m scripts.run_rq1 --exp EXP-RQ1-CLU-01` | `results/tables/clu_rq1*.csv` |
| 7 | `python -m scripts.describe_clusters` | `results/tables/clu_full_description.csv` |
| 8 | `python -m scripts.run_baseline --exp EXP-BASE-CLS-01` | `results/tables/cls_full.csv`, predictions and fold metrics |
| 9 | `python -m scripts.run_rq1 --exp EXP-RQ1-CLS-01` | `results/tables/cls_rq1.csv`, `rq1_verdict.csv`, `rq1_answer.csv` |
| 10 | `python -m scripts.run_baseline --exp EXP-BASE-CLS-02` | `results/tables/cls_balanced.csv`, `cls_balanced_vs_full.csv` |
| 11 | `python -m scripts.run_baseline --exp EXP-BASE-CLS-03` | `results/tables/cls_learning_curve.csv` and its figure |
| 12 | `python -m scripts.make_figures` | all figures in `results/figures/` |
| 13 | `python -m scripts.make_workflow_figure` | `results/figures/workflow.svg` and `.png` (Figure 1) |
| 14 | `python -m scripts.build_data_xlsx` | `data/processed/Data.xlsx` |

`python -m scripts.verify_metrics --exp-id EXP-BASE-CLS-01` recomputes the classification metrics from the saved predictions with independent code.

**Rules for official runs.** An official experiment is refused if tracked files have uncommitted changes, and each experiment id is accepted only once. Commit and push the code first, run one official experiment at a time, then commit the results together with `experiments/registry.csv`.

## Result files

| Question | File | Report section |
|---|---|---|
| Classification on all features | `results/tables/cls_full.csv`; `results/figures/cls_roc_top5.png`, `cls_confusion_GradientBoosting.png` | Analysis: Classification |
| RQ1, classification | `results/tables/cls_rq1.csv`, `rq1_verdict.csv`, `rq1_answer.csv`; `results/figures/rq1_metric_vs_k.png` | Analysis: Classification |
| Sampling | `results/tables/cls_balanced*.csv`, `cls_learning_curve.csv`; `results/figures/cls_learning_curve.png` | Analysis: Classification |
| Clustering and RQ1 clustering | `results/tables/clu_*.csv`; `results/figures/clu_*.png`, `rq1_clustering_ari.png` | Analysis: Clustering |
| Extension 1 | `results/tables/e1_jaccard.csv`, `core_set*.csv`, `consensus_sets.csv`; `results/figures/e1_*.png` | Extension 1 |
| Selected features | `results/raw/selection_log.csv` | Method, Extension 1 |
| Workflow | `results/figures/workflow.png` | Method (Figure 1) |

## Team

| Role | Member | Main parts |
|---|---|---|
| K1, K4 | Kaan Efe Şahin | Data layer, clustering, Extension 1, presentation |
| K2 | Osman Bahadır Maden | Classification, feature selection, sampling, experiment registry, reproducibility |
| K3 | Halil Pehlivan | Data section, data profile and leakage scan, independent metric check, Data.xlsx |
| K3 | Sude Akat | Data dictionary, special-code validation, introduction, report assembly |

The use of AI tools is recorded in `docs/ai_usage_log.md`.
