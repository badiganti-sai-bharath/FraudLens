from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sklearn.model_selection import train_test_split

FEATURES = [
    "amount", "hour", "distance_from_home_km", "failed_attempts",
    "account_age_days", "txn_count_24h", "is_new_device", "is_international"
]

def make_synthetic_data(n=30000, seed=42):
    """Create reproducible DEMONSTRATION data; not observations from real customers."""
    rng = np.random.default_rng(seed)
    amount = np.clip(rng.lognormal(mean=7.4, sigma=1.05, size=n), 10, 250000)
    hour = rng.integers(0, 24, n)
    distance = np.clip(rng.exponential(scale=45, size=n), 0, 2000)
    failed = np.clip(rng.poisson(0.25, n), 0, 8)
    age = np.clip(rng.gamma(shape=2.2, scale=180, size=n), 1, 4000)
    count = np.clip(rng.poisson(3, n), 0, 35)
    new_device = rng.binomial(1, 0.13, n)
    international = rng.binomial(1, 0.07, n)

    # Simulated risk mechanism with noise, used only to create a learnable demo target.
    score = (
        -5.0
        + 0.000018 * amount
        + 0.055 * distance
        + 0.55 * failed
        + 0.10 * count
        + 1.15 * new_device
        + 1.25 * international
        + 0.85 * ((hour <= 4) | (hour >= 23))
        + 0.9 * (age < 30)
    )
    probability = 1 / (1 + np.exp(-np.clip(score, -15, 15)))
    labels = rng.binomial(1, probability)
    frame = pd.DataFrame({
        "amount": amount.round(2), "hour": hour,
        "distance_from_home_km": distance.round(2),
        "failed_attempts": failed, "account_age_days": age.round(0).astype(int),
        "txn_count_24h": count, "is_new_device": new_device,
        "is_international": international, "is_fraud": labels
    })
    return frame

def train_and_save(artifact_dir="artifacts"):
    artifact_path = Path(artifact_dir)
    artifact_path.mkdir(parents=True, exist_ok=True)
    data = make_synthetic_data()
    X, y = data[FEATURES], data["is_fraud"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=250, max_depth=14, min_samples_leaf=3,
        class_weight="balanced_subsample", random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    try:
        auc = float(roc_auc_score(y_test, probabilities))
    except ValueError:
        auc = 0.0
    metrics = {
        "dataset": "synthetic_demo_data",
        "rows": int(len(data)),
        "fraud_rate_percent": round(float(y.mean() * 100), 3),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
        "roc_auc": round(auc, 4),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "note": "Metrics are from simulated data only; not evidence of real-world fraud performance."
    }
    anomaly = IsolationForest(contamination=0.05, random_state=42, n_estimators=150)
    anomaly.fit(X_train)
    joblib.dump({"classifier": model, "anomaly": anomaly, "features": FEATURES},
                artifact_path / "intelliguard_model.joblib")
    import json
    (artifact_path / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics

def load_bundle(artifact_dir="artifacts"):
    path = Path(artifact_dir) / "intelliguard_model.joblib"
    if not path.exists():
        train_and_save(artifact_dir)
    return joblib.load(path)

def score_transaction(payload, bundle):
    row = pd.DataFrame([{key: payload[key] for key in FEATURES}], columns=FEATURES)
    classifier = bundle["classifier"]
    probability = float(classifier.predict_proba(row)[0, 1])
    anomaly_value = int(bundle["anomaly"].predict(row)[0])  # -1 = unusual
    if probability >= 0.70:
        risk = "HIGH"
    elif probability >= 0.35:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    reasons = []
    if payload["amount"] >= 30000: reasons.append("Unusually high transaction amount")
    if payload["hour"] <= 4 or payload["hour"] >= 23: reasons.append("Transaction occurred at an unusual hour")
    if payload["distance_from_home_km"] >= 300: reasons.append("Transaction is far from the usual location")
    if payload["failed_attempts"] >= 2: reasons.append("Multiple failed attempts")
    if payload["account_age_days"] < 30: reasons.append("Recently created account")
    if payload["txn_count_24h"] >= 10: reasons.append("High transaction frequency")
    if payload["is_new_device"]: reasons.append("New device detected")
    if payload["is_international"]: reasons.append("International transaction")
    if not reasons: reasons.append("No major rule-based risk indicator detected")

    return {
        "fraud_probability": round(probability, 4),
        "risk_level": risk,
        "prediction": "REVIEW" if probability >= 0.5 else "LIKELY_LEGITIMATE",
        "anomaly_detected": anomaly_value == -1,
        "risk_indicators": reasons,
        "disclaimer": "Demo score from a model trained on simulated data. Not a real banking decision."
    }
