# Multi-Sensor Fusion Based Seizure Detection and Alert System

A complete end-to-end seizure detection system spanning embedded firmware,
machine learning, and real-time visualization — organized into three self-contained phases.

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        SEIZURE DETECTION SYSTEM                         │
│                                                                         │
│  ┌──────────────┐    Serial CSV    ┌──────────────┐    Trained Model    │
│  │  Phase 1     │ ───────────────► │  Phase 3     │ ◄──────────────     │
│  │  Arduino     │                  │  Dashboard   │    (optional)       │
│  │  Firmware    │                  │  + Logger    │                     │
│  └──────────────┘                  └──────────────┘                     │
│        │                                  │                             │
│        │ MPU6050 (accel + gyro)           │ CSV logs                   │
│        │                                  ▼                             │
│        │                          ┌──────────────┐                     │
│        │                          │  Phase 2     │                     │
│        └────────── feeds ────────►│  LSTM Model  │                     │
│                                   │  Training    │                     │
│                                   └──────────────┘                     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Repository Structure

```
.
├── arduino_code/
│   └── seizure_detection_main/
│       ├── seizure_detection_main.ino   ← main Arduino sketch
│       ├── config.h                     ← pin & threshold constants
│       └── README.md
│
├── ml_model/
│   ├── seizure_ml_model.py              ← train & export LSTM model
│   ├── model_utils.py                   ← data generation & plot helpers
│   ├── evaluate_model.py                ← standalone evaluation script
│   ├── requirements.txt
│   └── README.md
│
├── visualization/
│   ├── dashboard.py                     ← real-time animated dashboard
│   ├── data_logger.py                   ← record serial stream to CSV
│   ├── plot_saved_data.py               ← offline plot analysis
│   ├── config.py                        ← serial port & display settings
│   └── README.md
│
├── SETUP_GUIDE.md                       ← step-by-step Claude Code guide
└── README.md                            ← this file
```

---

## Phase 1 — Arduino Firmware

Real-time seizure detection on Arduino Uno/Nano.

**Hardware:** MPU6050 IMU · 16×2 LCD · Buzzer · Red/Green LEDs

**Detection rule:**
```
Seizure = accel > 3.0 g  AND  gyro > 250 °/s  for ≥ 3 consecutive seconds
```

All raw values are smoothed with a 5-sample moving average filter before comparison.
Status and sensor readings are streamed over Serial in CSV format at 10 Hz.

→ See [`arduino_code/seizure_detection_main/README.md`](arduino_code/seizure_detection_main/README.md)

---

## Phase 2 — LSTM Machine Learning Model

Two-layer LSTM classifier trained on 10 000 synthetic multi-sensor sequences.

| Layer | Config |
|-------|--------|
| LSTM 1 | 64 units, return_sequences=True |
| Dropout | 0.3 |
| LSTM 2 | 32 units |
| Dropout | 0.3 |
| Dense | 16 units, ReLU |
| Output | 1 unit, Sigmoid |

**Quick start:**
```bash
cd ml_model
pip install -r requirements.txt
python seizure_ml_model.py
```

Outputs: `results/seizure_model.keras`, `results/seizure_model.tflite`, training plots.

→ See [`ml_model/README.md`](ml_model/README.md)

---

## Phase 3 — Real-Time Visualization Dashboard

Animated matplotlib dashboard reading live serial data from the Arduino.

```bash
cd visualization
pip install pyserial matplotlib pandas numpy

# With Arduino connected
python dashboard.py --port /dev/ttyUSB0

# Demo mode (no hardware needed)
python dashboard.py --demo
```

**Controls:** `q` quit · `p` pause · `s` screenshot

→ See [`visualization/README.md`](visualization/README.md)

---

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | ≥ 3.8 |
| Arduino IDE | ≥ 1.8 |
| TensorFlow | ≥ 2.10 |
| pyserial | ≥ 3.5 |
| matplotlib | ≥ 3.6 |

---

## End-to-End Workflow

```bash
# 1. Flash Arduino firmware
#    Open arduino_code/seizure_detection_main/seizure_detection_main.ino
#    Select Board → Arduino Uno, then Upload

# 2. Train the ML model
cd ml_model
pip install -r requirements.txt
python seizure_ml_model.py

# 3. Launch dashboard (live monitoring)
cd ../visualization
python dashboard.py --port /dev/ttyUSB0

# 4. Record a session
python data_logger.py --duration 300

# 5. Analyze the recording offline
python plot_saved_data.py --file logs/seizure_data_<timestamp>.csv
```

---

## Success Metrics

- [ ] Arduino sketch compiles and uploads without errors
- [ ] Serial Monitor shows `timestamp_ms,accel_g,gyro_dps,status` at 10 Hz
- [ ] ML model achieves ≥ 95% test accuracy and ≥ 0.98 AUC
- [ ] Dashboard displays live scrolling plots in demo mode
- [ ] Data logger produces valid CSV files
