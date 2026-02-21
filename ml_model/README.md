# Phase 2 — LSTM Seizure Detection Model

Trains a two-layer LSTM neural network to classify sensor sequences as
**Normal** or **Seizure** using four time-series features from the Arduino.

---

## Files

```
ml_model/
├── seizure_ml_model.py   # Data generation, model training, export
├── model_utils.py        # Helper functions (data gen, plots, metrics)
├── evaluate_model.py     # Standalone evaluation on fresh data
├── requirements.txt      # Python dependencies
└── README.md             # This file
```

Outputs are written to `ml_model/results/`:

```
results/
├── seizure_model.keras        # Saved Keras model
├── seizure_model.tflite       # Quantised TFLite model (for Arduino)
├── best_checkpoint.keras      # Best epoch checkpoint
├── training_history.png       # Accuracy & loss curves
├── confusion_matrix.png       # Test-set confusion matrix
└── roc_curve.png              # ROC / AUC curve
```

---

## Setup

```bash
cd ml_model
pip install -r requirements.txt
```

---

## Training

```bash
# Full training run (up to 50 epochs, early stopping)
python seizure_ml_model.py

# Quick smoke-test
python seizure_ml_model.py --epochs 5
```

---

## Evaluation

```bash
# Evaluate saved model on fresh synthetic data
python evaluate_model.py

# Evaluate a specific checkpoint
python evaluate_model.py --model results/best_checkpoint.keras
```

---

## Model Architecture

```
Input → (10 timesteps, 4 features)
  └─ LSTM(64, return_sequences=True)
  └─ Dropout(0.3)
  └─ LSTM(32)
  └─ Dropout(0.3)
  └─ Dense(16, ReLU)
  └─ Dense(1, Sigmoid)  →  seizure probability [0, 1]
```

---

## Dataset

Synthetic data (10 000 samples, 90/10 normal/seizure):

| Feature | Normal | Seizure |
|---------|--------|---------|
| Acceleration (g) | 0.9 – 1.1 | 3.5 – 8.0 |
| Gyroscope (°/s) | 10 – 100 | 280 – 500 |
| Heart Rate (bpm) | 60 – 100 | 130 – 180 |
| GSR (raw) | 400 – 600 | 750 – 950 |

---

## Expected Results

| Metric | Target |
|--------|--------|
| Test Accuracy | ≥ 95% |
| Seizure Precision | ≥ 90% |
| Seizure Recall | ≥ 90% |
| AUC | ≥ 0.98 |

---

## TFLite on Arduino

The quantised `.tflite` model can be converted to a C byte array and loaded
with the TensorFlow Lite Micro library on Arduino Nano 33 BLE Sense or similar:

```bash
xxd -i results/seizure_model.tflite > model_data.h
```

Then include `model_data.h` in your Arduino sketch and run inference with
`tflite::MicroInterpreter`.
