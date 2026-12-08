# Credit Score Simulator — GitHub Pages edition

This static browser edition runs without a Python server. It preserves the score-scaling logic from the Streamlit app and is deployed using GitHub Actions.

## Features

- Interactive Base Score, Base Odds (Good / Bad), and PDO sliders.
- PD and score distributions.
- Score summary statistics and configurable score bands.
- Observed bad rate by band when a binary target is supplied.
- CSV upload, scored-record preview, and CSV exports.
- Scenario comparison for alternative Base Odds and PDO settings.

## Run locally

Open `index.html` in a modern browser. For local development, a simple static server is recommended:

```bash
python -m http.server 8000 --directory web
```

Then visit `http://localhost:8000`.

## CSV contract

The CSV must contain a PD column. Select its name in the interface and specify whether values are decimals (0.02 = 2%) or percentage points (2 = 2%). An optional bad/default column must contain only 0 and 1, where 1 means Bad/Default.

## Methodology

```
Good/Bad Odds = (1 - PD) / PD
Factor        = PDO / ln(2)
Score         = Base Score + Factor * ln((Good/Bad Odds) / Base Odds)
Reference PD  = 1 / (1 + Base Odds)
```

PD is clipped to [0.000001, 0.999999] for numerical stability. This is a score-scaling and portfolio visualization tool, not a PD calibration or model-training engine. Score bands are analytical bins, not approved lending cut-offs.

## Privacy

CSV parsing and calculations happen in the user's browser. The file contents are not uploaded by this application. Do not use this public website to process confidential or customer-identifiable bank data unless your organization's policies explicitly permit it.

Changes to files in `web/` on the `main` branch trigger the GitHub Pages deployment workflow automatically.
