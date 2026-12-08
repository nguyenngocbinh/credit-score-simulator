from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from scoring.score_scaling import ScoreScalingConfig, score_from_pd
from scoring.diagnostics import score_summary, score_band_summary

st.set_page_config(page_title="Credit Score Simulator", page_icon="📊", layout="wide")
st.title("Credit Score Scaling Simulator")
st.caption("Explore how Base Score, Base Odds and PDO affect PD-to-score conversion and portfolio score distribution.")


def make_demo(n: int = 10_000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # Illustrative skewed PD population with a low portfolio average.
    components = rng.choice([0, 1, 2], size=n, p=[0.70, 0.25, 0.05])
    pd_values = np.empty(n)
    pd_values[components == 0] = rng.beta(2.0, 90.0, (components == 0).sum())
    pd_values[components == 1] = rng.beta(2.0, 35.0, (components == 1).sum())
    pd_values[components == 2] = rng.beta(2.2, 15.0, (components == 2).sum())
    pd_values = np.clip(pd_values, 0.0001, 0.35)
    return pd.DataFrame({"customer_id": [f"C{i:06d}" for i in range(1, n + 1)], "pd": pd_values})


with st.sidebar:
    st.header("1. Portfolio data")
    uploaded = st.file_uploader("Upload CSV (optional)", type=["csv"])
    if uploaded is not None:
        raw = pd.read_csv(uploaded)
        if raw.empty:
            st.error("Uploaded CSV is empty.")
            st.stop()
        st.success(f"Loaded {len(raw):,} rows")
        pd_col = st.selectbox("PD column", raw.columns.tolist(), index=raw.columns.tolist().index("pd") if "pd" in raw.columns else 0)
        pd_format = st.radio("PD input format", ["Decimal (0.02 = 2%)", "Percent (2 = 2%)"])
        bad_options = ["— None —"] + raw.columns.tolist()
        bad_col_choice = st.selectbox("Bad/Default label column (optional)", bad_options)
        data = raw.copy()
        data["pd_input"] = pd.to_numeric(data[pd_col], errors="coerce")
        if pd_format.startswith("Percent"):
            data["pd"] = data["pd_input"] / 100.0
        else:
            data["pd"] = data["pd_input"]
        bad_col = None if bad_col_choice == "— None —" else bad_col_choice
        if bad_col:
            data[bad_col] = pd.to_numeric(data[bad_col], errors="coerce")
            if not data[bad_col].dropna().isin([0, 1]).all():
                st.error("Bad/default label must contain only 0 and 1 (1 = Bad).")
                st.stop()
    else:
        n = st.select_slider("Synthetic portfolio size", options=[1000, 2500, 5000, 10000, 25000, 50000], value=10000)
        data = make_demo(n)
        bad_col = None
        st.info("Using reproducible synthetic PD data. Upload a CSV to analyze real model output.")

    if data["pd"].isna().any() or ((data["pd"] < 0) | (data["pd"] > 1)).any():
        st.error("PD column contains missing values or values outside [0, 1]. Check the selected column and format.")
        st.stop()
    if bad_col and data[bad_col].isna().any():
        st.error("Bad/default label column contains missing values. Clean the labels or choose another column.")
        st.stop()

    st.header("2. Score scale parameters")
    base_score = st.slider("Base Score", min_value=300, max_value=1000, value=600, step=5)
    base_odds = st.slider("Base Odds (Good / Bad)", min_value=5, max_value=200, value=49, step=1)
    pdo = st.slider("PDO", min_value=5, max_value=100, value=20, step=1)
    precision = st.selectbox("Displayed score decimals", [0, 1, 2], index=0)
    st.caption("Reference PD = 1 / (1 + Base Odds)")
    st.header("3. Score band boundaries")
    band_edges_text = st.text_input("Band edges (comma-separated)", "400,500,550,600,650,700,750,800")
    try:
        inner_edges = [float(x.strip()) for x in band_edges_text.split(",") if x.strip()]
        if inner_edges != sorted(set(inner_edges)):
            raise ValueError("Band boundaries must be unique and ascending.")
    except ValueError as exc:
        st.error(f"Invalid score band boundaries: {exc}")
        st.stop()

config = ScoreScalingConfig(base_score=base_score, base_odds=float(base_odds), pdo=float(pdo))
data = data.copy()
data["score"] = score_from_pd(data["pd"], config)

st.subheader("Current scaling configuration")
metric_cols = st.columns(5)
metrics = [
    ("Base Score", f"{base_score:.0f}"),
    ("Base Odds", f"{base_odds}:1"),
    ("PDO", f"{pdo:.0f}"),
    ("Reference PD", f"{config.reference_pd:.3%}"),
    ("Factor", f"{config.factor:.3f}"),
]
for col, (label, value) in zip(metric_cols, metrics):
    col.metric(label, value)

summary = score_summary(data["score"])
summary_cols = st.columns(6)
for col, label, key in zip(summary_cols, ["Mean", "Median", "Std. dev.", "P05", "P95", "Range"], ["mean", "median", "std", "p05", "p95", "max"]):
    value = f"{summary[key]:,.{precision}f}" if key != "max" else f"{summary['min']:,.{precision}f} – {summary['max']:,.{precision}f}"
    col.metric(label, value)

left, right = st.columns(2)
with left:
    st.subheader("PD distribution")
    fig_pd = px.histogram(data, x="pd", nbins=40, labels={"pd": "Probability of Default", "count": "Accounts"}, title="Portfolio PD distribution")
    fig_pd.update_layout(yaxis_title="Number of accounts", xaxis_tickformat=".1%")
    st.plotly_chart(fig_pd, use_container_width=True)
with right:
    st.subheader("Score distribution")
    fig_score = px.histogram(data, x="score", nbins=40, labels={"score": "Credit Score", "count": "Accounts"}, title="Portfolio score distribution")
    fig_score.update_layout(yaxis_title="Number of accounts", xaxis_title="Credit Score")
    st.plotly_chart(fig_score, use_container_width=True)

st.subheader("Score band distribution")
band_edges = [-np.inf, *inner_edges, np.inf]
bands = score_band_summary(data, bad_col=bad_col, edges=band_edges)
show_bands = bands.copy()
show_bands["population_pct"] = show_bands["population_pct"].round(2)
if "bad_rate_pct" in show_bands:
    show_bands["bad_rate_pct"] = show_bands["bad_rate_pct"].round(2)
st.dataframe(show_bands, use_container_width=True, hide_index=True)

if bad_col:
    st.subheader("Observed bad rate by score band")
    valid = bands.dropna(subset=["bad_rate_pct"])
    fig_bad = px.bar(valid, x="score_band", y="bad_rate_pct", labels={"score_band": "Score band", "bad_rate_pct": "Bad rate (%)"})
    st.plotly_chart(fig_bad, use_container_width=True)

st.subheader("Compare alternative Base Odds / PDO settings")
compare = pd.DataFrame([
    {"Scenario": "Current", "Base Odds": float(base_odds), "PDO": float(pdo)},
    {"Scenario": "Odds 49 / PDO 20", "Base Odds": 49.0, "PDO": 20.0},
    {"Scenario": "Odds 32.33 / PDO 20", "Base Odds": 32.33, "PDO": 20.0},
    {"Scenario": "Odds 120 / PDO 20", "Base Odds": 120.0, "PDO": 20.0},
    {"Scenario": "Odds 49 / PDO 30", "Base Odds": 49.0, "PDO": 30.0},
])
fig_compare = px.histogram(title="Score distributions under alternative scaling settings", barmode="overlay")
for _, row in compare.iterrows():
    c = ScoreScalingConfig(base_score=float(base_score), base_odds=row["Base Odds"], pdo=row["PDO"])
    compare_scores = score_from_pd(data["pd"], c)
    fig_compare.add_histogram(x=compare_scores, name=row["Scenario"], opacity=0.45, nbinsx=40)
fig_compare.update_layout(xaxis_title="Credit Score", yaxis_title="Number of accounts")
st.plotly_chart(fig_compare, use_container_width=True)
st.dataframe(compare, use_container_width=True, hide_index=True)

st.subheader("Scored account data")
st.dataframe(data.head(100), use_container_width=True, hide_index=True)
csv = data.to_csv(index=False).encode("utf-8-sig")
st.download_button("Download scored portfolio CSV", csv, file_name="scored_portfolio.csv", mime="text/csv")
band_csv = bands.to_csv(index=False).encode("utf-8-sig")
st.download_button("Download score band summary CSV", band_csv, file_name="score_band_summary.csv", mime="text/csv")

with st.expander("Methodology and interpretation"):
    st.latex(r"Odds_{Good/Bad} = \\frac{1-PD}{PD}")
    st.latex(r"Factor = \\frac{PDO}{\\ln(2)}")
    st.latex(r"Score = BaseScore + Factor \\times \\ln\\left(\\frac{Odds}{BaseOdds}\\right)")
    st.markdown(
        "- **Base Odds** anchors the reference PD at Base Score. Changing it shifts all scores when PDO is fixed.\n"
        "- **PDO** controls score distance for a doubling of Good/Bad odds. Increasing PDO widens the score distribution.\n"
        "- **Base Score** shifts the score distribution without changing spread or ranking.\n"
        "- The model PDs are not recalibrated by this transformation.\n"
        "- Score bands shown here are analytical bins, not approved lending cut-offs."
    )
