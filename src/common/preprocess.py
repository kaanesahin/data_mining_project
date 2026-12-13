"""Fold içi ön işleme hattını kurar.

Sürekli değişkenlerde medyan, kategoriklerde en sık değerle doldurma ve
ölçekleme yapar; hat yalnızca o fold'un eğitim satırlarına fit edilir.
Sınıflandırma, seçim ve kümeleme aynı arayüzü kullanır.

Doldurma değeri yalnızca gerçek cevaplardan hesaplanır: "uygulanamaz" (-1) hücreleri
medyana ve en sık değere katılmaz (ADR-002). Değişken türleri
data/metadata/feature_types.csv'den, kodlar configs/shared/base.yaml'dan okunur.

Kullanım:
    X, y = prepare_features(load_raw(cfg), cfg)
    hat = preprocessor_for(X.columns, cfg)
    hat.fit(X.loc[egitim]); hat.transform(X.loc[test])

Sahip: K1 (Kaan) | Tarih: 13 Aralık 2026
"""

from collections.abc import Iterable

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.validation import check_is_fitted

from src.common.codes import map_special_codes
from src.common.exclusion import split_features_target

# Columns of feature_types.csv and the allowed values of its "type" column.
TYPE_COLUMNS = ["column", "type", "reason"]
CONTINUOUS = "continuous"
CATEGORICAL = "categorical"


class ApplicableValueImputer(TransformerMixin, BaseEstimator):
    """Fill missing values with a statistic of the real answers only.

    "Not applicable" cells stay as they are and are ignored when the statistic is computed.
    Otherwise a missing answer would often be filled with "not applicable", which is wrong: a
    true missing value means that the question did apply to the child.

    Parameters
    ----------
    strategy : str
        ``"median"`` or ``"most_frequent"`` (the smallest value on a tie).
    not_applicable_value : float
        Value that marks "not applicable" (``special_codes.not_applicable_value``).

    Attributes
    ----------
    statistics_ : pandas.Series
        Fill value of every column. A column without any real answer in the training rows is
        filled with ``not_applicable_value``.
    """

    def __init__(self, strategy: str, not_applicable_value: float):
        self.strategy = strategy
        self.not_applicable_value = not_applicable_value

    def fit(self, X: pd.DataFrame, y=None) -> "ApplicableValueImputer":
        """Learn one fill value per column from the rows of ``X``."""
        if self.strategy not in ("median", "most_frequent"):
            raise ValueError(f"Unknown imputation strategy {self.strategy!r}.")
        answers = X.where(X != self.not_applicable_value)
        if self.strategy == "median":
            statistics = answers.median()
        else:
            statistics = answers.apply(_most_frequent)
        self.statistics_ = statistics.astype(float).fillna(float(self.not_applicable_value))
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Return a copy of ``X`` with missing values filled by the learned statistics."""
        check_is_fitted(self, "statistics_")
        return X.astype(float).fillna(self.statistics_)

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        """Return the column names; they do not change."""
        check_is_fitted(self, "statistics_")
        return self.feature_names_in_


def _most_frequent(values: pd.Series) -> float:
    """Return the most frequent non-missing value (the smallest on a tie), or NaN if none."""
    modes = values.mode(dropna=True)
    return float(modes.iloc[0]) if len(modes) else float("nan")


def text_columns_to_numeric(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Convert text columns that hold numbers into numeric columns.

    Blank cells become NaN and number texts such as ``"90"`` become numbers, so special codes
    written as text are mapped like all others. The only such column in the raw data is
    ``nomObesity6to17_23``. The rule works cell by cell and learns nothing from the data.

    Parameters
    ----------
    df : pandas.DataFrame
        Raw data. It is not modified.
    cfg : dict
        Shared configuration with ``target`` and ``id_column``, which are left untouched.

    Returns
    -------
    pandas.DataFrame
        A copy in which every other column is numeric.

    Raises
    ------
    ValueError
        If a text column contains a value that is neither blank nor a number.
    """
    out = df.copy()
    skip = {cfg["target"], cfg["id_column"]}
    for col in out.columns:
        if col in skip or pd.api.types.is_numeric_dtype(out[col]):
            continue
        text = out[col].astype("string").str.strip()
        blank = text.isna() | (text == "")
        numbers = pd.to_numeric(text.mask(blank), errors="coerce").astype("float64")
        invalid = sorted(text[~blank & numbers.isna()].unique().tolist())
        if invalid:
            raise ValueError(f"Text column {col!r} has non-numeric values: {invalid}.")
        out[col] = numbers
    return out


def prepare_features(raw: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.Series]:
    """Turn the raw data into the valid numeric features and the target.

    Text columns are converted, special codes are mapped and excluded columns are dropped.
    Nothing is learned from the data here, so this may run once on all rows. Missing values are
    still NaN afterwards; they are filled inside each training fold by ``preprocessor_for``.

    Parameters
    ----------
    raw : pandas.DataFrame
        Output of ``src.common.io.load_raw``. It is not modified.
    cfg : dict
        Shared configuration.

    Returns
    -------
    X : pandas.DataFrame
        Valid features, all numeric, with the index of ``raw``.
    y : pandas.Series
        The target, with the same index.
    """
    return split_features_target(map_special_codes(text_columns_to_numeric(raw, cfg), cfg), cfg)


def load_feature_types(cfg: dict) -> pd.Series:
    """Read and check the continuous / categorical label of every feature.

    Parameters
    ----------
    cfg : dict
        Shared configuration with ``paths.feature_types``.

    Returns
    -------
    pandas.Series
        ``"continuous"`` or ``"categorical"``, indexed by column name.

    Raises
    ------
    ValueError
        If a required column is missing, a cell is empty, a feature is listed twice or a type
        is not allowed.
    FileNotFoundError
        If the file does not exist.
    """
    path = cfg["paths"]["feature_types"]
    table = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    missing = [col for col in TYPE_COLUMNS if col not in table.columns]
    if missing:
        raise ValueError(f"Feature types {path!r} is missing required column(s): {missing}.")
    table = table[TYPE_COLUMNS].apply(lambda values: values.str.strip())
    if (table == "").any(axis=None):
        raise ValueError(f"Feature types {path!r} has empty cells.")
    duplicated = table.loc[table["column"].duplicated(), "column"].tolist()
    if duplicated:
        raise ValueError(f"Feature types {path!r} lists feature(s) more than once: {duplicated}.")
    bad = sorted(set(table["type"]) - {CONTINUOUS, CATEGORICAL})
    if bad:
        raise ValueError(
            f"Feature types {path!r} has unknown type(s) {bad}; "
            f"allowed: {[CONTINUOUS, CATEGORICAL]}."
        )
    return table.set_index("column")["type"]


def build_preprocessor(
    continuous: list[str], categorical: list[str], cfg: dict
) -> ColumnTransformer:
    """Build the unfitted imputation and scaling step for the given columns.

    Fit it on the training rows of a fold only. It returns a DataFrame with the same column
    names, continuous columns first, without missing values. One input column gives exactly one
    output column, so k selected variables stay k columns.

    Parameters
    ----------
    continuous : list of str
        Columns filled with the median.
    categorical : list of str
        Columns filled with the most frequent value.
    cfg : dict
        Shared configuration with ``special_codes.not_applicable_value``.

    Returns
    -------
    sklearn.compose.ColumnTransformer
        Unfitted transformer; use it alone or as the first step of a scikit-learn pipeline.

    Raises
    ------
    ValueError
        If no column is given or a column is listed under both types.
    """
    both = sorted(set(continuous) & set(categorical))
    if both:
        raise ValueError(f"Column(s) listed as both continuous and categorical: {both}.")
    if not continuous and not categorical:
        raise ValueError("At least one column is needed to build the preprocessor.")
    not_applicable = cfg["special_codes"]["not_applicable_value"]

    def branch(strategy: str) -> Pipeline:
        return Pipeline(
            [
                ("impute", ApplicableValueImputer(strategy, not_applicable)),
                ("scale", StandardScaler()),
            ]
        )

    transformer = ColumnTransformer(
        [
            (CONTINUOUS, branch("median"), list(continuous)),
            (CATEGORICAL, branch("most_frequent"), list(categorical)),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return transformer.set_output(transform="pandas")


def preprocessor_for(columns: Iterable[str], cfg: dict) -> ColumnTransformer:
    """Build the preprocessor for a set of features using feature_types.csv.

    Works for the full valid set and for any selected subset.

    Parameters
    ----------
    columns : iterable of str
        Feature names, e.g. ``X.columns`` or a selected feature list.
    cfg : dict
        Shared configuration.

    Returns
    -------
    sklearn.compose.ColumnTransformer
        Unfitted transformer (see ``build_preprocessor``).

    Raises
    ------
    ValueError
        If a feature has no type in feature_types.csv.
    """
    types = load_feature_types(cfg)
    names = list(columns)
    unknown = [name for name in names if name not in types.index]
    if unknown:
        raise ValueError(f"No type in feature_types.csv for {len(unknown)} feature(s): {unknown}.")
    continuous = [name for name in names if types[name] == CONTINUOUS]
    categorical = [name for name in names if types[name] == CATEGORICAL]
    return build_preprocessor(continuous, categorical, cfg)
