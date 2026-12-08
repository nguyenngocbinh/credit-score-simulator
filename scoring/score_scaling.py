"""PD-to-score scaling with Good/Bad odds convention."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class ScoreScalingConfig:
    base_score: float = 600.0
    base_odds: float = 49.0
    pdo: float = 20.0
    min_pd: float = 1e-6
    max_pd: float = 1.0 - 1e-6

    def __post_init__(self) -> None:
        if not np.isfinite(self.base_score):
            raise ValueError("base_score must be finite")
        if not np.isfinite(self.base_odds) or self.base_odds <= 0:
            raise ValueError("base_odds must be finite and > 0")
        if not np.isfinite(self.pdo) or self.pdo <= 0:
            raise ValueError("pdo must be finite and > 0")
        if not (0 < self.min_pd < self.max_pd < 1):
            raise ValueError("Require 0 < min_pd < max_pd < 1")

    @property
    def factor(self) -> float:
        return self.pdo / np.log(2.0)

    @property
    def offset(self) -> float:
        return self.base_score - self.factor * np.log(self.base_odds)

    @property
    def reference_pd(self) -> float:
        return 1.0 / (1.0 + self.base_odds)


def score_from_pd(pd_values, config: ScoreScalingConfig = ScoreScalingConfig()):
    """Convert Bad/Default PD to score; higher PD always means lower score.

    Accepts scalar, list, NumPy array, or pandas Series. Inputs are probabilities
    in decimal form (e.g. 0.02 for 2%), not percentage points.
    Values are clipped to configured bounds for numerical stability.
    """
    values = np.asarray(pd_values, dtype=float)
    if np.any(~np.isfinite(values)):
        raise ValueError("PD values must be finite")
    if np.any((values < 0) | (values > 1)):
        raise ValueError("PD values must be between 0 and 1")
    clipped = np.clip(values, config.min_pd, config.max_pd)
    odds_good_bad = (1.0 - clipped) / clipped
    scores = config.offset + config.factor * np.log(odds_good_bad)
    if np.isscalar(pd_values):
        return float(scores)
    if isinstance(pd_values, pd.Series):
        return pd.Series(scores, index=pd_values.index, name="score")
    return scores


def pd_from_reference_odds(good_bad_odds: float) -> float:
    """Return PD implied by Good/Bad odds."""
    if not np.isfinite(good_bad_odds) or good_bad_odds <= 0:
        raise ValueError("good_bad_odds must be finite and > 0")
    return 1.0 / (1.0 + good_bad_odds)
