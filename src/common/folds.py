"""Sabit, katmanlı (stratified) 5 fold'u üretir.

Her çocuk tam bir fold'a atanır; seed configs/shared/base.yaml'dan gelir.
Çıktı data/metadata/folds.csv'dir ve merge edildiği anda donar (TU-04).

Bir kez üretmek için repo kökünden: python -m src.common.folds

Sahip: K1 (Kaan) | Tarih: 11 Aralık 2026
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from src.common.io import load_config, load_raw

# Name of the fold column in folds.csv; folds are numbered 0 .. n_folds - 1.
FOLD_COLUMN = "fold"


def make_folds(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Assign every child to exactly one stratified fold.

    Rows are sorted by the id column before splitting, so the result does not depend on the
    row order of ``df``. The split is stratified on the target and uses ``cfg["seed"]`` and
    ``cfg["n_folds"]``.

    Parameters
    ----------
    df : pandas.DataFrame
        Data with the id and target columns (usually ``load_raw`` output). It is not modified.
    cfg : dict
        Shared configuration with ``id_column``, ``target``, ``seed`` and ``n_folds``.

    Returns
    -------
    pandas.DataFrame
        Two columns, the id column and ``"fold"`` (0 .. n_folds - 1), one row per child,
        sorted by id.

    Raises
    ------
    ValueError
        If the id or target column is missing, ids are duplicated, the target has missing
        values, or a target class has fewer rows than ``n_folds``.
    """
    id_column, target, n_folds = cfg["id_column"], cfg["target"], cfg["n_folds"]
    missing = [col for col in (id_column, target) if col not in df.columns]
    if missing:
        raise ValueError(f"Cannot make folds: missing column(s) {missing}.")

    data = df[[id_column, target]].sort_values(id_column, kind="stable").reset_index(drop=True)
    if data[id_column].duplicated().any():
        raise ValueError(f"Cannot make folds: column {id_column!r} has duplicated values.")
    if data[target].isna().any():
        raise ValueError(f"Cannot make folds: target {target!r} has missing values.")
    smallest_class = int(data[target].value_counts().min())
    if smallest_class < n_folds:
        raise ValueError(
            f"Cannot make {n_folds} stratified folds: the smallest target class has only "
            f"{smallest_class} rows."
        )

    splitter = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=cfg["seed"])
    fold = np.empty(len(data), dtype="int64")
    for fold_number, (_, test_rows) in enumerate(splitter.split(data, data[target])):
        fold[test_rows] = fold_number
    return pd.DataFrame({id_column: data[id_column].to_numpy(), FOLD_COLUMN: fold})


def write_folds(cfg: dict | None = None, overwrite: bool = False) -> pd.DataFrame:
    """Create ``cfg["paths"]["folds"]`` from the verified raw data.

    The file is frozen once created: an existing file is never replaced unless ``overwrite``
    is True (which needs an ADR and team approval). Lines end with ``\\n`` on every platform,
    so the file's SHA256 is the same everywhere.

    Parameters
    ----------
    cfg : dict or None, default None
        Shared configuration; ``load_config()`` is called when ``None``.
    overwrite : bool, default False
        Replace an existing folds file.

    Returns
    -------
    pandas.DataFrame
        The folds that were written (see ``make_folds``).

    Raises
    ------
    FileExistsError
        If the folds file already exists and ``overwrite`` is False.
    ValueError
        If the raw data fails verification or the folds cannot be made.
    """
    if cfg is None:
        cfg = load_config()
    path = Path(cfg["paths"]["folds"])
    if path.exists() and not overwrite:
        raise FileExistsError(
            f"{path} already exists. Folds are frozen once created; changing them needs an ADR "
            "and team approval (then call write_folds with overwrite=True)."
        )
    folds = make_folds(load_raw(cfg), cfg)
    _check_folds(folds, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    folds.to_csv(path, index=False, lineterminator="\n")
    return folds


def load_folds(cfg: dict | None = None) -> pd.DataFrame:
    """Read and check the frozen fold assignment.

    Parameters
    ----------
    cfg : dict or None, default None
        Shared configuration; ``load_config()`` is called when ``None``.

    Returns
    -------
    pandas.DataFrame
        The id column and ``"fold"``, one row per child of the raw data. Join it to the data
        on the id column; never use row positions.

    Raises
    ------
    FileNotFoundError
        If the folds file does not exist (create it once with ``write_folds``).
    ValueError
        If the columns, fold numbers, ids or row count are not as expected.
    """
    if cfg is None:
        cfg = load_config()
    folds = pd.read_csv(cfg["paths"]["folds"])
    _check_folds(folds, cfg)
    expected_rows = cfg["raw_shape"]["rows"]
    if len(folds) != expected_rows:
        raise ValueError(
            f"Folds file has {len(folds)} rows, but config raw_shape expects {expected_rows}."
        )
    return folds


def fold_summary(folds: pd.DataFrame, df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Count rows and the positive-class share of the target in each fold.

    Parameters
    ----------
    folds : pandas.DataFrame
        Output of ``make_folds`` or ``load_folds``.
    df : pandas.DataFrame
        Data with the id and target columns.
    cfg : dict
        Shared configuration with ``id_column`` and ``target``.

    Returns
    -------
    pandas.DataFrame
        Columns ``fold``, ``n``, ``n_positive`` and ``positive_rate``, one row per fold.
    """
    id_column, target = cfg["id_column"], cfg["target"]
    merged = folds.merge(df[[id_column, target]], on=id_column, how="left", validate="1:1")
    summary = merged.groupby(FOLD_COLUMN)[target].agg(n="size", n_positive="sum")
    summary["positive_rate"] = summary["n_positive"] / summary["n"]
    return summary.reset_index()


def _check_folds(folds: pd.DataFrame, cfg: dict) -> None:
    """Raise ``ValueError`` if a fold table is not well formed."""
    id_column, n_folds = cfg["id_column"], cfg["n_folds"]
    expected_columns = [id_column, FOLD_COLUMN]
    if list(folds.columns) != expected_columns:
        raise ValueError(f"Folds must have columns {expected_columns}, got {list(folds.columns)}.")
    if folds.isna().any().any():
        raise ValueError("Folds must not contain missing values.")
    if folds[id_column].duplicated().any():
        raise ValueError(f"Every {id_column!r} must appear in exactly one fold.")
    if not pd.api.types.is_integer_dtype(folds[FOLD_COLUMN]):
        raise ValueError("Fold numbers must be integers.")
    observed = sorted(folds[FOLD_COLUMN].unique().tolist())
    if observed != list(range(n_folds)):
        raise ValueError(f"Fold numbers must be 0..{n_folds - 1}, got {observed}.")


def main() -> None:
    """Create data/metadata/folds.csv once and print the per-fold class balance."""
    cfg = load_config()
    folds = write_folds(cfg)
    print(f"Wrote {cfg['paths']['folds']}: {len(folds)} rows, {cfg['n_folds']} folds.")
    print(fold_summary(folds, load_raw(cfg), cfg).to_string(index=False))


if __name__ == "__main__":
    main()
