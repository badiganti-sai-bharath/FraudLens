import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import json

DB_PATH = Path("data/intelliguard.db")

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                amount REAL NOT NULL,
                hour INTEGER NOT NULL,
                distance_from_home_km REAL NOT NULL,
                failed_attempts INTEGER NOT NULL,
                account_age_days INTEGER NOT NULL,
                txn_count_24h INTEGER NOT NULL,
                is_new_device INTEGER NOT NULL,
                is_international INTEGER NOT NULL,
                fraud_probability REAL NOT NULL,
                risk_level TEXT NOT NULL,
                prediction TEXT NOT NULL,
                anomaly_detected INTEGER NOT NULL,
                risk_indicators TEXT NOT NULL
            )
        """)

def save_transaction(payload, result):
    with connect() as conn:
        cur = conn.execute("""
            INSERT INTO transactions (
                created_at, amount, hour, distance_from_home_km, failed_attempts,
                account_age_days, txn_count_24h, is_new_device, is_international,
                fraud_probability, risk_level, prediction, anomaly_detected, risk_indicators
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(timezone.utc).isoformat(),
            payload["amount"], payload["hour"], payload["distance_from_home_km"],
            payload["failed_attempts"], payload["account_age_days"], payload["txn_count_24h"],
            payload["is_new_device"], payload["is_international"],
            result["fraud_probability"], result["risk_level"], result["prediction"],
            int(result["anomaly_detected"]), json.dumps(result["risk_indicators"])
        ))
        return cur.lastrowid

def get_transactions(limit=100):
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM transactions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        output = []
        for row in rows:
            item = dict(row)
            item["risk_indicators"] = json.loads(item["risk_indicators"])
            output.append(item)
        return output
