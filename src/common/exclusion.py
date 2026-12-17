"""Dışlanan sütunları tanımlar ve geçerli değişken kümesini döndürür.

Hedef, kimlik, sızıntılı sütun (ASDDrType_23), yönetsel/anket tasarımı sütunları ve
flourishing türevleri gerekçe ve kaynaklarıyla data/metadata/exclusion_table.csv'de tutulur
(ADR-002). Dışlanan sütunların tek kaynağı bu CSV'dir; Python'da sütun listesi yoktur.
Seçim yalnızca sütun adına göre yapıldığı için ham veride de kodları eşlenmiş veride de çalışır.

Sahip: K1 (Kaan) | Tarih: 12 Aralık 2026
"""

import pandas as pd

# Required columns of exclusion_table.csv and the allowed values of its "category" column.
TABLE_COLUMNS = ["column", "category", "reason", "source"]
ALLOWED_CATEGORIES = {"target", "identifier", "target_derived", "leakage", "administrative", "duplicate"}


def load_exclusion_table(cfg: dict) -> pd.DataFrame:
    """Read and validate the exclusion table.

    Parameters
    ----------
    cfg : dict
        Shared configuration with ``paths.exclusion_table``, ``target`` and ``id_column``.

    Returns
    -------
    pandas.DataFrame
        One row per excluded column with ``column``, ``category``, ``reason`` and ``source``,
        surrounding whitespace removed, in file order.

    Raises
    ------
    ValueError
        If a required column is missing, a cell is empty, a column is listed twice, a category
        is not allowed, or the target or id column is not excluded.
    FileNotFoundError
        If the table does not exist.
    """
    path = cfg["paths"]["exclusion_table"]
    table = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    missing = [col for col in TABLE_COLUMNS if col not in table.columns]
    if missing:
        raise ValueError(f"Exclusion table {path!r} is missing required column(s): {missing}.")
    table = table[TABLE_COLUMNS].apply(lambda values: values.str.strip())

    empty = table[(table == "").any(axis=1)]
    if not empty.empty:
        rows = (empty.index + 2).tolist()  # +2: header line and 1-based line numbers
        raise ValueError(f"Exclusion table {path!r} has empty cells on line(s) {rows}.")
    duplicated = table.loc[table["column"].duplicated(), "column"].tolist()
    if duplicated:
        raise ValueError(f"Exclusion table {path!r} lists column(s) more than once: {duplicated}.")
    bad = sorted(set(table["category"]) - ALLOWED_CATEGORIES)
    if bad:
        raise ValueError(
            f"Exclusion table {path!r} has unknown category value(s) {bad}; "
            f"allowed: {sorted(ALLOWED_CATEGORIES)}."
        )
    listed = set(table["column"])
    not_excluded = [col for col in (cfg["target"], cfg["id_column"]) if col not in listed]
    if not_excluded:
        raise ValueError(
            f"Exclusion table {path!r} must exclude the target and id columns; missing: "
            f"{not_excluded}."
        )
    return table


def excluded_columns(cfg: dict) -> list[str]:
    """Return the names of all excluded columns, in table order.

    Parameters
    ----------
    cfg : dict
        Shared configuration (see ``load_exclusion_table``).

    Returns
    -------
    list of str
        Excluded column names.
    """
    return load_exclusion_table(cfg)["column"].tolist()


def valid_feature_columns(df: pd.DataFrame, cfg: dict) -> list[str]:
    """Return the columns of ``df`` that are not excluded, in the original column order.

    Parameters
    ----------
    df : pandas.DataFrame
        Raw or code-mapped data with all original columns. It is not modified.
    cfg : dict
        Shared configuration (see ``load_exclusion_table``).

    Returns
    -------
    list of str
        Valid feature column names.

    Raises
    ------
    ValueError
        If an excluded column is missing from ``df`` (a wrong or already-reduced frame).
    """
    excluded = excluded_columns(cfg)
    missing = [col for col in excluded if col not in df.columns]
    if missing:
        raise ValueError(f"Excluded column(s) not found in the data: {missing}.")
    excluded_set = set(excluded)
    return [col for col in df.columns if col not in excluded_set]


def split_features_target(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.Series]:
    """Split data into the valid feature matrix and the target.

    Parameters
    ----------
    df : pandas.DataFrame
        Raw or code-mapped data with all original columns. It is not modified.
    cfg : dict
        Shared configuration (see ``load_exclusion_table``).

    Returns
    -------
    X : pandas.DataFrame
        Valid feature columns only, in the original order (a new DataFrame).
    y : pandas.Series
        The target column ``cfg["target"]``.

    Raises
    ------
    ValueError
        If an excluded column is missing from ``df``.
    """
    features = valid_feature_columns(df, cfg)
    return df[features].copy(), df[cfg["target"]].copy()


def exclusion_summary(cfg: dict) -> pd.DataFrame:
    """Count excluded columns per category.

    Parameters
    ----------
    cfg : dict
        Shared configuration (see ``load_exclusion_table``).

    Returns
    -------
    pandas.DataFrame
        Columns ``category`` and ``n_columns``, sorted by category.
    """
    table = load_exclusion_table(cfg)
    summary = table.groupby("category").size().rename("n_columns").reset_index()
    return summary.sort_values("category").reset_index(drop=True)
