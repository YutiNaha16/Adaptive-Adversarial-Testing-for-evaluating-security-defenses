"""Configuration & run-manifest (Story F02).

- `ExperimentConfig`: one typed Pydantic v2 config, loaded from YAML,
  validated on load, rejecting unknown/mistyped fields (FR-001/FR-002).
- `write_manifest`: captures provenance next to run outputs (FR-005).
"""
from __future__ import annotations

import json
import subprocess
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from aatf.contracts import RunManifest


class ExperimentConfig(BaseModel):
    """All run tunables. `extra='forbid'` rejects unknown fields (FR-002)."""

    model_config = ConfigDict(extra="forbid")

    episodes: int = Field(gt=0)
    seed: int
    output_dir: str = "runs"
    detector_thresholds: dict[str, float] = Field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "ExperimentConfig":
        """Load and validate config from a YAML file."""
        data = yaml.safe_load(Path(path).read_text())
        if data is None:
            data = {}
        return cls.model_validate(data)

    def apply_overrides(self, **overrides: Any) -> "ExperimentConfig":
        """Return a new config with CLI overrides applied (FR-007).

        The resolved (post-override) config is what gets snapshotted, so the
        snapshot alone fully reproduces the run.
        """
        merged = {**self.model_dump(), **{k: v for k, v in overrides.items() if v is not None}}
        return ExperimentConfig.model_validate(merged)


def _git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return None


def _dep_versions(packages: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for pkg in packages:
        try:
            result[pkg] = version(pkg)
        except PackageNotFoundError:
            result[pkg] = "not-installed"
    return result


def build_manifest(
    config: ExperimentConfig,
    *,
    suricata_version: str | None = None,
    etopen_version: str | None = None,
    etopen_hash: str | None = None,
    tracked_packages: list[str] | None = None,
) -> RunManifest:
    """Assemble a RunManifest from the resolved config + environment."""
    return RunManifest(
        seed=config.seed,
        git_commit=_git_commit(),
        suricata_version=suricata_version,
        etopen_version=etopen_version,
        etopen_hash=etopen_hash,
        dependency_versions=_dep_versions(tracked_packages or ["pydantic", "pyyaml"]),
        config_snapshot=config.model_dump(),
    )


def write_manifest(manifest: RunManifest, output_dir: str | Path) -> Path:
    """Write the manifest as manifest.json next to run outputs."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "manifest.json"
    path.write_text(json.dumps(manifest.model_dump(), indent=2, sort_keys=True))
    return path


__all__ = ["ExperimentConfig", "build_manifest", "write_manifest"]
