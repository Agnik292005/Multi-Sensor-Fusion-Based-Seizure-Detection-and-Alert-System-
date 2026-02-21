# Phase 1 — Arduino Seizure Detection

Real-time seizure detection on Arduino Uno/Nano using an MPU6050 IMU.
Detects seizure-like motion by monitoring both acceleration magnitude and angular velocity simultaneously.

---

## Hardware Required

| Component | Qty |
|-----------|-----|
| Arduino Uno / Nano | 1 |
| MPU6050 IMU | 1 |
| 16×2 LCD (HD44780) | 1 |
| Buzzer (active or passive) | 1 |
| Red LED + 220 Ω resistor | 1 |
| Green LED + 220 Ω resistor | 1 |
| Breadboard + jumper wires | — |

---

## Wiring

```
MPU6050          Arduino
───────          ───────
VCC       →      3.3V (or 5V if module has regulator)
GND       →      GND
SDA       →      A4
SCL       →      A5
AD0       →      GND  (sets I2C address to 0x68)

LCD (4-bit mode)
RS  → Pin 12
E   → Pin 11
D4  → Pin 5
D5  → Pin 4
D6  → Pin 3
D7  → Pin 2
V0  → Potentiometer wiper (contrast)
RW  → GND

Buzzer    → Pin 8  (+ to pin, – to GND)
Red LED   → Pin 9  (via 220 Ω to GND)
Green LED → Pin 10 (via 220 Ω to GND)
```

---

## Files

```
seizure_detection_main/
├── seizure_detection_main.ino   # Main sketch
├── config.h                     # All pin & threshold constants
└── README.md                    # This file
```

---

## Libraries

Install via Arduino IDE → **Sketch → Include Library → Manage Libraries**:

| Library | Version |
|---------|---------|
| `Wire` | Built-in |
| `LiquidCrystal` | Built-in |

---

## Uploading

1. Open `seizure_detection_main.ino` in Arduino IDE (≥ 1.8).
2. Select **Tools → Board → Arduino Uno**.
3. Select the correct **Port**.
4. Click **Upload**.

Alternatively with Arduino CLI:

```bash
arduino-cli compile --fqbn arduino:avr:uno seizure_detection_main/
arduino-cli upload  --fqbn arduino:avr:uno -p /dev/ttyUSB0 seizure_detection_main/
```

---

## Serial Monitor

Open the Serial Monitor at **9600 baud**. Output is CSV:

```
timestamp_ms,accel_g,gyro_dps,status
1023,0.998,14.2,NORMAL
2124,0.997,15.1,NORMAL
3225,4.512,310.7,WARNING
6432,5.104,320.2,SEIZURE
```

---

## Detection Logic

```
Seizure = accel > 3.0 g  AND  gyro > 250 °/s  sustained for ≥ 3 seconds
```

All raw readings pass through a 5-sample moving average filter before comparison.

---

## Adjusting Thresholds

Edit `config.h`:

```c
#define ACCEL_THRESHOLD     3.0f    // g-force
#define GYRO_THRESHOLD      250.0f  // deg/s
#define SEIZURE_DURATION_MS 3000    // ms
#define FILTER_WINDOW       5       // moving average samples
```
