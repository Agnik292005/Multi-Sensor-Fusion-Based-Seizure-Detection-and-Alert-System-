# Phase 3 — Real-Time Visualization Dashboard

Live animated dashboard that reads serial data from the Arduino and plots
acceleration and gyroscope channels in real time. Includes a data logger
for recording sessions and an offline plotter for post-analysis.

---

## Files

```
visualization/
├── dashboard.py        # Animated real-time monitor (main script)
├── data_logger.py      # Record serial stream to timestamped CSV
├── plot_saved_data.py  # Offline analysis of recorded CSV files
├── config.py           # Serial port, colours, thresholds
└── README.md           # This file
```

---

## Requirements

```bash
pip install pyserial matplotlib pandas numpy
```

---

## Quick Start

### 1. Configure the serial port

Open `config.py` and set `SERIAL_PORT` for your system:

```python
SERIAL_PORT = "/dev/ttyUSB0"   # Linux / macOS
SERIAL_PORT = "COM3"           # Windows
```

### 2. Run the dashboard with a live Arduino

```bash
cd visualization
python dashboard.py
```

### 3. Run in demo mode (no Arduino needed)

```bash
python dashboard.py --demo
```

---

## Dashboard Controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `p` | Pause / resume |
| `s` | Save screenshot PNG |

---

## Data Logger

Records the raw serial stream to a timestamped CSV file in `logs/`.

```bash
# Log indefinitely (Ctrl-C to stop)
python data_logger.py

# Log for 5 minutes
python data_logger.py --duration 300

# Custom port and output path
python data_logger.py --port /dev/ttyUSB0 --out my_session.csv
```

CSV columns:

```
timestamp_ms, accel_g, gyro_dps, status, wall_time
```

---

## Offline Plot Analysis

After recording, generate time-series and distribution plots:

```bash
python plot_saved_data.py --file logs/seizure_data_20240101_120000.csv

# Save plots to a custom folder
python plot_saved_data.py --file logs/mydata.csv --out reports/session1
```

Outputs saved to `reports/`:

```
reports/
├── overview.png         # Time-series with seizure shading
└── distributions.png    # Boxplots: Normal vs Seizure
```

---

## Dashboard Layout

```
┌─────────────────────────────────────────────────────┐
│         Seizure Detection — Real-Time Monitor        │
├─────────────────────────────────────────────────────┤
│  Acceleration (g)                                   │
│  ────────────────────────────  ← threshold (3.0 g)  │
│  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~│
├─────────────────────────────────────────────────────┤
│  Gyroscope (°/s)                                    │
│  ────────────────────────────  ← threshold (250°/s) │
│  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~│
├─────────────────────────────────────────────────────┤
│                Status: NORMAL / WARNING / SEIZURE    │
└─────────────────────────────────────────────────────┘
```

Background colour changes:
- **White-blue** — NORMAL
- **Yellow** — WARNING (threshold crossed but duration not met)
- **Light red** — SEIZURE
