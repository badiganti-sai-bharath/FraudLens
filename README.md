# IntelliGuard — Fraud Detection & Risk Intelligence

A runnable portfolio project demonstrating an end-to-end ML application:
- Synthetic transaction data generation (clearly labelled as simulated)
- Scikit-learn fraud classifier and anomaly detector
- FastAPI prediction API
- SQLite transaction history
- Streamlit dashboard
- Basic automated tests

> **Important:** This starter project uses simulated data. It is a portfolio/demo system, not a production banking fraud engine. Do not claim that it detects real-world fraud accurately until you train and validate it on an appropriate, legally usable real dataset.

## Architecture

`Streamlit dashboard → FastAPI → ML pipeline → SQLite`

The API trains a model on first startup if no saved model exists. The training script creates a reproducible synthetic dataset and saves the model and evaluation report.

## Requirements

- Windows 10/11
- Python 3.10–3.12 recommended
- VS Code + Python extension

## Run locally (Windows PowerShell)

Open this folder in VS Code, then open Terminal:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python backend\train_model.py
```

Terminal 1 — start API:

```powershell
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open API docs at `http://127.0.0.1:8000/docs`.

Terminal 2 — start dashboard:

```powershell
streamlit run frontend\app.py
```

The dashboard opens in your browser. Keep both terminals running.

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Project structure

```text
IntelliGuard/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── ml_engine.py
│   ├── train_model.py
│   └── database.py
├── frontend/
│   └── app.py
├── tests/
│   └── test_engine.py
├── data/
├── artifacts/              # created after training
├── requirements.txt
├── .gitignore
└── README.md
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API and model status |
| POST | `/predict` | Score one transaction and save it |
| GET | `/transactions` | Recent scored transactions |
| GET | `/metrics` | Model evaluation report |
| GET | `/feature-importance` | Model feature importance |

Example request:

```json
{
  "amount": 45000,
  "hour": 2,
  "distance_from_home_km": 850,
  "failed_attempts": 2,
  "account_age_days": 20,
  "txn_count_24h": 12,
  "is_new_device": 1,
  "is_international": 1
}
```

## How the model works

1. `train_model.py` creates simulated transactions with a reproducible random seed.
2. A Random Forest classifier learns patterns in the generated training set.
3. The data is split into train/test sets with stratification.
4. The report includes precision, recall, F1 and ROC-AUC.
5. Isolation Forest provides a separate anomaly signal.
6. `/predict` returns a probability, risk band, model label and human-readable risk indicators.

The label in the generated dataset is created from a simulated risk process. This is useful for demonstrating the workflow, but scores and metrics must not be presented as real-world performance.

## Using a real dataset later

A suitable next step is the public IEEE-CIS Fraud Detection dataset:
https://www.kaggle.com/competitions/ieee-fraud-detection

Before training on it, study class imbalance, missing values, leakage, categorical encoding, time-based validation, threshold selection, precision-recall curves and calibration. Do not randomly split time-dependent data if it would leak future information into training.

## Interview preparation checklist

Be ready to explain:
- Why accuracy is misleading for highly imbalanced fraud data.
- Precision vs recall and the cost of false positives/false negatives.
- Why a stratified split is used here, and why time-based validation is preferable for real transaction streams.
- What `predict_proba` means and why the decision threshold is configurable.
- Random Forest vs Isolation Forest.
- Why the synthetic dataset is only a demonstration.
- How the API validates input and stores results.
- How you would monitor data drift and model performance in production.

## Limitations and responsible use

- Simulated data only; not suitable for financial decisions.
- No authentication, authorization, rate limiting or secrets management.
- SQLite is used to keep local setup simple; production would normally use a managed database.
- No automatic blocking of payments. A high-risk score is only a review signal.
