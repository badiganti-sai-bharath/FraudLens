from pathlib import Path
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from backend.ml_engine import load_bundle, score_transaction, FEATURES
from backend.database import initialize_db, save_transaction, get_transactions

app = FastAPI(
    title="IntelliGuard Fraud Detection API",
    description="Portfolio demonstration API using a model trained on simulated transaction data.",
    version="1.0.0"
)
bundle = None

class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: float = Field(gt=0, le=10_000_000)
    hour: int = Field(ge=0, le=23)
    distance_from_home_km: float = Field(ge=0, le=100_000)
    failed_attempts: int = Field(ge=0, le=100)
    account_age_days: int = Field(ge=0, le=100_000)
    txn_count_24h: int = Field(ge=0, le=10_000)
    is_new_device: int = Field(ge=0, le=1)
    is_international: int = Field(ge=0, le=1)

@app.on_event("startup")
def startup():
    global bundle
    initialize_db()
    bundle = load_bundle()

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": bundle is not None, "features": FEATURES}

@app.post("/predict")
def predict(transaction: Transaction):
    if bundle is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
    payload = transaction.model_dump()
    result = score_transaction(payload, bundle)
    transaction_id = save_transaction(payload, result)
    return {"transaction_id": transaction_id, **result}

@app.get("/transactions")
def transactions(limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 1000")
    return get_transactions(limit)

@app.get("/metrics")
def metrics():
    path = Path("artifacts/metrics.json")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Metrics not found; train the model first")
    return json.loads(path.read_text(encoding="utf-8"))

@app.get("/feature-importance")
def feature_importance():
    if bundle is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
    model = bundle["classifier"]
    return sorted(
        [{"feature": name, "importance": round(float(value), 5)}
         for name, value in zip(FEATURES, model.feature_importances_)],
        key=lambda item: item["importance"], reverse=True
    )
