"""AATF core data contracts (Story F03).

Pydantic v2 models that every component exchanges. These contracts MUST NOT
depend on Suricata or any concrete detector (Principle III).

Key decisions (from /sp.clarify):
- Pydantic v2 for all contracts.
- DetectionResult is a discriminated union on `kind`:
  SignatureDetection | AnomalyDetection | NoDetection.
- Schema versioning via an embedded `schema_version` field; mismatch raises.
- EpisodeRecord separates a deterministic projection (compared for equality
  across same-seed runs) from observational fields (wall-clock timestamps).
"""
from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, field_validator

SCHEMA_VERSION = "1.0.0"


class SchemaVersionError(ValueError):
    """Raised when a serialised record's schema_version does not match."""


# --------------------------------------------------------------------------
# Action
# --------------------------------------------------------------------------
class Action(BaseModel):
    """An abstract, defanged attacker technique reference plus its parameters."""

    name: str
    category: str  # e.g. "scan", "brute", "web", "ssh", "dns", "exfil"
    stage: str  # attack-graph stage this action belongs to
    params: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------
# DetectionResult — discriminated union on `kind`
# --------------------------------------------------------------------------
class SignatureDetection(BaseModel):
    """Binary alert from a signature detector, with responsible rule id(s)."""

    kind: Literal["signature"] = "signature"
    alerted: bool
    sids: list[int] = Field(default_factory=list)  # responsible Suricata SIDs


class AnomalyDetection(BaseModel):
    """Continuous anomaly score in [0, 1] from a learned detector."""

    kind: Literal["anomaly"] = "anomaly"
    score: float = Field(ge=0.0, le=1.0)


class NoDetection(BaseModel):
    """Observed but nothing fired, or the detector was unavailable / errored."""

    kind: Literal["none"] = "none"
    reason: str | None = None


DetectionResult = Annotated[
    Union[SignatureDetection, AnomalyDetection, NoDetection],
    Field(discriminator="kind"),
]


# --------------------------------------------------------------------------
# ContextVector
# --------------------------------------------------------------------------
class ContextVector(BaseModel):
    """Numeric observation the attacker sees before choosing an action."""

    features: dict[str, float] = Field(default_factory=dict)

    def as_ordered_values(self) -> list[float]:
        """Deterministic ordering of feature values (sorted by key)."""
        return [self.features[k] for k in sorted(self.features)]


# --------------------------------------------------------------------------
# EpisodeRecord — with deterministic projection (FR-006)
# --------------------------------------------------------------------------
# Fields that are observational (excluded from same-seed equality):
_OBSERVATIONAL_FIELDS = {"wall_clock_ts", "host_meta"}


class EpisodeRecord(BaseModel):
    """One step record. JSONL-serialisable, round-trips losslessly.

    The *deterministic projection* (everything except `_OBSERVATIONAL_FIELDS`)
    is what two same-seed runs must compare byte-for-byte equal.
    """

    schema_version: str = SCHEMA_VERSION

    # --- deterministic set (seeded; compared for equality) ---
    episode: int
    step: int
    context: ContextVector
    action: Action
    detection: DetectionResult
    reward: float
    state: dict[str, Any] = Field(default_factory=dict)
    seeded_timing: float = 0.0  # seeded jitter VALUE, not wall-clock

    # --- observational set (excluded from equality) ---
    wall_clock_ts: float | None = None
    host_meta: dict[str, Any] = Field(default_factory=dict)

    def deterministic_projection(self) -> dict[str, Any]:
        """Return the dict used for same-seed equality (observational excluded)."""
        full = self.model_dump(mode="json")
        for f in _OBSERVATIONAL_FIELDS:
            full.pop(f, None)
        return full

    def to_jsonl(self) -> str:
        """Serialise to a single JSONL line."""
        return self.model_dump_json()

    @classmethod
    def from_jsonl(cls, line: str) -> "EpisodeRecord":
        """Deserialise from a JSONL line; raise on schema_version mismatch."""
        import json

        raw = json.loads(line)
        ver = raw.get("schema_version")
        if ver != SCHEMA_VERSION:
            raise SchemaVersionError(
                f"EpisodeRecord schema_version {ver!r} != expected {SCHEMA_VERSION!r}"
            )
        return cls.model_validate(raw)


# --------------------------------------------------------------------------
# RunManifest (provenance; mirrors F02)
# --------------------------------------------------------------------------
class RunManifest(BaseModel):
    """Provenance record written per run."""

    schema_version: str = SCHEMA_VERSION
    seed: int
    git_commit: str | None = None
    suricata_version: str | None = None
    etopen_version: str | None = None
    etopen_hash: str | None = None  # authoritative ruleset identifier
    dependency_versions: dict[str, str] = Field(default_factory=dict)
    config_snapshot: dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "SCHEMA_VERSION",
    "SchemaVersionError",
    "Action",
    "SignatureDetection",
    "AnomalyDetection",
    "NoDetection",
    "DetectionResult",
    "ContextVector",
    "EpisodeRecord",
    "RunManifest",
]
