"""Distribution and score-band diagnostics."""

from __future__ import annotations
import numpy as np
import pandas as pd


def score_summary(scores: pd.Series) -> pd.Series:
    s = pd.Series(scores, dtype=float).dropna()
    if s.empty:
        raise ValueError("No valid scores to summarize")
    q = s.quantile([0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99])
    return pd.Series({
        "count": int(s.size), "mean": s.mean(), "std": s.std(ddof=1),
        "min": s.min(), "p01": q.loc[0.01], "p05": q.loc[0.05],
        "p25": q.loc[0.25], "median": q.loc[0.50], "p75": q.loc[0.75],
        "p95": q.loc[0.95], "p99": q.loc[0.99], "max": s.max(),
    })


def score_band_summary(
    data: pd.DataFrame,
    score_col: str = "score",
    bad_col: str | None = None,
    edges: list[float] | None = None,
) -> pd.DataFrame:
    """Summarize population by configurable score bands.

    Bands are left-closed/right-open except the final interval. Defaults are
    broad display bands; they are not policy cut-offs.
    """
    if edges is None:
        edges = [-np.inf, 400, 500, 550, 600, 650, 700, 750, 800, np.inf]
    if len(edges) < 2 or any(a >= b for a, b in zip(edges, edges[1:])):
        raise ValueError("edges must be strictly increasing")
    frame = data.copy()
    frame["score_band"] = pd.cut(frame[score_col], bins=edges, right=False, include_lowest=True)
    grouped = frame.groupby("score_band", observed=False)
    out = grouped.agg(account_count=(score_col, "count"), min_score=(score_col, "min"), max_score=(score_col, "max"))
    out["population_pct"] = out["account_count"] / max(len(frame), 1) * 100
    if bad_col and bad_col in frame.columns:
        out["bad_count"] = grouped[bad_col].sum()
        out["bad_rate_pct"] = grouped[bad_col].mean() * 100
    return out.reset_index()
