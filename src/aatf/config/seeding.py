"""Seed management (Story F02).

`seed_everything(seed)` is the ONLY place randomness is initialised
(FR-004). It propagates to Python `random`, NumPy, and (when available)
PyTorch for Phase 2.
"""
from __future__ import annotations

import random


def seed_everything(seed: int) -> int:
    """Seed all randomness sources. The single randomness entry point.

    Returns the seed for convenience/logging.
    """
    random.seed(seed)

    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:  # numpy optional at this layer
        pass

    try:
        import torch  # Phase 2

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass

    return seed


__all__ = ["seed_everything"]
