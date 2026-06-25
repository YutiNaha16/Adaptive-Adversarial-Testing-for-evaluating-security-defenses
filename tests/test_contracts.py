"""Tests for F03 core data contracts."""
import json

import pytest
from pydantic import ValidationError

from aatf.contracts import (
    SCHEMA_VERSION,
    Action,
    AnomalyDetection,
    ContextVector,
    EpisodeRecord,
    NoDetection,
    RunManifest,
    SchemaVersionError,
    SignatureDetection,
)


def _make_record(**overrides):
    base = dict(
        episode=1,
        step=0,
        context=ContextVector(features={"alerts": 1.0, "progress": 0.5}),
        action=Action(name="ssh_probe", category="ssh", stage="recon"),
        detection=SignatureDetection(alerted=True, sids=[2001219]),
        reward=-1.0,
        state={"stage": "recon"},
        seeded_timing=0.123,
    )
    base.update(overrides)
    return EpisodeRecord(**base)


# --- DetectionResult discriminated union ---------------------------------
def test_signature_detection_roundtrips():
    rec = _make_record()
    assert isinstance(rec.detection, SignatureDetection)
    assert rec.detection.kind == "signature"


def test_anomaly_score_in_range_accepted():
    d = AnomalyDetection(score=0.0)
    assert d.score == 0.0
    d2 = AnomalyDetection(score=1.0)
    assert d2.score == 1.0


def test_anomaly_score_out_of_range_rejected():
    with pytest.raises(ValidationError):
        AnomalyDetection(score=1.5)
    with pytest.raises(ValidationError):
        AnomalyDetection(score=-0.1)


def test_discriminated_union_selects_correct_member():
    rec = _make_record(detection=AnomalyDetection(score=0.42))
    line = rec.to_jsonl()
    back = EpisodeRecord.from_jsonl(line)
    assert isinstance(back.detection, AnomalyDetection)
    assert back.detection.score == 0.42


def test_no_detection_member():
    rec = _make_record(detection=NoDetection(reason="detector_timeout"))
    back = EpisodeRecord.from_jsonl(rec.to_jsonl())
    assert isinstance(back.detection, NoDetection)
    assert back.detection.reason == "detector_timeout"


# --- JSONL lossless round-trip -------------------------------------------
def test_episode_record_roundtrips_losslessly():
    rec = _make_record()
    back = EpisodeRecord.from_jsonl(rec.to_jsonl())
    assert back == rec


# --- schema versioning ----------------------------------------------------
def test_schema_version_mismatch_raises():
    rec = _make_record()
    raw = json.loads(rec.to_jsonl())
    raw["schema_version"] = "0.0.1"
    with pytest.raises(SchemaVersionError):
        EpisodeRecord.from_jsonl(json.dumps(raw))


# --- deterministic projection (FR-006) -----------------------------------
def test_deterministic_projection_excludes_observational_fields():
    r1 = _make_record(wall_clock_ts=1000.0, host_meta={"host": "a"})
    r2 = _make_record(wall_clock_ts=2000.0, host_meta={"host": "b"})
    # Same seeded behaviour, different observational fields -> equal projection
    assert r1.deterministic_projection() == r2.deterministic_projection()
    # but the full records differ
    assert r1 != r2


def test_deterministic_projection_detects_real_divergence():
    r1 = _make_record(reward=-1.0)
    r2 = _make_record(reward=1.0)
    assert r1.deterministic_projection() != r2.deterministic_projection()


# --- RunManifest ----------------------------------------------------------
def test_run_manifest_has_schema_version():
    m = RunManifest(seed=7)
    assert m.schema_version == SCHEMA_VERSION
    assert m.seed == 7
