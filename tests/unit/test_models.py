"""Unit tests for src/evaluation/models.py (TU-06); synthetic data only."""

import copy
from pathlib import Path

import numpy as np
import pytest
import yaml
from sklearn.datasets import make_classification

from src.common.io import load_config
from src.evaluation.models import EXPECTED_MODELS, MIN_MODELS, build_models, load_model_settings

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def cfg() -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    config["paths"]["models_config"] = str(REPO_ROOT / "configs" / "shared" / "models.yaml")
    return config


@pytest.fixture(scope="module")
def data() -> tuple[np.ndarray, np.ndarray]:
    return make_classification(n_samples=200, n_features=20, random_state=42)


def test_twelve_models_plus_dummy(cfg):
    models = build_models(cfg)
    assert len(models) == EXPECTED_MODELS + 1
    assert list(models)[-1] == "Dummy"
    assert EXPECTED_MODELS >= MIN_MODELS
    assert len(build_models(cfg, include_reference=False)) == EXPECTED_MODELS


def test_seed_set_where_supported(cfg):
    for name, model in build_models(cfg).items():
        params = model.get_params()
        if "random_state" in params:
            assert params["random_state"] == cfg["seed"], name


def test_fixed_parameters_from_yaml(cfg):
    models = build_models(cfg)
    assert models["LogisticRegression"].get_params()["C"] == 0.1
    assert models["kNN"].get_params()["n_neighbors"] == 15
    assert models["RandomForest"].get_params()["n_estimators"] == 300
    assert models["MLP"].get_params()["hidden_layer_sizes"] == (64,)
    assert models["SVM_RBF"].get_params()["probability"] is True


# SVC(probability=True) is deprecated in scikit-learn 1.9 (removed in 1.11); the pinned 1.9.1
# still supports it, so the FutureWarning is expected here (see the K2 worklog).
@pytest.mark.filterwarnings("ignore::sklearn.exceptions.ConvergenceWarning")
@pytest.mark.filterwarnings("ignore:The `probability` parameter was deprecated:FutureWarning")
def test_every_model_fits_and_gives_probabilities(cfg, data):
    X, y = data
    for name, model in build_models(cfg).items():
        model.fit(X, y)
        proba = model.predict_proba(X)
        assert proba.shape == (len(y), 2), name
        assert np.allclose(proba.sum(axis=1), 1.0), name


def test_same_seed_gives_same_predictions(cfg, data):
    X, y = data
    first = build_models(cfg)["RandomForest"].fit(X, y).predict_proba(X)
    second = build_models(cfg)["RandomForest"].fit(X, y).predict_proba(X)
    assert np.array_equal(first, second)


def _write_settings(tmp_path: Path, settings: dict, cfg: dict) -> dict:
    path = tmp_path / "models.yaml"
    path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    new_cfg = copy.deepcopy(cfg)
    new_cfg["paths"]["models_config"] = str(path)
    return new_cfg


def test_wrong_model_count_rejected(cfg, tmp_path):
    settings = load_model_settings(cfg)
    settings["models"] = settings["models"][:11]
    with pytest.raises(ValueError, match="12 models"):
        load_model_settings(_write_settings(tmp_path, settings, cfg))


def test_non_sklearn_class_rejected(cfg, tmp_path):
    settings = load_model_settings(cfg)
    settings["models"][0]["class"] = "os.system"
    with pytest.raises(ValueError, match="scikit-learn"):
        load_model_settings(_write_settings(tmp_path, settings, cfg))


def test_duplicate_name_rejected(cfg, tmp_path):
    settings = load_model_settings(cfg)
    settings["models"][1]["name"] = settings["models"][0]["name"]
    with pytest.raises(ValueError, match="unique"):
        load_model_settings(_write_settings(tmp_path, settings, cfg))
