# Credit Score Simulator

Interactive simulator for converting Probability of Default (PD) into credit scores using logistic-scorecard scaling.

## Features

- Interactive Base Score, Base Odds (Good/Bad), and PDO controls.
- PD distribution histogram and score distribution histogram.
- Score summary: mean, median, minimum, maximum, and percentiles.
- Score-band population and bad-rate analysis (when default labels are provided).
- Upload real PD data from CSV or generate reproducible synthetic data.
- Compare score distributions under alternative scaling configurations.
- Export scored records and score-band summaries.

## Methodology

The simulator uses Good-to-Bad odds:

\[
Odds = \frac{1-PD}{PD}
\]

\[
Factor = \frac{PDO}{\ln(2)}
\]

\[
Offset = BaseScore - Factor \times \ln(BaseOdds)
\]

\[
Score = Offset + Factor \times \ln(Odds)
\]

Equivalently:

\[
Score = BaseScore + \frac{PDO}{\ln(2)}
\ln\left(\frac{(1-PD)/PD}{BaseOdds}\right)
\]

The Base Odds parameter defines the reference PD corresponding to Base Score:

\[
ReferencePD = \frac{1}{1+BaseOdds}
\]

Changing Base Odds while holding PDO constant shifts all scores by a constant. It does not change the ranking or separation between observations. Changing PDO changes the scale spread.

> Important: Base Odds is a score-scale anchor, not necessarily the observed portfolio odds. The chosen anchor should be documented and must not be confused with PD calibration.

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows
.venv\\Scripts\\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## CSV input

Upload a CSV containing a PD column. Optionally include a binary default/bad column (1 = Bad/Default, 0 = Good/Non-default).

Example:

```csv
customer_id,pd,bad
C001,0.012,0
C002,0.043,1
C003,0.008,0
```

In the app, select the PD column and optionally the target column. PD may be supplied as decimals (0.02) or percentages (2.0); select the corresponding input format.

## Synthetic data

The default demo dataset is synthetic and reproducible. It is intended to demonstrate score scaling only; it is not evidence of model performance or a real portfolio distribution.

## Tests

```bash
pytest
```

## Project structure

```text
app.py
scoring/
  score_scaling.py
  diagnostics.py
tests/
  test_score_scaling.py
requirements.txt
```

## Limitations

- This is a score-scaling and distribution analysis tool, not a PD model-training or calibration engine.
- The app does not infer whether class 1 is Bad; the user must confirm target semantics.
- Score bands are configurable display bands and do not constitute approved underwriting cut-offs.
