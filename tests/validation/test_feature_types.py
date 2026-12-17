"""Validation tests on data/metadata/feature_types.csv (K3); skipped until the file exists."""

from pathlib import Path

import numpy as np
import pytest

from src.common.io import load_config, load_raw
from src.common.preprocess import load_feature_types, prepare_features, preprocessor_for

REPO_ROOT = Path(__file__).resolve().parents[2]
BASE = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))

pytestmark = pytest.mark.skipif(
    not (REPO_ROOT / BASE["paths"]["feature_types"]).exists(),
    reason="feature_types.csv is not in the repository yet (K3)",
)


@pytest.fixture(scope="module")
def cfg() -> dict:
    """Real config with paths made absolute, so the tests do not depend on the working folder."""
    return {**BASE, "paths": {key: str(REPO_ROOT / value) for key, value in BASE["paths"].items()}}


def test_every_valid_feature_has_a_type(cfg):
    X, _ = prepare_features(load_raw(cfg), cfg)
    missing = sorted(set(X.columns) - set(load_feature_types(cfg).index))
    assert not missing, f"{len(missing)} feature(s) without a type: {missing[:20]}"


def test_no_type_for_a_column_that_is_not_a_feature(cfg):
    X, _ = prepare_features(load_raw(cfg), cfg)
    extra = sorted(set(load_feature_types(cfg).index) - set(X.columns))
    assert not extra, f"{len(extra)} typed column(s) are not valid features: {extra[:20]}"


def test_real_data_can_be_preprocessed(cfg):
    X, _ = prepare_features(load_raw(cfg), cfg)
    out = preprocessor_for(X.columns, cfg).fit_transform(X)
    assert out.shape == X.shape
    assert np.isfinite(out.to_numpy()).all()
