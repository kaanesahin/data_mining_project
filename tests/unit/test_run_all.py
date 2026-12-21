"""Tests for scripts/run_all.py (reproduction of the whole chain, K2)."""

import subprocess
from types import SimpleNamespace

import pandas as pd
import pytest

from scripts import run_all, run_baseline, run_rq1
from src.common.io import load_config
from src.evaluation.registry import REPRO_REGISTRY_ENV


def test_every_official_experiment_is_a_step_once():
    """Each experiment of experiments/registry.csv is reproduced exactly once."""
    cfg = load_config("configs/shared/base.yaml")
    official = set(pd.read_csv(cfg["paths"]["registry"])["exp_id"])
    ids = [step.exp_id for step in run_all.STEPS if step.exp_id]
    assert len(ids) == len(set(ids))
    assert set(ids) == official


def test_every_experiment_id_is_known_to_its_script():
    known = {
        "scripts.run_rq1": set(run_rq1.EXPERIMENTS),
        "scripts.run_baseline": set(run_baseline.EXPERIMENTS),
    }
    known["scripts.run_e1"] = {"EXP-E1-01"}
    for step in run_all.STEPS:
        if step.exp_id:
            assert step.exp_id in known[step.module], step


def test_inputs_come_before_the_steps_that_read_them():
    order = [step.exp_id or step.name for step in run_all.STEPS]
    before = [
        ("EXP-RQ1-SEL-01", "EXP-E1-01"),
        ("EXP-RQ1-SEL-01", "EXP-RQ1-CLU-01"),
        ("EXP-BASE-CLU-01", "EXP-RQ1-CLU-01"),
        ("EXP-BASE-CLU-01", "cluster description table"),
        ("EXP-RQ1-SEL-01", "EXP-RQ1-CLS-01"),
        ("EXP-BASE-CLS-01", "EXP-RQ1-CLS-01"),
        ("EXP-BASE-CLS-01", "EXP-BASE-CLS-02"),
        ("EXP-BASE-CLS-03", "figures"),
    ]
    for first, second in before:
        assert order.index(first) < order.index(second), (first, second)


def test_commands_match_the_manual_ones():
    step = run_all.select_steps("EXP-BASE-CLS-02")[0]
    assert step.command()[1:] == ["-m", "scripts.run_baseline", "--exp", "EXP-BASE-CLS-02"]
    assert run_all.select_steps("figures")[0].command()[1:] == ["-m", "scripts.make_figures"]
    assert len(run_all.select_steps(None)) == len(run_all.STEPS)
    with pytest.raises(ValueError, match="No step"):
        run_all.select_steps("EXP-NOPE")


def test_list_prints_the_steps(capsys):
    run_all.main(["--list"])
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == len(run_all.STEPS)
    assert "EXP-RQ1-SEL-01" in lines[2]


def test_run_uses_the_reproduction_registry_and_stops_on_failure(tmp_path, monkeypatch):
    calls = []

    def fake_run(command, env, check):
        calls.append((command, env[REPRO_REGISTRY_ENV]))
        return SimpleNamespace(returncode=1 if len(calls) == 2 else 0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    registry = tmp_path / "repro.csv"
    with pytest.raises(SystemExit, match="failed"):
        run_all.run(run_all.STEPS[:4], registry)
    assert len(calls) == 2  # the chain stopped at the failing step
    assert all(path == str(registry) for _, path in calls)
