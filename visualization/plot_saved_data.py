"""
plot_saved_data.py
Offline analysis and plotting of a CSV file recorded by data_logger.py.

Usage
-----
python plot_saved_data.py --file logs/seizure_data_20240101_120000.csv
python plot_saved_data.py --file logs/mydata.csv --out reports/
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

import config


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def load_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"timestamp_ms", "accel_g", "gyro_dps", "status"}
    missing  = required - set(df.columns)
    if missing:
        sys.exit(f"[error] CSV is missing columns: {missing}")
    df["status"] = df["status"].str.strip().str.upper()
    df["time_s"] = df["timestamp_ms"] / 1000.0
    return df


def _shade_seizures(ax, df: pd.DataFrame, col: str) -> None:
    """Draw red shaded regions where status == SEIZURE."""
    seizure = df[col].str.upper() == "SEIZURE"
    in_block = False
    start    = None
    for i, val in enumerate(seizure):
        if val and not in_block:
            start    = df["time_s"].iloc[i]
            in_block = True
        elif not val and in_block:
            ax.axvspan(start, df["time_s"].iloc[i], color="red", alpha=0.15)
            in_block = False
    if in_block:
        ax.axvspan(start, df["time_s"].iloc[-1], color="red", alpha=0.15)


# ──────────────────────────────────────────────────────────────────────────────
# Plots
# ──────────────────────────────────────────────────────────────────────────────

def plot_overview(df: pd.DataFrame, out_dir: str) -> str:
    """Two-panel time-series overview with seizure shading."""
    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    fig.suptitle("Seizure Detection — Session Overview", fontsize=13, fontweight="bold")

    channels = [
        ("accel_g",  "Acceleration (g)",  config.ACCEL_THRESHOLD, config.PLOT_COLORS["accel"]),
        ("gyro_dps", "Gyroscope (°/s)",   config.GYRO_THRESHOLD,  config.PLOT_COLORS["gyro"]),
    ]

    for ax, (col, label, thresh, color) in zip(axes, channels):
        ax.plot(df["time_s"], df[col], color=color, lw=1, label=label)
        ax.axhline(thresh, color="red", linestyle="--", lw=1, alpha=0.7,
                   label=f"Threshold ({thresh})")
        _shade_seizures(ax, df, "status")
        ax.set_ylabel(label)
        ax.legend(loc="upper right", fontsize=8)
        ax.grid(True, alpha=0.3)

    axes[-1].set_xlabel("Time (s)")

    red_patch = mpatches.Patch(color="red", alpha=0.3, label="Seizure interval")
    fig.legend(handles=[red_patch], loc="lower center", ncol=1, fontsize=9)
    fig.tight_layout(rect=[0, 0.04, 1, 1])

    out_path = os.path.join(out_dir, "overview.png")
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_statistics(df: pd.DataFrame, out_dir: str) -> str:
    """Box-plot comparison of normal vs seizure distributions."""
    normal  = df[df["status"] == "NORMAL"]
    seizure = df[df["status"] == "SEIZURE"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 5))
    fig.suptitle("Normal vs Seizure Distributions", fontsize=13, fontweight="bold")

    for ax, (col, label) in zip(axes, [
        ("accel_g",  "Acceleration (g)"),
        ("gyro_dps", "Gyroscope (°/s)"),
    ]):
        data   = [normal[col].dropna().values, seizure[col].dropna().values]
        labels = ["Normal", "Seizure"]
        bp = ax.boxplot(data, labels=labels, patch_artist=True,
                        medianprops={"color": "black", "lw": 2})
        bp["boxes"][0].set_facecolor("#aec6e8")
        if len(bp["boxes"]) > 1:
            bp["boxes"][1].set_facecolor("#ffaaaa")
        ax.set_title(label)
        ax.grid(True, alpha=0.3)

    fig.tight_layout()
    out_path = os.path.join(out_dir, "distributions.png")
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def print_summary(df: pd.DataFrame) -> None:
    total      = len(df)
    n_normal   = (df["status"] == "NORMAL").sum()
    n_seizure  = (df["status"] == "SEIZURE").sum()
    n_warning  = (df["status"] == "WARNING").sum()
    duration_s = df["time_s"].iloc[-1] - df["time_s"].iloc[0]

    print("\n" + "=" * 50)
    print("SESSION SUMMARY")
    print("=" * 50)
    print(f"  Duration      : {duration_s:.1f} s")
    print(f"  Total samples : {total}")
    print(f"  Normal        : {n_normal}  ({n_normal/total*100:.1f}%)")
    print(f"  Warning       : {n_warning}  ({n_warning/total*100:.1f}%)")
    print(f"  Seizure       : {n_seizure}  ({n_seizure/total*100:.1f}%)")
    print()
    for col, label in [("accel_g", "Accel (g)"), ("gyro_dps", "Gyro (°/s)")]:
        print(f"  {label}")
        print(f"    mean={df[col].mean():.2f}  std={df[col].std():.2f}"
              f"  min={df[col].min():.2f}  max={df[col].max():.2f}")
    print("=" * 50)


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Plot saved seizure session CSV")
    parser.add_argument("--file", required=True, help="Path to CSV log file")
    parser.add_argument("--out",  default="reports",
                        help="Output directory for PNG plots (default: reports/)")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        sys.exit(f"[error] File not found: {args.file}")

    os.makedirs(args.out, exist_ok=True)

    df = load_csv(args.file)
    print(f"[plot] Loaded {len(df)} rows from {args.file}")

    print_summary(df)

    p1 = plot_overview(df, args.out)
    p2 = plot_statistics(df, args.out)

    print(f"[plot] Saved: {p1}")
    print(f"[plot] Saved: {p2}")
    print("[done]")


if __name__ == "__main__":
    main()
