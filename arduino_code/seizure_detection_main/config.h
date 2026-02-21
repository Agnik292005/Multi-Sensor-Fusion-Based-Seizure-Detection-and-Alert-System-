/**
 * config.h
 * Configuration parameters for Seizure Detection System
 * Hardware: Arduino Uno/Nano + MPU6050 + LCD + Buzzer + LEDs
 */

#ifndef CONFIG_H
#define CONFIG_H

// ─── MPU6050 ─────────────────────────────────────────────────────────────────
#define MPU6050_ADDR        0x68   // I2C address (AD0 = GND)
#define PWR_MGMT_1          0x6B
#define ACCEL_XOUT_H        0x3B
#define GYRO_XOUT_H         0x43
#define ACCEL_SCALE         16384.0f  // LSB/g  (±2g range)
#define GYRO_SCALE          131.0f    // LSB/(°/s) (±250°/s range)

// ─── PIN DEFINITIONS ─────────────────────────────────────────────────────────
#define PIN_BUZZER          8
#define PIN_LED_RED         9
#define PIN_LED_GREEN       10

// LCD (4-bit mode)
#define PIN_LCD_RS          12
#define PIN_LCD_EN          11
#define PIN_LCD_D4          5
#define PIN_LCD_D5          4
#define PIN_LCD_D6          3
#define PIN_LCD_D7          2

// ─── DETECTION THRESHOLDS ────────────────────────────────────────────────────
#define ACCEL_THRESHOLD     3.0f    // g-force
#define GYRO_THRESHOLD      250.0f  // deg/s
#define SEIZURE_DURATION_MS 3000    // ms sustained above threshold

// ─── SAMPLING & FILTERING ────────────────────────────────────────────────────
#define SAMPLE_INTERVAL_MS  100     // 10 Hz
#define FILTER_WINDOW       5       // moving average window size

// ─── SERIAL ──────────────────────────────────────────────────────────────────
#define SERIAL_BAUD         9600

// ─── BUZZER ──────────────────────────────────────────────────────────────────
#define BUZZER_FREQ_HZ      1000
#define BUZZER_DURATION_MS  200

#endif // CONFIG_H
