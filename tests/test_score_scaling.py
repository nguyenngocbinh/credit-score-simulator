import numpy as np
import pandas as pd
import pytest

from scoring.score_scaling import ScoreScalingConfig, score_from_pd


def test_reference_pd_maps_to_base_score():
    cfg = ScoreScalingConfig(base_score=600, base_odds=49, pdo=20)
    assert score_from_pd(cfg.reference_pd, cfg) == pytest.approx(600)


def test_higher_pd_means_lower_score():
    cfg = ScoreScalingConfig()
    scores = score_from_pd([0.01, 0.02, 0.05], cfg)
    assert scores[0] > scores[1] > scores[2]


def test_doubling_odds_increases_score_by_pdo():
    cfg = ScoreScalingConfig(base_score=600, base_odds=49, pdo=20)
    pd1 = 1 / (1 + 49)
    pd2 = 1 / (1 + 98)
    assert score_from_pd(pd2, cfg) - score_from_pd(pd1, cfg) == pytest.approx(20)


def test_changing_base_odds_shifts_scores_by_constant():
    pds = np.array([0.01, 0.02, 0.05])
    a = ScoreScalingConfig(base_score=600, base_odds=49, pdo=20)
    b = ScoreScalingConfig(base_score=600, base_odds=120, pdo=20)
    delta = score_from_pd(pds, b) - score_from_pd(pds, a)
    assert np.allclose(delta, delta[0])


def test_series_index_is_preserved():
    pds = pd.Series([0.01, 0.02], index=[10, 20])
    result = score_from_pd(pds)
    assert list(result.index) == [10, 20]


def test_invalid_pd_raises():
    with pytest.raises(ValueError):
        score_from_pd([0.02, 1.2])


def test_invalid_config_raises():
    with pytest.raises(ValueError):
        ScoreScalingConfig(base_odds=0)
