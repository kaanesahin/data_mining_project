"""NSCH özel kodlarını eşler.

'Uygulanamaz' kodları ayrı bir kategoriye, 'gerçek eksik' kodları eksik
değere çevirir; kod listeleri configs/shared/base.yaml'dan okunur (ADR-002).

Sahip: K1 (Kaan) | Tarih: 11 Aralık 2026
"""

import pandas as pd

# Labels used in the "kind" column of count_special_codes; they match the config keys.
KIND_NOT_APPLICABLE = "not_applicable"
KIND_TRUE_MISSING = "true_missing"
COUNT_COLUMNS = ["column", "code", "kind", "count"]


def _code_columns(df: pd.DataFrame, cfg: dict) -> list[str]:
    """Return the columns special-code handling applies to.

    These are all numeric (non-boolean) columns except the target and id columns. Text columns
    are skipped: their cells are strings and cannot equal the numeric codes.
    """
    skip = {cfg["target"], cfg["id_column"]}
    return [
        col
        for col in df.columns
        if col not in skip
        and pd.api.types.is_numeric_dtype(df[col])
        and not pd.api.types.is_bool_dtype(df[col])
    ]


def _codes_for_column(col: str, cfg: dict) -> tuple[list, list]:
    """Return the (not applicable, true missing) codes that apply to one column.

    In ``special_codes.exempt_columns`` the values listed in ``special_codes.exempt_codes`` are
    real measurements, so they are removed from both code lists for that column.
    """
    codes = cfg["special_codes"]
    exempt = set(codes["exempt_codes"]) if col in codes["exempt_columns"] else set()
    not_applicable = [code for code in codes["not_applicable"] if code not in exempt]
    true_missing = [code for code in codes["true_missing"] if code not in exempt]
    return not_applicable, true_missing


def map_special_codes(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Map NSCH special codes to analysis values on a copy of the data.

    In every numeric column except the target and id columns, "not applicable" codes become
    ``cfg["special_codes"]["not_applicable_value"]`` (their own category) and "true missing"
    codes become NaN. Float values such as ``90.0`` or ``9999.0`` are matched as well; existing
    NaN stays NaN. Non-numeric columns are returned unchanged. In the columns listed in
    ``special_codes.exempt_columns``, the values in ``special_codes.exempt_codes`` are real
    measurements and are kept; the other codes are still mapped there.

    Parameters
    ----------
    df : pandas.DataFrame
        Raw data, e.g. from ``src.common.io.load_raw``. It is not modified.
    cfg : dict
        Shared configuration with ``target``, ``id_column`` and ``special_codes``.

    Returns
    -------
    pandas.DataFrame
        A new DataFrame with the same columns and index. Columns that received NaN become
        float.

    Notes
    -----
    No imputation happens here. Missing values are filled later inside each training fold only,
    so no statistic computed on test rows can leak into training.
    """
    na_value = cfg["special_codes"]["not_applicable_value"]
    out = df.copy()
    for col in _code_columns(out, cfg):
        not_applicable, true_missing = _codes_for_column(col, cfg)
        values = out[col]
        values = values.mask(values.isin(true_missing))
        out[col] = values.mask(values.isin(not_applicable), na_value)
    return out


def count_special_codes(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Count how many cells equal each special code, per column.

    Uses the same columns and codes as ``map_special_codes``: every numeric column except the
    target and id columns; in ``special_codes.exempt_columns`` the ``exempt_codes`` are real
    values and are not counted.

    Parameters
    ----------
    df : pandas.DataFrame
        Data to inspect (usually the raw data). It is not modified.
    cfg : dict
        Shared configuration with ``target``, ``id_column`` and ``special_codes``.

    Returns
    -------
    pandas.DataFrame
        Long table with columns ``column``, ``code``, ``kind`` (``"not_applicable"`` or
        ``"true_missing"``) and ``count``. Only rows with ``count > 0``, sorted by column, then
        code. Empty (with these columns) when no special code is present.
    """
    records = []
    for col in _code_columns(df, cfg):
        not_applicable, true_missing = _codes_for_column(col, cfg)
        code_kinds = [(code, KIND_NOT_APPLICABLE) for code in not_applicable]
        code_kinds += [(code, KIND_TRUE_MISSING) for code in true_missing]
        values = df[col]
        for code, kind in code_kinds:
            count = int((values == code).sum())
            if count > 0:
                records.append({"column": col, "code": code, "kind": kind, "count": count})

    result = pd.DataFrame(records, columns=COUNT_COLUMNS)
    result = result.astype({"code": "int64", "count": "int64"})
    return result.sort_values(["column", "code"], kind="stable").reset_index(drop=True)
