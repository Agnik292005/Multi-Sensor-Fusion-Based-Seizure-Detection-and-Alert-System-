"""
evaluate_model.py
Load a saved model and run a full evaluation report on fresh test data.

Usage
-----
python evaluate_model.py                           # uses defaults
python evaluate_model.py --model results/seizure_model.keras
"""

from __future__ import annotations

import argparse
import os

import numpy as np
from sklearn.model_selection import train_test_split

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
from tensorflow import keras

from model_utils import (
    generate_synthetic_data,
    normalize_features,
    plot_confusion_matrix,
    plot_roc_curve,
    print_classification_report,
)

RESULTS_DIR = "results"
SEQ_LEN     = 10


def evaluate(model_path: str) -> None:
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Model not found at '{model_path}'. "
            "Run seizure_ml_model.py first to train and save the model."
        )

    os.makedirs(RESULTS_DIR, exist_ok=True)

    # ── Load model ────────────────────────────────────────────────────────────
    print(f"[load] Loading model from {model_path} …")
    model = keras.models.load_model(model_path)
    model.summary()

    # ── Fresh test data (different seed) ──────────────────────────────────────
    print("[data] Generating evaluation dataset …")
    X, y = generate_synthetic_data(n_samples=5_000, seq_len=SEQ_LEN, random_state=99)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=99
    )
    _, X_val, _, y_val = train_test_split(
        X_train, y_train, test_size=0.10, stratify=y_train, random_state=99
    )

    _, _, X_test_norm, _, _ = normalize_features(X_train, X_val, X_test)
    print(f"       Evaluation samples: {len(y_test)}")

    # ── Metrics ───────────────────────────────────────────────────────────────
    print("\n[eval] Running model.evaluate …")
    results = model.evaluate(X_test_norm, y_test, verbose=0)
    for name, val in zip(model.metrics_names, results):
        print(f"       {name:12s}: {val:.4f}")

    y_prob = model.predict(X_test_norm, verbose=0).squeeze()
    y_pred = (y_prob > 0.5).astype(int)

    print_classification_report(y_test, y_pred)

    # ── Threshold sweep ───────────────────────────────────────────────────────
    print("\n[eval] Threshold sensitivity:")
    print(f"  {'Threshold':>10}  {'Precision':>10}  {'Recall':>8}  {'F1':>6}")
    from sklearn.metrics import precision_score, recall_score, f1_score
    for t in [0.3, 0.4, 0.5, 0.6, 0.7]:
        p_pred = (y_prob > t).astype(int)
        prec = precision_score(y_test, p_pred, zero_division=0)
        rec  = recall_score(y_test, p_pred, zero_division=0)
        f1   = f1_score(y_test, p_pred, zero_division=0)
        print(f"  {t:>10.1f}  {prec:>10.4f}  {rec:>8.4f}  {f1:>6.4f}")

    # ── Plots ─────────────────────────────────────────────────────────────────
    plot_confusion_matrix(y_test, y_pred, os.path.join(RESULTS_DIR, "eval_confusion_matrix.png"))
    plot_roc_curve(y_test, y_prob,        os.path.join(RESULTS_DIR, "eval_roc_curve.png"))

    print("\n[done] Evaluation complete. Plots saved to:", RESULTS_DIR)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate saved seizure model")
    parser.add_argument(
        "--model",
        default=os.path.join(RESULTS_DIR, "seizure_model.keras"),
        help="Path to saved Keras model",
    )
    args = parser.parse_args()
    evaluate(args.model)
