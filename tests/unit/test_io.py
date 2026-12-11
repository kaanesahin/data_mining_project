"""Unit tests for src/common/io.py; temporary files only, no real data needed."""

import hashlib
from pathlib import Path

import pytest

from src.common.io import expected_sha256, file_sha256, load_config, load_raw

REPO_ROOT = Path(__file__).resolve().parents[2]

SMALL_CSV = "child_id,flourishing_all4,A1\n0,0,90\n1,1,2\n2,0,9999\n"


def _write_version_md(path: Path, digest: str) -> None:
    path.write_text(
        "# Veri Sürümü\n\n## Boyut\n\n3 satır\n\n## SHA256\n\n"
        f"{digest}\n\n## NSCH kökeni\n\nTest\n",
        encoding="utf-8",
    )


def _small_cfg(tmp_path: Path, csv_text: str, digest: str | None) -> dict:
    """Write a tiny raw CSV (and optionally a version file) and return a matching config."""
    raw = tmp_path / "raw.csv"
    raw.write_bytes(csv_text.encode("utf-8"))  # exact bytes, no newline translation
    version = tmp_path / "dataset_version.md"
    if digest is not None:
        _write_version_md(version, digest)
    return {
        "paths": {"raw_csv": str(raw), "dataset_version": str(version)},
        "raw_shape": {"rows": 3, "cols": 3},
        "target": "flourishing_all4",
        "id_column": "child_id",
    }


def test_file_sha256_matches_hashlib(tmp_path):
    payload = b"child_id,flourishing_all4\n1,0\n2,1\n" * 1000
    path = tmp_path / "sample.csv"
    path.write_bytes(payload)
    assert file_sha256(str(path)) == hashlib.sha256(payload).hexdigest()


def test_file_sha256_small_chunks_give_same_digest(tmp_path):
    payload = bytes(range(256)) * 50
    path = tmp_path / "sample.bin"
    path.write_bytes(payload)
    assert file_sha256(str(path), chunk_size=7) == hashlib.sha256(payload).hexdigest()


def test_expected_sha256_reads_digest(tmp_path):
    digest = "ab" * 32
    path = tmp_path / "dataset_version.md"
    _write_version_md(path, digest)
    assert expected_sha256(str(path)) == digest


def test_expected_sha256_missing_section_returns_none(tmp_path):
    path = tmp_path / "dataset_version.md"
    path.write_text("# Veri Sürümü\n\n## Kaynak\n\nTest\n", encoding="utf-8")
    assert expected_sha256(str(path)) is None


def test_expected_sha256_empty_section_returns_none(tmp_path):
    path = tmp_path / "dataset_version.md"
    path.write_text("# Veri Sürümü\n\n## SHA256\n\n## NSCH kökeni\n\nTest\n", encoding="utf-8")
    assert expected_sha256(str(path)) is None


def test_expected_sha256_missing_file_returns_none(tmp_path):
    assert expected_sha256(str(tmp_path / "does_not_exist.md")) is None


def test_load_config_reads_real_base_yaml(monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    cfg = load_config()
    assert cfg["seed"] == 42
    assert cfg["target"] == "flourishing_all4"


def test_load_raw_passes_when_all_checks_match(tmp_path):
    digest = hashlib.sha256(SMALL_CSV.encode("utf-8")).hexdigest()
    df = load_raw(_small_cfg(tmp_path, SMALL_CSV, digest))
    assert df.shape == (3, 3)
    assert df["A1"].tolist() == [90, 2, 9999]


def test_load_raw_rejects_wrong_shape(tmp_path):
    cfg = _small_cfg(tmp_path, SMALL_CSV, None)
    cfg["raw_shape"]["rows"] = 4
    with pytest.raises(ValueError, match="shape"):
        load_raw(cfg)


def test_load_raw_rejects_missing_target(tmp_path):
    csv_text = SMALL_CSV.replace("flourishing_all4", "other")
    with pytest.raises(ValueError, match="missing required column"):
        load_raw(_small_cfg(tmp_path, csv_text, None))


def test_load_raw_rejects_duplicate_ids(tmp_path):
    csv_text = SMALL_CSV.replace("\n2,0,", "\n1,0,")
    with pytest.raises(ValueError, match="must be unique"):
        load_raw(_small_cfg(tmp_path, csv_text, None))


def test_load_raw_rejects_sha256_mismatch(tmp_path):
    with pytest.raises(ValueError, match="SHA256"):
        load_raw(_small_cfg(tmp_path, SMALL_CSV, "0" * 64))
