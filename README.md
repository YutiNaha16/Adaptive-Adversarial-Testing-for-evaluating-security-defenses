# AATF — Epic E0 (Foundation & Reproducibility)

This package implements **E0** of the Adaptive Adversarial Testing Framework:

- **F01** — project scaffold, pinned dependencies, test skeleton
- **F03** — core data contracts (Pydantic v2): `Action`, `DetectionResult`
  (discriminated union), `ContextVector`, `EpisodeRecord`, `RunManifest`
- **F02** — `ExperimentConfig` (YAML + validation), `seed_everything()`,
  run-manifest writer

> E0 is pure foundation: no Suricata, no Docker, no lab. It runs anywhere
> Python 3.11+ does.

## Layout

```
aatf/
├── pyproject.toml
├── requirements.in
├── config.example.yaml
├── Makefile
├── src/aatf/
│   ├── contracts/__init__.py   # F03
│   └── config/
│       ├── __init__.py         # F02 config + manifest
│       └── seeding.py          # F02 seeding
└── tests/
    ├── test_contracts.py
    └── test_config_seeding.py
```

## Setup & test — Windows (PowerShell / VS Code terminal)

> Put the project on a local path like `C:\dev\aatf` — NOT inside OneDrive
> (OneDrive sync breaks Python venvs).

```powershell
cd C:\dev\aatf

# 1. create + activate a virtual environment
python -m venv .venv
.venv\Scripts\activate

# 2. install (editable, with dev tools)
pip install -e ".[dev]"

# 3. run the tests
python -m pytest -v
```

Expected: **20 passed**.

## Setup & test — macOS / Linux

```bash
cd aatf
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -v
```

## What "done" means for E0

E0 is complete when `python -m pytest -v` is fully green. That verifies:

- contracts round-trip losslessly through JSONL
- the `DetectionResult` discriminated union selects the right member and rejects
  malformed shapes; anomaly score is bounded to [0, 1]
- schema-version mismatch raises explicitly
- the `EpisodeRecord` deterministic projection excludes wall-clock fields and
  detects real divergence
- config rejects unknown/mistyped/out-of-range fields
- `seed_everything` makes Python `random` and NumPy reproducible
- two same-seed runs produce an identical deterministic stream

## Next

Proceed to **E1** (Isolated Lab Environment) — F04 Docker lab, F05 Suricata +
ET Open, F06 isolation verification. Everything in E1+ imports the contracts
from `aatf.contracts`.
