"""
model_utils.py
Utility functions for the seizure detection LSTM pipeline.
Covers: data generation, preprocessing, metrics, and plot helpers.
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import (
    classification_report, confusion_matrix, ConfusionMatrixDisplay,
    roc_curve, auc
)
from typing import Tuple


# ──────────────────────────────────────────────────────────────────────────────
# Data generation
# ──────────────────────────────────────────────────────────────────────────────

def generate_synthetic_data(
    n_samples: int = 10_000,
    seq_len: int = 10,
    seizure_ratio: float = 0.10,
    random_state: int = 42,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate labelled synthetic sensor sequences.

    Each sample is a (seq_len, 4) array with features:
        [acceleration_g, gyroscope_dps, heart_rate_bpm, gsr_raw]

    Returns
    -------
    X : np.ndarray, shape (n_samples, seq_len, 4)
    y : np.ndarray, shape (n_samples,)  — 0=normal, 1=seizure
    """
    rng = np.random.default_rng(random_state)
    n_seizure = int(n_samples * seizure_ratio)
    n_normal  = n_samples - n_seizure

    def _make_sequences(n: int, ranges: dict) -> np.ndarray:
        seqs = np.stack([
            rng.uniform(ranges["accel"][0],  ranges["accel"][1],  (n, seq_len)),
            rng.uniform(ranges["gyro"][0],   ranges["gyro"][1],   (n, seq_len)),
            rng.uniform(ranges["hr"][0],     ranges["hr"][1],     (n, seq_len)),
            rng.uniform(ranges["gsr"][0],    ranges["gsr"][1],    (n, seq_len)),
        ], axis=-1)
        # Add light temporal noise
        seqs += rng.normal(0, 0.01, seqs.shape)
        return seqs

    normal_ranges = {
        "accel": (0.9,  1.1),
        "gyro":  (10,   100),
        "hr":    (60,   100),
        "gsr":   (400,  600),
    }
    seizure_ranges = {
        "accel": (3.5,  8.0),
        "gyro":  (280,  500),
        "hr":    (130,  180),
        "gsr":   (750,  950),
    }

    X_normal  = _make_sequences(n_normal,  normal_ranges)
    X_seizure = _make_sequences(n_seizure, seizure_ranges)

    X = np.vstack([X_normal, X_seizure])
    y = np.array([0] * n_normal + [1] * n_seizure)

    # Shuffle
    idx = rng.permutation(n_samples)
    return X[idx], y[idx]


# ──────────────────────────────────────────────────────────────────────────────
# Preprocessing
# ──────────────────────────────────────────────────────────────────────────────

def normalize_features(
    X_train: np.ndarray,
    X_val: np.ndarray,
    X_test: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Z-score normalise each feature channel using training-set statistics.

    Returns normalised arrays and (mean, std) for later inference.
    """
    mean = X_train.mean(axis=(0, 1), keepdims=True)
    std  = X_train.std(axis=(0, 1),  keepdims=True) + 1e-8

    return (
        (X_train - mean) / std,
        (X_val   - mean) / std,
        (X_test  - mean) / std,
        mean.squeeze(),
        std.squeeze(),
    )


# ──────────────────────────────────────────────────────────────────────────────
# Plot helpers
# ──────────────────────────────────────────────────────────────────────────────

def plot_training_history(history, save_path: str = "results/training_history.png") -> None:
    """Plot accuracy and loss curves from a Keras History object."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    # Accuracy
    axes[0].plot(history.history["accuracy"],     label="Train")
    axes[0].plot(history.history["val_accuracy"], label="Val")
    axes[0].set_title("Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # Loss
    axes[1].plot(history.history["loss"],     label="Train")
    axes[1].plot(history.history["val_loss"], label="Val")
    axes[1].set_title("Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    print(f"[plot] Saved training history → {save_path}")


def plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    save_path: str = "results/confusion_matrix.png",
) -> None:
    """Plot and save a labelled confusion matrix."""
    cm = confusion_matrix(y_true, y_pred)
    disp = ConfusionMatrixDisplay(cm, display_labels=["Normal", "Seizure"])
    fig, ax = plt.subplots(figsize=(6, 5))
    disp.plot(ax=ax, colorbar=False, cmap="Blues")
    ax.set_title("Confusion Matrix")
    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    print(f"[plot] Saved confusion matrix  → {save_path}")


def plot_roc_curve(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    save_path: str = "results/roc_curve.png",
) -> None:
    """Plot and save the ROC curve."""
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    roc_auc = auc(fpr, tpr)

    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(fpr, tpr, label=f"AUC = {roc_auc:.3f}")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.4)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curve")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    print(f"[plot] Saved ROC curve         → {save_path}")


def print_classification_report(y_true: np.ndarray, y_pred: np.ndarray) -> None:
    print("\n" + "=" * 50)
    print("CLASSIFICATION REPORT")
    print("=" * 50)
    print(classification_report(y_true, y_pred, target_names=["Normal", "Seizure"]))
