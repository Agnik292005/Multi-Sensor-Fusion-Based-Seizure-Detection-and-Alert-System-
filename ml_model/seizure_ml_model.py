"""
seizure_ml_model.py
Train, evaluate, and export the LSTM seizure detection model.

Usage
-----
python seizure_ml_model.py               # full training run
python seizure_ml_model.py --epochs 5    # quick smoke-test
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np
from sklearn.model_selection import train_test_split

# ── suppress TF info logs ────────────────────────────────────────────────────
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from model_utils import (
    generate_synthetic_data,
    normalize_features,
    plot_training_history,
    plot_confusion_matrix,
    plot_roc_curve,
    print_classification_report,
)


# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────
SEQ_LEN      = 10    # timesteps per sample
N_FEATURES   = 4     # accel, gyro, hr, gsr
RESULTS_DIR  = "results"
MODEL_PATH   = os.path.join(RESULTS_DIR, "seizure_model.keras")
TFLITE_PATH  = os.path.join(RESULTS_DIR, "seizure_model.tflite")


# ──────────────────────────────────────────────────────────────────────────────
# Model definition
# ──────────────────────────────────────────────────────────────────────────────

def build_model(seq_len: int = SEQ_LEN, n_features: int = N_FEATURES) -> keras.Model:
    """
    Two-layer LSTM classifier.

    Input  : (batch, seq_len, n_features)
    Output : (batch, 1) — seizure probability
    """
    inputs = keras.Input(shape=(seq_len, n_features), name="sensor_input")

    x = layers.LSTM(64, return_sequences=True, name="lstm_1")(inputs)
    x = layers.Dropout(0.3, name="drop_1")(x)
    x = layers.LSTM(32, return_sequences=False, name="lstm_2")(x)
    x = layers.Dropout(0.3, name="drop_2")(x)
    x = layers.Dense(16, activation="relu", name="dense_1")(x)
    outputs = layers.Dense(1, activation="sigmoid", name="output")(x)

    model = keras.Model(inputs, outputs, name="SeizureLSTM")
    model.compile(
        optimizer="adam",
        loss="binary_crossentropy",
        metrics=[
            "accuracy",
            keras.metrics.Precision(name="precision"),
            keras.metrics.Recall(name="recall"),
            keras.metrics.AUC(name="auc"),
        ],
    )
    return model


# ──────────────────────────────────────────────────────────────────────────────
# TFLite export
# ──────────────────────────────────────────────────────────────────────────────

def export_tflite(model: keras.Model, path: str) -> None:
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]  # quantize weights
    tflite_model = converter.convert()
    with open(path, "wb") as f:
        f.write(tflite_model)
    size_kb = os.path.getsize(path) / 1024
    print(f"[export] TFLite model saved → {path}  ({size_kb:.1f} KB)")


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main(epochs: int = 50, batch_size: int = 32) -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # ── 1. Data ───────────────────────────────────────────────────────────────
    print("[data] Generating synthetic dataset …")
    X, y = generate_synthetic_data(n_samples=10_000, seq_len=SEQ_LEN)
    print(f"       Total samples : {len(y)}  |  Seizure : {y.sum()}  ({y.mean()*100:.1f}%)")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.15, stratify=y, random_state=42
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train, y_train, test_size=0.15, stratify=y_train, random_state=42
    )

    X_train, X_val, X_test, _, _ = normalize_features(X_train, X_val, X_test)

    print(f"       Train : {len(y_train)}  Val : {len(y_val)}  Test : {len(y_test)}")

    # ── 2. Class weights (handle imbalance) ───────────────────────────────────
    n_neg, n_pos = np.bincount(y_train)
    class_weight = {0: 1.0, 1: n_neg / n_pos}
    print(f"[train] Class weight for seizure class: {class_weight[1]:.1f}x")

    # ── 3. Build & summarise ─────────────────────────────────────────────────
    model = build_model()
    model.summary()

    # ── 4. Callbacks ─────────────────────────────────────────────────────────
    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=5, restore_best_weights=True, verbose=1
        ),
        keras.callbacks.ModelCheckpoint(
            filepath=os.path.join(RESULTS_DIR, "best_checkpoint.keras"),
            monitor="val_loss", save_best_only=True, verbose=0
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=3, verbose=1
        ),
    ]

    # ── 5. Train ─────────────────────────────────────────────────────────────
    print(f"\n[train] Starting training for up to {epochs} epochs …")
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=1,
    )

    # ── 6. Evaluate on test set ───────────────────────────────────────────────
    print("\n[eval] Evaluating on held-out test set …")
    test_results = model.evaluate(X_test, y_test, verbose=0)
    for name, val in zip(model.metrics_names, test_results):
        print(f"       {name:12s}: {val:.4f}")

    y_prob = model.predict(X_test, verbose=0).squeeze()
    y_pred = (y_prob > 0.5).astype(int)

    print_classification_report(y_test, y_pred)

    # ── 7. Plots ──────────────────────────────────────────────────────────────
    plot_training_history(history, os.path.join(RESULTS_DIR, "training_history.png"))
    plot_confusion_matrix(y_test, y_pred, os.path.join(RESULTS_DIR, "confusion_matrix.png"))
    plot_roc_curve(y_test, y_prob, os.path.join(RESULTS_DIR, "roc_curve.png"))

    # ── 8. Save models ────────────────────────────────────────────────────────
    model.save(MODEL_PATH)
    print(f"[save] Keras model saved       → {MODEL_PATH}")

    export_tflite(model, TFLITE_PATH)

    print("\n[done] All outputs written to:", RESULTS_DIR)


# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train seizure LSTM model")
    parser.add_argument("--epochs",     type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    main(epochs=args.epochs, batch_size=args.batch_size)
