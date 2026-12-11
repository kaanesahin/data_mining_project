"""Ham NSCH 2023 CSV'sini yükler ve doğrular.

Satır/sütun sayısını base.yaml'daki raw_shape ile karşılaştırır; hedef ve kimlik
sütunlarının varlığını, kimlik tekrarını ve dosyanın SHA256 özetini
data/metadata/dataset_version.md'deki kayıtla kontrol eder.

Sahip: K1 (Kaan) | Tarih: 11 Aralık 2026
"""

import hashlib
from pathlib import Path

import pandas as pd
import yaml

# Markdown heading in dataset_version.md under which the expected digest is written.
SHA256_HEADING = "## SHA256"


def load_config(path: str = "configs/shared/base.yaml") -> dict:
    """Read the shared YAML configuration.

    Parameters
    ----------
    path : str, default "configs/shared/base.yaml"
        Path of the YAML file, relative to the repository root (scripts run from the root).

    Returns
    -------
    dict
        Parsed configuration (seed, paths, raw_shape, target, id_column, special_codes, ...).

    Raises
    ------
    FileNotFoundError
        If ``path`` does not exist.
    TypeError
        If the file does not contain a YAML mapping at the top level.
    """
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise TypeError(
            f"Config file {path!r} must contain a YAML mapping, got {type(cfg).__name__}."
        )
    return cfg


def file_sha256(path: str, chunk_size: int = 1 << 20) -> str:
    """Compute the SHA256 digest of a file, reading it in binary chunks.

    Parameters
    ----------
    path : str
        File to hash.
    chunk_size : int, default 1 << 20
        Number of bytes read per step (1 MiB), so large files never load into memory at once.

    Returns
    -------
    str
        Lowercase hexadecimal SHA256 digest (64 characters).

    Raises
    ------
    ValueError
        If ``chunk_size`` is not positive (a zero-size read would silently hash nothing).
    FileNotFoundError
        If ``path`` does not exist.
    """
    if chunk_size <= 0:
        raise ValueError(f"chunk_size must be positive, got {chunk_size}.")
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_sha256(version_md_path: str) -> str | None:
    """Read the recorded SHA256 digest from dataset_version.md.

    The value is the first non-empty line after the ``## SHA256`` heading.

    Parameters
    ----------
    version_md_path : str
        Path of ``data/metadata/dataset_version.md``.

    Returns
    -------
    str or None
        The recorded digest, stripped of surrounding whitespace. ``None`` if the file does not
        exist, the heading is missing, or no value follows the heading (end of file or the
        next heading comes first).
    """
    path = Path(version_md_path)
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if line.strip() != SHA256_HEADING:
            continue
        for candidate in lines[index + 1 :]:
            value = candidate.strip()
            if not value:
                continue
            if value.startswith("#"):
                return None
            return value
        return None
    return None


def load_raw(cfg: dict | None = None, verify: bool = True) -> pd.DataFrame:
    """Load the raw NSCH 2023 CSV exactly as stored, optionally verifying it.

    Parameters
    ----------
    cfg : dict or None, default None
        Shared configuration; ``load_config()`` is called when ``None``.
    verify : bool, default True
        Check shape, required columns, id uniqueness and the SHA256 recorded in
        dataset_version.md before returning.

    Returns
    -------
    pandas.DataFrame
        The raw data, unchanged (special codes are not mapped here; see
        ``src.common.codes.map_special_codes``).

    Raises
    ------
    ValueError
        If ``verify`` is True and the shape differs from ``cfg["raw_shape"]``, the target or id
        column is missing, the id column has duplicates, or dataset_version.md records a SHA256
        that differs from the file's digest.
    FileNotFoundError
        If the raw CSV does not exist.
    """
    if cfg is None:
        cfg = load_config()
    raw_path = cfg["paths"]["raw_csv"]
    df = pd.read_csv(raw_path, low_memory=False)
    if verify:
        _verify_raw(df, cfg, raw_path)
    return df


def _verify_raw(df: pd.DataFrame, cfg: dict, raw_path: str) -> None:
    """Raise ``ValueError`` if the loaded raw data does not match the configuration."""
    expected_shape = (cfg["raw_shape"]["rows"], cfg["raw_shape"]["cols"])
    if df.shape != expected_shape:
        raise ValueError(
            f"Raw data {raw_path!r} has shape {df.shape}, but config raw_shape expects "
            f"{expected_shape} (rows, cols)."
        )

    required = [cfg["target"], cfg["id_column"]]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Raw data {raw_path!r} is missing required column(s): {missing}.")

    id_column = cfg["id_column"]
    duplicated = df[id_column].duplicated(keep=False)
    if duplicated.any():
        values = sorted(df.loc[duplicated, id_column].unique().tolist())
        raise ValueError(
            f"Id column {id_column!r} must be unique, but {int(duplicated.sum())} rows share "
            f"duplicated values: {values}."
        )

    version_path = cfg["paths"].get("dataset_version")
    recorded = expected_sha256(version_path) if version_path else None
    if recorded is not None:
        actual = file_sha256(raw_path)
        if actual != recorded.lower():
            raise ValueError(
                f"SHA256 of {raw_path!r} is {actual}, but {version_path!r} records {recorded}. "
                "The raw file must never change; restore it or update the record via an ADR."
            )
