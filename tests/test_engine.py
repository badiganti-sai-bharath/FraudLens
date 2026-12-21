from backend.ml_engine import FEATURES, make_synthetic_data, train_and_save, load_bundle, score_transaction

def test_synthetic_data_schema():
    data = make_synthetic_data(n=500)
    assert all(feature in data.columns for feature in FEATURES)
    assert "is_fraud" in data.columns
    assert set(data["is_fraud"].unique()).issubset({0, 1})

def test_training_and_prediction(tmp_path):
    train_and_save(tmp_path)
    bundle = load_bundle(tmp_path)
    sample = {
        "amount": 45000, "hour": 2, "distance_from_home_km": 850,
        "failed_attempts": 2, "account_age_days": 20, "txn_count_24h": 12,
        "is_new_device": 1, "is_international": 1
    }
    result = score_transaction(sample, bundle)
    assert 0 <= result["fraud_probability"] <= 1
    assert result["risk_level"] in {"LOW", "MEDIUM", "HIGH"}
