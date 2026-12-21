from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.ml_engine import train_and_save

if __name__ == "__main__":
    report = train_and_save()
    print("Model trained and saved.")
    print("Evaluation report (synthetic test data only):")
    for key, value in report.items():
        print(f"{key}: {value}")
