"""
data_logger.py
Log Arduino serial data continuously to a timestamped CSV file.
Run this alongside (or instead of) dashboard.py when you want to record data.

Usage
-----
python data_logger.py                      # uses port from config.py
python data_logger.py --port /dev/ttyUSB0
python data_logger.py --duration 120       # stop after 120 seconds
"""

from __future__ import annotations

import argparse
import csv
import os
import signal
import sys
import time
from datetime import datetime

import config


def log_serial(port: str, baud: int, out_path: str, duration: float | None) -> None:
    """
    Open serial port and write each CSV line to *out_path*.
    Stops after *duration* seconds if given, or on Ctrl-C.
    """
    try:
        import serial
    except ImportError:
        sys.exit("[error] pyserial not installed. Run: pip install pyserial")

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    print(f"[logger] Opening {port} @ {baud} baud")
    print(f"[logger] Writing to: {out_path}")
    if duration:
        print(f"[logger] Will stop after {duration}s. Press Ctrl-C to stop early.")
    else:
        print("[logger] Press Ctrl-C to stop.")

    try:
        ser = serial.Serial(port, baud, timeout=config.SERIAL_TIMEOUT)
    except serial.SerialException as exc:
        sys.exit(f"[error] Could not open serial port: {exc}")

    start_time = time.time()
    row_count  = 0

    with open(out_path, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["timestamp_ms", "accel_g", "gyro_dps", "status", "wall_time"])

        # Consume Arduino header if present
        first = ser.readline().decode("utf-8", errors="ignore").strip()
        if "timestamp" not in first.lower():
            # Not a header — process it
            _write_row(writer, first, row_count)
            row_count += 1

        while True:
            if duration and (time.time() - start_time) >= duration:
                print(f"\n[logger] Duration reached ({duration}s).")
                break

            try:
                raw = ser.readline().decode("utf-8", errors="ignore").strip()
            except serial.SerialException:
                print("\n[logger] Serial disconnected.")
                break

            if not raw:
                continue

            written = _write_row(writer, raw, row_count)
            if written:
                row_count += 1
                csvfile.flush()
                print(f"\r[logger] Rows logged: {row_count}", end="", flush=True)

    ser.close()
    print(f"\n[logger] Done. {row_count} rows saved to {out_path}")


def _write_row(writer, line: str, idx: int) -> bool:
    parts = line.split(",")
    if len(parts) < 4:
        return False
    try:
        ts     = int(parts[0])
        accel  = float(parts[1])
        gyro   = float(parts[2])
        status = parts[3].strip()
    except ValueError:
        return False

    writer.writerow([ts, accel, gyro, status, datetime.now().isoformat()])
    return True


def _build_output_path() -> str:
    ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = config.LOG_FILENAME.replace("{timestamp}", ts)
    return os.path.join(config.LOG_DIR, filename)


def main() -> None:
    parser = argparse.ArgumentParser(description="Log Arduino seizure data to CSV")
    parser.add_argument("--port",     default=config.SERIAL_PORT)
    parser.add_argument("--baud",     default=config.SERIAL_BAUD, type=int)
    parser.add_argument("--duration", default=None, type=float,
                        help="Stop after N seconds (default: run until Ctrl-C)")
    parser.add_argument("--out",      default=None,
                        help="Output CSV path (auto-generated if omitted)")
    args = parser.parse_args()

    out_path = args.out or _build_output_path()

    # Graceful Ctrl-C
    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))

    log_serial(args.port, args.baud, out_path, args.duration)


if __name__ == "__main__":
    main()
