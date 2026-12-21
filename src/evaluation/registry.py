"""Resmi deney kaydını tutar.

Her EXP-ID koşusunu başlatır ve bitirir; commit, dirty durumu, config
özetleri, seed ve ortamı experiments/registry.csv'ye yazar. Commit
edilmemiş değişiklik varsa koşuyu reddeder (TI-05).

Kullanım:
    start_run("EXP-BASE-CLS-01", "baseline classification", cfg,
              config_paths=[...], output_path="results/raw/EXP-BASE-CLS-01_oof.csv", ...)
    ... deney ...
    finish_run("EXP-BASE-CLS-01", cfg)            # ya da status="failed"

Yeniden üretim (scripts/run_all.py): NSCH_REPRO_REGISTRY ortam değişkeni bir dosya yolu
gösteriyorsa kayıt experiments/registry.csv yerine oraya yazılır (aynı EXP-ID'ler yeniden
kullanılabilir) ve dirty ağaç reddedilmez; commit ve dirty durumu yine kayda geçer.

Sahip: K2 (Osman) | Issue: #18 | Tarih: 13 Aralık 2026 | Güncelleme: 21 Aralık 2026 (yeniden üretim)
"""

import hashlib
import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd
import sklearn

from src.common.io import file_sha256

# Set by scripts/run_all.py: the registry of a reproduction run (outside version control).
REPRO_REGISTRY_ENV = "NSCH_REPRO_REGISTRY"

REGISTRY_COLUMNS = [
    "exp_id",
    "scope",
    "dataset_sha256",
    "n_samples",
    "folds_sha256",
    "commit",
    "dirty",
    "config_paths",
    "config_sha256",
    "seed",
    "environment",
    "date",
    "metrics_path",
    "output_path",
    "log_path",
    "status",
]
RUNNING, DONE, FAILED = "running", "done", "failed"


class DirtyWorkingTreeError(RuntimeError):
    """Raised when an official run is started with uncommitted changes to tracked files."""


def git_state(repo_root: str | Path = ".") -> tuple[str, bool]:
    """Return ``(commit hash, dirty)`` of the repository.

    ``dirty`` is True if a tracked file has uncommitted changes. Untracked files (e.g. new
    result files) do not count.
    """

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=repo_root, capture_output=True, text=True, check=True
        ).stdout.strip()

    commit = git("rev-parse", "HEAD")
    dirty = bool(git("status", "--porcelain", "--untracked-files=no"))
    return commit, dirty


def configs_sha256(paths: list[str]) -> str:
    """One SHA256 over the given config files, in the given order."""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(Path(path).read_bytes())
    return digest.hexdigest()


def environment() -> str:
    """Short description of the Python, scikit-learn and pandas versions."""
    return f"python {platform.python_version()}; sklearn {sklearn.__version__}; pandas {pd.__version__}"


def registry_path(cfg: dict) -> Path:
    """The registry file: ``paths.registry``, or the reproduction registry when
    ``REPRO_REGISTRY_ENV`` is set (``scripts/run_all.py``)."""
    return Path(os.environ.get(REPRO_REGISTRY_ENV) or cfg["paths"]["registry"])


def read_registry(cfg: dict) -> pd.DataFrame:
    """Read the registry (empty table with the columns if the file has no rows yet)."""
    path = registry_path(cfg)
    if not path.exists():
        return pd.DataFrame(columns=REGISTRY_COLUMNS)
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _write_registry(table: pd.DataFrame, cfg: dict) -> None:
    path = registry_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    table[REGISTRY_COLUMNS].to_csv(path, index=False, lineterminator="\n")


def start_run(
    exp_id: str,
    scope: str,
    cfg: dict,
    config_paths: list[str],
    n_samples: int,
    metrics_path: str = "",
    output_path: str = "",
    log_path: str = "",
    repo_root: str | Path = ".",
    allow_dirty: bool = False,
) -> dict:
    """Record the start of an official run (status ``running``).

    Parameters
    ----------
    exp_id : str
        Unique id such as ``"EXP-BASE-CLS-01"``.
    scope : str
        Short description of the experiment.
    cfg : dict
        Shared configuration (``seed``, ``paths.raw_csv``, ``paths.folds``, ``paths.registry``).
    config_paths : list of str
        Config files that define the run; their joint SHA256 is recorded.
    n_samples : int
        Number of rows used.
    metrics_path, output_path, log_path : str
        Where the run writes its outputs.
    repo_root : str or Path
        Repository root for the git checks.
    allow_dirty : bool, default False
        Only for tests and trial runs; official runs must start from a clean commit.

    Returns
    -------
    dict
        The new registry row.

    Raises
    ------
    DirtyWorkingTreeError
        If tracked files have uncommitted changes and ``allow_dirty`` is False.
    ValueError
        If ``exp_id`` is already in the registry.
    """
    commit, dirty = git_state(repo_root)
    # A reproduction run (run_all.py) rewrites tracked result files, so the tree becomes dirty
    # after its first experiment; it writes to its own registry and records the dirty flag.
    allow_dirty = allow_dirty or bool(os.environ.get(REPRO_REGISTRY_ENV))
    if dirty and not allow_dirty:
        raise DirtyWorkingTreeError(
            f"{exp_id}: uncommitted changes in tracked files; commit them before an official run."
        )
    table = read_registry(cfg)
    if exp_id in set(table["exp_id"]):
        raise ValueError(f"{exp_id} is already in the registry; use a new id.")
    row = {
        "exp_id": exp_id,
        "scope": scope,
        "dataset_sha256": file_sha256(cfg["paths"]["raw_csv"]),
        "n_samples": str(n_samples),
        "folds_sha256": file_sha256(cfg["paths"]["folds"]),
        "commit": commit,
        "dirty": str(dirty),
        "config_paths": ";".join(config_paths),
        "config_sha256": configs_sha256(config_paths),
        "seed": str(cfg["seed"]),
        "environment": environment(),
        "date": datetime.now().astimezone().isoformat(timespec="seconds"),
        "metrics_path": metrics_path,
        "output_path": output_path,
        "log_path": log_path,
        "status": RUNNING,
    }
    _write_registry(pd.concat([table, pd.DataFrame([row])], ignore_index=True), cfg)
    return row


def finish_run(exp_id: str, cfg: dict, status: str = DONE) -> None:
    """Set the status of a running experiment to ``done`` or ``failed``.

    Raises
    ------
    ValueError
        If the id is not in the registry, is not running, or the status is not allowed.
    """
    if status not in (DONE, FAILED):
        raise ValueError(f"Status must be {DONE!r} or {FAILED!r}, got {status!r}.")
    table = read_registry(cfg)
    match = table["exp_id"] == exp_id
    if not match.any():
        raise ValueError(f"{exp_id} is not in the registry.")
    if table.loc[match, "status"].iloc[0] != RUNNING:
        raise ValueError(f"{exp_id} is not running (status {table.loc[match, 'status'].iloc[0]}).")
    table.loc[match, "status"] = status
    _write_registry(table, cfg)
