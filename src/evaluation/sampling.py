"""Eğitim fold'unda örnekleme (sampling) — ek analiz, ADR-003 "Sampling (ek analiz)".

- ``undersample_majority``: her sınıftan azınlık sınıfı kadar çocuk (random undersampling).
- ``stratified_subsample``: sınıf oranı korunan, iç içe alt örneklem (öğrenme eğrisi).
- ``make_sampler``: ``run_cv``'ye verilecek ``train_sampler(y_train, fold)``.

Örnekleme YALNIZCA eğitim satırlarına uygulanır; test fold'u her zaman tam kalır. Her fold kendi
rastgele sayı üretecini ``(seed, fold)`` ile kurar: sonuç tekrarlanabilir, fold'lar birbirinden
bağımsız örneklenir. Önce örneklem alınır, sonra ön işleme ve model o örneklemde fit edilir.

Sahip: K2 (Osman) | Tarih: 19 Aralık 2026
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

DEFAULT_SAMPLING_CONFIG = "configs/shared/sampling.yaml"


def load_sampling_settings(cfg: dict) -> dict:
    """Read configs/shared/sampling.yaml (path in ``cfg["paths"]["sampling_config"]`` if set)."""
    path = Path(cfg.get("paths", {}).get("sampling_config", DEFAULT_SAMPLING_CONFIG))
    with path.open(encoding="utf-8") as handle:
        settings = yaml.safe_load(handle)
    sizes = settings["learning_curve"]["sizes"]
    if sorted(sizes) != list(sizes) or len(set(sizes)) != len(sizes) or min(sizes) <= 0:
        raise ValueError("learning_curve.sizes must be positive, unique and increasing.")
    return settings


def _rng(seed: int, fold: int) -> np.random.Generator:
    return np.random.default_rng([int(seed), int(fold)])


def _shuffled_by_class(y: pd.Series, rng: np.random.Generator) -> dict:
    """Row labels of every class in one random order (classes in sorted order)."""
    return {label: rng.permutation(y.index[y == label].to_numpy()) for label in sorted(y.unique())}


def undersample_majority(y: pd.Series, seed: int, fold: int = 0) -> pd.Index:
    """Keep every row of the smallest class and as many random rows of each other class.

    Returns the selected row labels in the original order of ``y``.
    """
    if y.nunique() < 2:
        raise ValueError("Undersampling needs at least two classes.")
    by_class = _shuffled_by_class(y, _rng(seed, fold))
    n_min = min(len(rows) for rows in by_class.values())
    keep = np.concatenate([rows[:n_min] for rows in by_class.values()])
    return y.index[y.index.isin(keep)]


def stratified_counts(y: pd.Series, size: int) -> dict:
    """Rows per class for a stratified sample of ``size`` rows (largest remainder rounding)."""
    if size > len(y):
        raise ValueError(f"Sample size {size} is larger than the {len(y)} training rows.")
    shares = y.value_counts(normalize=True).sort_index()
    exact = shares * size
    counts = np.floor(exact).astype(int)
    missing = size - int(counts.sum())
    if missing:
        order = (exact - counts).sort_values(ascending=False, kind="stable").index[:missing]
        counts.loc[order] += 1
    return counts.to_dict()


def stratified_subsample(y: pd.Series, size: int, seed: int, fold: int = 0) -> pd.Index:
    """``size`` rows with the class shares of ``y``.

    Every class is shuffled once with the generator of ``(seed, fold)`` and the first rows of
    each class are taken, so for the same seed and fold a smaller sample is a subset of a
    larger one (nested samples). Returns row labels in the original order of ``y``.
    """
    by_class = _shuffled_by_class(y, _rng(seed, fold))
    counts = stratified_counts(y, size)
    keep = np.concatenate([by_class[label][: counts[label]] for label in by_class])
    return y.index[y.index.isin(keep)]


def make_sampler(method: str, seed: int, size: int | None = None) -> Callable | None:
    """``train_sampler(y_train, fold) -> row labels`` for ``run_cv``.

    ``method``: ``undersample``, ``stratified`` (needs ``size``) or ``none`` (returns ``None``:
    ``run_cv`` then uses every training row, exactly as without sampling).
    """
    if method == "none":
        return None
    if method == "undersample":
        return lambda y_train, fold: undersample_majority(y_train, seed, fold)
    if method == "stratified":
        if size is None:
            raise ValueError("Stratified sampling needs a size.")
        return lambda y_train, fold: stratified_subsample(y_train, size, seed, fold)
    raise ValueError(f"Unknown sampling method {method!r}.")
