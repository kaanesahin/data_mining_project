"""Unit tests for src/evaluation/registry.py (TI-05); temporary git repositories only."""

import subprocess
from pathlib import Path

import pandas as pd
import pytest

from src.evaluation.registry import (
    REGISTRY_COLUMNS,
    REPRO_REGISTRY_ENV,
    DirtyWorkingTreeError,
    finish_run,
    git_state,
    read_registry,
    registry_path,
    start_run,
)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A tiny committed repo with a data file, a folds file, a config and an empty registry."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test")
    (tmp_path / "raw.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (tmp_path / "folds.csv").write_text("child_id,fold\n0,0\n", encoding="utf-8")
    (tmp_path / "models.yaml").write_text("models: []\n", encoding="utf-8")
    (tmp_path / "registry.csv").write_text(",".join(REGISTRY_COLUMNS) + "\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def _cfg(repo: Path) -> dict:
    return {
        "seed": 42,
        "paths": {
            "raw_csv": str(repo / "raw.csv"),
            "folds": str(repo / "folds.csv"),
            "registry": str(repo / "registry.csv"),
        },
    }


def _start(repo: Path, exp_id: str = "EXP-T-01", **kwargs) -> dict:
    return start_run(
        exp_id,
        "test run",
        _cfg(repo),
        config_paths=[str(repo / "models.yaml")],
        n_samples=1,
        repo_root=repo,
        **kwargs,
    )


def test_clean_repo_start_and_finish(repo):
    commit, dirty = git_state(repo)
    assert not dirty
    _start(repo)
    table = read_registry(_cfg(repo))
    assert list(table.columns) == REGISTRY_COLUMNS
    row = table.iloc[0]
    assert row["commit"] == commit and row["dirty"] == "False"
    assert row["status"] == "running" and row["seed"] == "42"
    assert len(row["dataset_sha256"]) == 64 and len(row["config_sha256"]) == 64
    finish_run("EXP-T-01", _cfg(repo))
    assert read_registry(_cfg(repo)).iloc[0]["status"] == "done"


def test_dirty_repo_rejected(repo):
    (repo / "models.yaml").write_text("models: [changed]\n", encoding="utf-8")
    with pytest.raises(DirtyWorkingTreeError):
        _start(repo)
    assert read_registry(_cfg(repo)).empty


def test_untracked_files_do_not_count_as_dirty(repo):
    (repo / "new_result.csv").write_text("x\n1\n", encoding="utf-8")
    assert git_state(repo)[1] is False


def test_allow_dirty_records_flag(repo):
    (repo / "models.yaml").write_text("models: [changed]\n", encoding="utf-8")
    row = _start(repo, allow_dirty=True)
    assert row["dirty"] == "True"


def test_duplicate_id_and_bad_finish_rejected(repo):
    _start(repo)
    _git(repo, "commit", "-q", "-am", "registry row")
    with pytest.raises(ValueError, match="already"):
        _start(repo)
    with pytest.raises(ValueError, match="not in the registry"):
        finish_run("EXP-NOPE", _cfg(repo))
    with pytest.raises(ValueError, match="Status"):
        finish_run("EXP-T-01", _cfg(repo), status="maybe")
    finish_run("EXP-T-01", _cfg(repo), status="failed")
    with pytest.raises(ValueError, match="not running"):
        finish_run("EXP-T-01", _cfg(repo))
    assert pd.read_csv(repo / "registry.csv")["status"].tolist() == ["failed"]


def test_reproduction_registry_reuses_ids_and_allows_dirty(repo, monkeypatch):
    """run_all.py: the same EXP-ID again, in a separate registry, on a dirty tree."""
    _start(repo)
    finish_run("EXP-T-01", _cfg(repo))
    _git(repo, "commit", "-q", "-am", "official run")
    repro = repo / "processed" / "repro_registry.csv"
    monkeypatch.setenv(REPRO_REGISTRY_ENV, str(repro))
    (repo / "models.yaml").write_text("models: [changed]\n", encoding="utf-8")
    row = _start(repo)
    finish_run("EXP-T-01", _cfg(repo))
    assert row["dirty"] == "True"
    assert read_registry(_cfg(repo)).iloc[0]["status"] == "done"
    assert registry_path(_cfg(repo)) == repro
    monkeypatch.delenv(REPRO_REGISTRY_ENV)
    official = read_registry(_cfg(repo))
    assert len(official) == 1 and official.iloc[0]["dirty"] == "False"
