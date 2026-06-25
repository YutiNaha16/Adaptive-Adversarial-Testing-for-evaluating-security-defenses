"""Tests for F02 configuration, seeding, and manifest."""
import random

import pytest
import yaml
from pydantic import ValidationError

from aatf.config import ExperimentConfig, build_manifest, write_manifest
from aatf.config.seeding import seed_everything


# --- ExperimentConfig validation -----------------------------------------
def test_config_loads_from_yaml(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump({"episodes": 100, "seed": 42}))
    cfg = ExperimentConfig.from_yaml(p)
    assert cfg.episodes == 100
    assert cfg.seed == 42


def test_config_rejects_unknown_field(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump({"episodes": 10, "seed": 1, "bogus": True}))
    with pytest.raises(ValidationError):
        ExperimentConfig.from_yaml(p)


def test_config_rejects_bad_type(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump({"episodes": "lots", "seed": 1}))
    with pytest.raises(ValidationError):
        ExperimentConfig.from_yaml(p)


def test_config_rejects_nonpositive_episodes(tmp_path):
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump({"episodes": 0, "seed": 1}))
    with pytest.raises(ValidationError):
        ExperimentConfig.from_yaml(p)


def test_cli_override_applied_and_snapshotted():
    cfg = ExperimentConfig(episodes=10, seed=1)
    resolved = cfg.apply_overrides(seed=999)
    assert resolved.seed == 999
    # snapshot reflects the override
    m = build_manifest(resolved)
    assert m.config_snapshot["seed"] == 999


# --- seed_everything determinism -----------------------------------------
def test_seed_everything_makes_python_random_deterministic():
    seed_everything(123)
    a = [random.random() for _ in range(5)]
    seed_everything(123)
    b = [random.random() for _ in range(5)]
    assert a == b


def test_seed_everything_numpy_deterministic():
    np = pytest.importorskip("numpy")
    seed_everything(7)
    a = np.random.rand(5).tolist()
    seed_everything(7)
    b = np.random.rand(5).tolist()
    assert a == b


# --- manifest writing -----------------------------------------------------
def test_write_manifest_creates_file(tmp_path):
    cfg = ExperimentConfig(episodes=5, seed=2)
    m = build_manifest(cfg)
    path = write_manifest(m, tmp_path / "run1")
    assert path.exists()
    assert path.name == "manifest.json"


# --- same-seed reproducibility (the headline F02 criterion) --------------
def _simulate_seeded_run(seed: int) -> list[float]:
    """Stand-in for a seeded experiment: produces the 'deterministic' stream."""
    seed_everything(seed)
    return [round(random.random(), 6) for _ in range(20)]


def test_two_same_seed_runs_produce_identical_stream():
    run_a = _simulate_seeded_run(2024)
    run_b = _simulate_seeded_run(2024)
    assert run_a == run_b


def test_different_seeds_diverge():
    assert _simulate_seeded_run(1) != _simulate_seeded_run(2)
