import os
import subprocess
import sys
import time
from pathlib import Path

import requests
import pandas as pd
import streamlit as st

API = "http://127.0.0.1:8000"
st.set_page_config(page_title="IntelliGuard | Risk Intelligence", page_icon="🛡️", layout="wide")

# Keep the API private on single-service hosts.
@st.cache_resource
def start_api():
    child = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app",
         "--host", "127.0.0.1", "--port", "8000"],
        cwd=Path(__file__).resolve().parents[1],
    )
    for _ in range(300):
        if child.poll() is not None:
            raise RuntimeError("API startup failed")
        try:
            if requests.get(f"{API}/health", timeout=1).ok:
                return child
        except requests.RequestException:
            pass
        time.sleep(0.5)
    child.terminate()
    raise RuntimeError("Model startup timed out")


if os.getenv("RENDER") or os.getenv("EMBED_API"):
    st.info("Use fictional data only. Demo transactions are visible to all visitors.")
    start_api()

st.title("🛡️ IntelliGuard")
st.caption("AI-assisted transaction risk intelligence · Portfolio demonstration")

try:
    health = requests.get(f"{API}/health", timeout=3)
    health.raise_for_status()
except requests.RequestException:
    st.error("Backend API is not running. Start it in a second terminal with: uvicorn backend.main:app --reload")
    st.stop()

st.warning("Demo environment: the model is trained on simulated data. Scores are not suitable for real financial decisions.")

tab1, tab2, tab3 = st.tabs(["🔎 Analyze transaction", "📊 Risk dashboard", "🧠 Model insights"])

with tab1:
    st.subheader("Transaction risk assessment")
    with st.form("transaction_form"):
        c1, c2, c3 = st.columns(3)
        amount = c1.number_input("Transaction amount (₹)", min_value=1.0, value=45000.0, step=500.0)
        hour = c2.slider("Transaction hour", 0, 23, 2)
        distance = c3.number_input("Distance from home (km)", min_value=0.0, value=850.0, step=10.0)
        failed = c1.number_input("Failed attempts", min_value=0, max_value=100, value=2)
        age = c2.number_input("Account age (days)", min_value=0, max_value=100000, value=20)
        count = c3.number_input("Transactions in last 24 hours", min_value=0, max_value=10000, value=12)
        new_device = c1.selectbox("New device?", [("No", 0), ("Yes", 1)], format_func=lambda x: x[0])[1]
        international = c2.selectbox("International transaction?", [("No", 0), ("Yes", 1)], format_func=lambda x: x[0])[1]
        submitted = st.form_submit_button("Analyze transaction", type="primary")

    if submitted:
        payload = {
            "amount": amount, "hour": hour, "distance_from_home_km": distance,
            "failed_attempts": failed, "account_age_days": age, "txn_count_24h": count,
            "is_new_device": new_device, "is_international": international
        }
        try:
            response = requests.post(f"{API}/predict", json=payload, timeout=15)
            response.raise_for_status()
            result = response.json()
            st.divider()
            a, b, c = st.columns(3)
            a.metric("Fraud probability", f"{result['fraud_probability']:.1%}")
            b.metric("Risk level", result["risk_level"])
            c.metric("Anomaly signal", "Detected" if result["anomaly_detected"] else "Not detected")
            if result["risk_level"] == "HIGH":
                st.error(f"Review recommended · {result['prediction']}")
            elif result["risk_level"] == "MEDIUM":
                st.warning(f"Additional review suggested · {result['prediction']}")
            else:
                st.success(f"Low model risk · {result['prediction']}")
            st.markdown("**Risk indicators**")
            for reason in result["risk_indicators"]:
                st.write(f"- {reason}")
            st.caption(f"Saved as transaction #{result['transaction_id']}. {result['disclaimer']}")
        except requests.RequestException as exc:
            st.error(f"Prediction request failed: {exc}")

with tab2:
    st.subheader("Transaction monitoring")
    try:
        rows = requests.get(f"{API}/transactions?limit=500", timeout=5).json()
        if rows:
            df = pd.DataFrame(rows)
            total = len(df)
            flagged = int((df["prediction"] == "REVIEW").sum())
            high = int((df["risk_level"] == "HIGH").sum())
            x, y, z = st.columns(3)
            x.metric("Analyzed transactions", total)
            y.metric("Flagged for review", flagged)
            z.metric("High-risk", high)
            st.dataframe(df[["id", "created_at", "amount", "fraud_probability", "risk_level", "prediction", "anomaly_detected"]], use_container_width=True)
            st.bar_chart(df["risk_level"].value_counts())
        else:
            st.info("No transactions yet. Analyze a transaction in the first tab.")
    except Exception as exc:
        st.error(f"Could not load transactions: {exc}")

with tab3:
    st.subheader("Model evaluation (synthetic holdout data)")
    try:
        metrics = requests.get(f"{API}/metrics", timeout=5).json()
        st.info(metrics.get("note", ""))
        cols = st.columns(4)
        for col, key in zip(cols, ["precision", "recall", "f1", "roc_auc"]):
            col.metric(key.replace("_", " ").title(), f"{metrics[key]:.3f}")
        st.write("Fraud rate in generated dataset:", f"{metrics['fraud_rate_percent']}%")
        st.write("Confusion matrix (rows = actual, columns = predicted):")
        st.dataframe(pd.DataFrame(metrics["confusion_matrix"],
                                  index=["Actual legitimate", "Actual fraud"],
                                  columns=["Predicted legitimate", "Predicted fraud"]))
        importance = requests.get(f"{API}/feature-importance", timeout=5).json()
        st.write("Feature importance (Random Forest):")
        imp_df = pd.DataFrame(importance)
        st.bar_chart(imp_df.set_index("feature"))
    except Exception as exc:
        st.error(f"Could not load model insights: {exc}")
