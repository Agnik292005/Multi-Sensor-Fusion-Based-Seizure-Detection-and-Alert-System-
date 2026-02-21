"""
dashboard.py
Real-time 4-channel seizure monitoring dashboard.

Usage
-----
python dashboard.py                  # connect to serial port in config.py
python dashboard.py --demo           # run with synthetic demo data (no Arduino)
python dashboard.py --port /dev/ttyUSB0

Keyboard shortcuts (click the plot window first):
  q  →  quit
  p  →  pause / resume
  s  →  save screenshot
"""

from __future__ import annotations

import argparse
import csv
import os
import queue
import random
import sys
import threading
import time
from collections import deque
from datetime import datetime

import matplotlib
matplotlib.use("TkAgg")          # change to "Qt5Agg" if TkAgg is unavailable
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.patches as mpatches
import numpy as np

import config


# ──────────────────────────────────────────────────────────────────────────────
# Serial / demo data producer thread
# ──────────────────────────────────────────────────────────────────────────────

class SerialReader(threading.Thread):
    """Read CSV lines from Arduino serial and push parsed rows to a queue."""

    HEADER = ("timestamp_ms", "accel_g", "gyro_dps", "status")

    def __init__(self, port: str, baud: int, data_q: queue.Queue, stop_evt: threading.Event):
        super().__init__(daemon=True)
        self.port    = port
        self.baud    = baud
        self.data_q  = data_q
        self.stop    = stop_evt

    def run(self) -> None:
        try:
            import serial
            ser = serial.Serial(self.port, self.baud, timeout=config.SERIAL_TIMEOUT)
            print(f"[serial] Connected to {self.port} @ {self.baud} baud")
            # Skip header line if present
            first = ser.readline().decode("utf-8", errors="ignore").strip()
            if "timestamp" in first.lower():
                pass  # header consumed
        except Exception as exc:
            print(f"[serial] ERROR: {exc}")
            self.stop.set()
            return

        while not self.stop.is_set():
            try:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if not line:
                    continue
                parts = line.split(",")
                if len(parts) < 4:
                    continue
                ts     = int(parts[0])
                accel  = float(parts[1])
                gyro   = float(parts[2])
                status = parts[3].strip().upper()
                self.data_q.put({"ts": ts, "accel": accel, "gyro": gyro, "status": status})
            except Exception:
                continue  # skip malformed lines

        ser.close()


class DemoReader(threading.Thread):
    """Generate synthetic data at 10 Hz to simulate Arduino output."""

    def __init__(self, data_q: queue.Queue, stop_evt: threading.Event):
        super().__init__(daemon=True)
        self.data_q = data_q
        self.stop   = stop_evt
        self._t     = 0

    def run(self) -> None:
        rng = random.Random(0)
        seizure_phase = False
        phase_counter = 0

        while not self.stop.is_set():
            phase_counter += 1

            # Simulate a seizure every ~120 samples (12 s)
            if phase_counter % 120 == 0:
                seizure_phase = not seizure_phase

            if seizure_phase:
                accel  = rng.uniform(3.5, 8.0)
                gyro   = rng.uniform(280, 500)
                status = "SEIZURE"
            else:
                accel  = rng.uniform(0.9, 1.1)
                gyro   = rng.uniform(10, 100)
                status = "NORMAL"

            self.data_q.put({
                "ts":     self._t,
                "accel":  accel,
                "gyro":   gyro,
                "status": status,
            })
            self._t += 100
            time.sleep(0.1)


# ──────────────────────────────────────────────────────────────────────────────
# Dashboard
# ──────────────────────────────────────────────────────────────────────────────

class SeizureDashboard:
    """Animated matplotlib dashboard for real-time seizure monitoring."""

    LABELS = {
        "accel": ("Acceleration", "g"),
        "gyro":  ("Gyroscope",   "°/s"),
    }

    def __init__(self, data_q: queue.Queue, stop_evt: threading.Event, demo: bool = False):
        self.data_q   = data_q
        self.stop     = stop_evt
        self.demo     = demo
        self.paused   = False
        self.status   = "NORMAL"

        # Rolling buffers
        self.times = deque(maxlen=config.BUFFER_LEN)
        self.bufs  = {
            "accel": deque(maxlen=config.BUFFER_LEN),
            "gyro":  deque(maxlen=config.BUFFER_LEN),
        }

        self._build_figure()

    # ── Figure construction ───────────────────────────────────────────────────

    def _build_figure(self) -> None:
        dpi = 100
        self.fig, self.axes = plt.subplots(
            2, 1, figsize=(config.WINDOW_WIDTH / dpi, config.WINDOW_HEIGHT / dpi), dpi=dpi
        )
        self.fig.suptitle("Seizure Detection — Real-Time Monitor", fontsize=14, fontweight="bold")
        self.fig.canvas.mpl_connect("key_press_event", self._on_key)

        self.lines = {}
        self.threshold_lines = {}

        thresholds = {
            "accel": config.ACCEL_THRESHOLD,
            "gyro":  config.GYRO_THRESHOLD,
        }

        for ax, (key, (label, unit)) in zip(self.axes, self.LABELS.items()):
            (line,) = ax.plot([], [], color=config.PLOT_COLORS[key], lw=1.5, label=label)
            tl = ax.axhline(
                thresholds[key], color="red", linestyle="--", lw=1, alpha=0.7,
                label=f"Threshold ({thresholds[key]} {unit})"
            )
            ax.set_ylabel(f"{label} ({unit})")
            ax.set_xlim(0, config.BUFFER_LEN)
            ax.set_ylim(0, thresholds[key] * 2)
            ax.legend(loc="upper left", fontsize=8)
            ax.grid(True, alpha=0.3)

            self.lines[key] = line
            self.threshold_lines[key] = tl

        self.axes[-1].set_xlabel("Samples (newest → right)")

        # Status text
        self.status_text = self.fig.text(
            0.5, 0.01, "Status: NORMAL",
            ha="center", fontsize=12, fontweight="bold",
            color="green", transform=self.fig.transFigure
        )

        self.fig.tight_layout(rect=[0, 0.04, 1, 1])

    # ── Animation update ─────────────────────────────────────────────────────

    def _update(self, _frame: int):
        if self.paused:
            return list(self.lines.values())

        # Drain the queue
        while not self.data_q.empty():
            row = self.data_q.get_nowait()
            self.times.append(len(self.times))
            self.bufs["accel"].append(row["accel"])
            self.bufs["gyro"].append(row["gyro"])
            self.status = row["status"]

        # Update lines
        xs = list(range(len(self.times)))
        for key, line in self.lines.items():
            line.set_data(xs, list(self.bufs[key]))

        # Background colour
        bg = {
            "SEIZURE": config.COLOR_SEIZURE,
            "WARNING": config.COLOR_WARNING,
        }.get(self.status, config.COLOR_NORMAL)
        for ax in self.axes:
            ax.set_facecolor(bg)

        # Status text
        color_map = {"SEIZURE": "red", "WARNING": "darkorange", "NORMAL": "green"}
        self.status_text.set_text(f"Status: {self.status}")
        self.status_text.set_color(color_map.get(self.status, "green"))

        return list(self.lines.values())

    # ── Key handler ──────────────────────────────────────────────────────────

    def _on_key(self, event) -> None:
        if event.key == "q":
            print("[dashboard] Quit requested.")
            self.stop.set()
            plt.close("all")
        elif event.key == "p":
            self.paused = not self.paused
            state = "paused" if self.paused else "resumed"
            print(f"[dashboard] {state.capitalize()}.")
        elif event.key == "s":
            ts  = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = f"screenshot_{ts}.png"
            self.fig.savefig(path, dpi=150)
            print(f"[dashboard] Screenshot saved → {path}")

    # ── Run ──────────────────────────────────────────────────────────────────

    def run(self) -> None:
        ani = animation.FuncAnimation(
            self.fig,
            self._update,
            interval=config.UPDATE_MS,
            blit=False,
            cache_frame_data=False,
        )
        plt.show()


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Real-time seizure dashboard")
    parser.add_argument("--demo", action="store_true", help="Run with synthetic demo data")
    parser.add_argument("--port", default=config.SERIAL_PORT, help="Serial port")
    args = parser.parse_args()

    data_q   = queue.Queue(maxsize=500)
    stop_evt = threading.Event()

    if args.demo:
        print("[dashboard] Demo mode — no Arduino required.")
        reader = DemoReader(data_q, stop_evt)
    else:
        reader = SerialReader(args.port, config.SERIAL_BAUD, data_q, stop_evt)

    reader.start()

    dash = SeizureDashboard(data_q, stop_evt, demo=args.demo)
    try:
        dash.run()
    except KeyboardInterrupt:
        pass
    finally:
        stop_evt.set()
        print("[dashboard] Stopped.")


if __name__ == "__main__":
    main()
