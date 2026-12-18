"""Sınıflandırıcıları yapılandırmadan kurar.

11 sınıflandırıcı ve Dummy referansı yalnızca configs/shared/models.yaml'dan
okunur; parametreler sabittir, hiperparametre ayarı yapılmaz (ADR-003, TU-06).
random_state, base.yaml'daki seed ile destekleyen her modele verilir.

Sahip: K2 (Osman) | Issue: #17 | Tarih: 12 Aralık 2026 | Güncelleme: 18 Aralık 2026 (SVM çıktı)
"""

import importlib
from pathlib import Path

import yaml
from sklearn.base import ClassifierMixin

# Used when base.yaml has no paths.models_config entry.
DEFAULT_MODELS_CONFIG = "configs/shared/models.yaml"
# The project description asks for at least 10 classifiers; data version 2 uses 11 (SVM removed,
# ADR-003 change log 18 Dec 2026).
MIN_MODELS = 10
EXPECTED_MODELS = 11


def load_model_settings(cfg: dict) -> dict:
    """Read and check the model list.

    Parameters
    ----------
    cfg : dict
        Shared configuration; ``paths.models_config`` is used if present, otherwise
        ``configs/shared/models.yaml`` relative to the repository root.

    Returns
    -------
    dict
        ``{"models": [...], "reference": {...}}``; every entry has ``name``, ``class``, ``params``.

    Raises
    ------
    ValueError
        If the file does not list exactly ``EXPECTED_MODELS`` models, a name repeats, an entry is incomplete or a
        class is not a scikit-learn class.
    """
    path = Path(cfg.get("paths", {}).get("models_config", DEFAULT_MODELS_CONFIG))
    with open(path, encoding="utf-8") as fh:
        settings = yaml.safe_load(fh)

    models = settings.get("models") or []
    if len(models) != EXPECTED_MODELS:
        raise ValueError(f"{path} must list {EXPECTED_MODELS} models, found {len(models)}.")
    entries = list(models) + ([settings["reference"]] if settings.get("reference") else [])
    names = [entry.get("name") for entry in entries]
    if len(set(names)) != len(names):
        raise ValueError(f"Model names in {path} must be unique: {names}")
    for entry in entries:
        missing = {"name", "class"} - set(entry)
        if missing:
            raise ValueError(f"Model entry {entry} in {path} is missing {sorted(missing)}.")
        if not str(entry["class"]).startswith("sklearn."):
            raise ValueError(f"Model {entry['name']!r}: only scikit-learn classes are allowed.")
    return settings


def _make_model(entry: dict, seed: int) -> ClassifierMixin:
    """Create one unfitted model from a settings entry and give it the seed if it takes one."""
    module_name, class_name = entry["class"].rsplit(".", 1)
    model_class = getattr(importlib.import_module(module_name), class_name)
    params = dict(entry.get("params") or {})
    if "hidden_layer_sizes" in params:  # YAML has lists; MLPClassifier expects a tuple
        params["hidden_layer_sizes"] = tuple(params["hidden_layer_sizes"])
    model = model_class(**params)
    if "random_state" in model.get_params():
        model.set_params(random_state=seed)
    return model


def build_models(cfg: dict, include_reference: bool = True) -> dict[str, ClassifierMixin]:
    """Build the 11 classifiers (and the Dummy reference) as unfitted scikit-learn models.

    Parameters
    ----------
    cfg : dict
        Shared configuration (``seed``; optionally ``paths.models_config``).
    include_reference : bool, default True
        Add the Dummy reference after the 11 models.

    Returns
    -------
    dict
        ``{name: model}`` in the order of models.yaml; a new set of unfitted models on every call.
    """
    settings = load_model_settings(cfg)
    seed = int(cfg["seed"])
    models = {entry["name"]: _make_model(entry, seed) for entry in settings["models"]}
    if include_reference and settings.get("reference"):
        reference = settings["reference"]
        models[reference["name"]] = _make_model(reference, seed)
    return models
