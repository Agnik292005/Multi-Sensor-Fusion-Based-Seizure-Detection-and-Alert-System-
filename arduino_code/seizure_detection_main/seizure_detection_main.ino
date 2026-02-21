/**
 * seizure_detection_main.ino
 * Multi-Sensor Fusion Based Seizure Detection System
 *
 * Hardware:
 *   - Arduino Uno/Nano
 *   - MPU6050 IMU (SDA→A4, SCL→A5)
 *   - 16x2 LCD (4-bit, RS=12, E=11, D4-D7=5,4,3,2)
 *   - Buzzer  → Pin 8
 *   - Red LED → Pin 9
 *   - Green LED → Pin 10
 *
 * Serial output (CSV):
 *   timestamp_ms,accel_g,gyro_dps,status
 */

#include <Wire.h>
#include <LiquidCrystal.h>
#include "config.h"

// ─── LCD INSTANCE ─────────────────────────────────────────────────────────────
LiquidCrystal lcd(PIN_LCD_RS, PIN_LCD_EN,
                  PIN_LCD_D4, PIN_LCD_D5, PIN_LCD_D6, PIN_LCD_D7);

// ─── FILTER BUFFERS ───────────────────────────────────────────────────────────
float accelBuf[FILTER_WINDOW] = {0};
float gyroBuf[FILTER_WINDOW]  = {0};
uint8_t bufIdx = 0;
bool    bufFull = false;

// ─── STATE ────────────────────────────────────────────────────────────────────
bool     seizureActive    = false;
uint32_t thresholdEntryMs = 0;   // when both thresholds were first exceeded
bool     aboveThreshold   = false;
uint32_t lastSampleMs     = 0;
bool     mpuOk            = false;

// ─── FUNCTION PROTOTYPES ──────────────────────────────────────────────────────
bool     initMPU6050();
void     readSensors(float &accelMag, float &gyroMag);
float    movingAverage(float *buf, float newVal);
bool     detectSeizure(float accel, float gyro);
void     handleAlert(bool isSeizure);
void     updateDisplay(float accel, float gyro, bool isSeizure);
void     logCSV(float accel, float gyro, bool isSeizure);
int16_t  readWord(uint8_t reg);

// ═════════════════════════════════════════════════════════════════════════════
void setup() {
    Serial.begin(SERIAL_BAUD);

    // Outputs
    pinMode(PIN_BUZZER,    OUTPUT);
    pinMode(PIN_LED_RED,   OUTPUT);
    pinMode(PIN_LED_GREEN, OUTPUT);

    // LCD
    lcd.begin(16, 2);
    lcd.print(F("Seizure Detect"));
    lcd.setCursor(0, 1);
    lcd.print(F("Initializing..."));

    // I2C + MPU6050
    Wire.begin();
    mpuOk = initMPU6050();

    if (!mpuOk) {
        lcd.clear();
        lcd.print(F("MPU6050 ERROR"));
        lcd.setCursor(0, 1);
        lcd.print(F("Check wiring!"));
        Serial.println(F("# ERROR: MPU6050 not found"));
        // Blink red LED to signal fault; stay in loop
        while (true) {
            digitalWrite(PIN_LED_RED, HIGH);
            delay(300);
            digitalWrite(PIN_LED_RED, LOW);
            delay(300);
        }
    }

    // Print CSV header
    Serial.println(F("timestamp_ms,accel_g,gyro_dps,status"));

    lcd.clear();
    lcd.print(F("System Ready"));
    delay(1000);
    lcd.clear();

    lastSampleMs = millis();
}

// ═════════════════════════════════════════════════════════════════════════════
void loop() {
    uint32_t now = millis();
    if (now - lastSampleMs < SAMPLE_INTERVAL_MS) return;
    lastSampleMs = now;

    // 1. Read raw sensors
    float rawAccel, rawGyro;
    readSensors(rawAccel, rawGyro);

    // 2. Apply moving average filter
    float accel = movingAverage(accelBuf, rawAccel);
    float gyro  = movingAverage(gyroBuf,  rawGyro);

    // 3. Detect
    bool isSeizure = detectSeizure(accel, gyro);

    // 4. Alert / display / log
    handleAlert(isSeizure);
    updateDisplay(accel, gyro, isSeizure);
    logCSV(accel, gyro, isSeizure);
}

// ─── SENSOR INIT ─────────────────────────────────────────────────────────────
bool initMPU6050() {
    // Check that the device responds
    Wire.beginTransmission(MPU6050_ADDR);
    if (Wire.endTransmission() != 0) return false;

    // Wake up (clear sleep bit)
    Wire.beginTransmission(MPU6050_ADDR);
    Wire.write(PWR_MGMT_1);
    Wire.write(0x00);
    Wire.endTransmission(true);
    delay(100);
    return true;
}

// ─── READ SENSORS ────────────────────────────────────────────────────────────
void readSensors(float &accelMag, float &gyroMag) {
    // Accelerometer (registers 0x3B–0x40)
    int16_t ax = readWord(ACCEL_XOUT_H);
    int16_t ay = readWord(ACCEL_XOUT_H + 2);
    int16_t az = readWord(ACCEL_XOUT_H + 4);

    float gx = ax / ACCEL_SCALE;
    float gy = ay / ACCEL_SCALE;
    float gz = az / ACCEL_SCALE;
    accelMag = sqrt(gx*gx + gy*gy + gz*gz);

    // Gyroscope (registers 0x43–0x48)
    int16_t gxRaw = readWord(GYRO_XOUT_H);
    int16_t gyRaw = readWord(GYRO_XOUT_H + 2);
    int16_t gzRaw = readWord(GYRO_XOUT_H + 4);

    float wx = gxRaw / GYRO_SCALE;
    float wy = gyRaw / GYRO_SCALE;
    float wz = gzRaw / GYRO_SCALE;
    gyroMag = sqrt(wx*wx + wy*wy + wz*wz);
}

// Read a signed 16-bit word from two consecutive I2C registers
int16_t readWord(uint8_t reg) {
    Wire.beginTransmission(MPU6050_ADDR);
    Wire.write(reg);
    Wire.endTransmission(false);
    Wire.requestFrom((uint8_t)MPU6050_ADDR, (uint8_t)2, (uint8_t)true);
    int16_t val = ((int16_t)Wire.read() << 8) | Wire.read();
    return val;
}

// ─── MOVING AVERAGE ──────────────────────────────────────────────────────────
float movingAverage(float *buf, float newVal) {
    buf[bufIdx] = newVal;
    float sum = 0;
    uint8_t count = bufFull ? FILTER_WINDOW : (bufIdx + 1);
    for (uint8_t i = 0; i < count; i++) sum += buf[i];

    // Advance shared index (both buffers step together in loop)
    // Note: bufIdx and bufFull are advanced once per loop() call; this
    // function is called twice so we use a local approach via pointer offset.
    // See movingAverageStep() called at end of loop.
    return sum / count;
}

// Called once per sample to advance the ring-buffer pointer
inline void movingAverageStep() {
    bufIdx = (bufIdx + 1) % FILTER_WINDOW;
    if (bufIdx == 0) bufFull = true;
}

// ─── SEIZURE DETECTION ───────────────────────────────────────────────────────
bool detectSeizure(float accel, float gyro) {
    bool overThreshold = (accel > ACCEL_THRESHOLD) && (gyro > GYRO_THRESHOLD);

    if (overThreshold) {
        if (!aboveThreshold) {
            aboveThreshold    = true;
            thresholdEntryMs  = millis();
        }
        if ((millis() - thresholdEntryMs) >= SEIZURE_DURATION_MS) {
            seizureActive = true;
        }
    } else {
        aboveThreshold = false;
        seizureActive  = false;
    }

    movingAverageStep();
    return seizureActive;
}

// ─── ALERT HANDLING ──────────────────────────────────────────────────────────
void handleAlert(bool isSeizure) {
    if (isSeizure) {
        digitalWrite(PIN_LED_RED,   HIGH);
        digitalWrite(PIN_LED_GREEN, LOW);
        tone(PIN_BUZZER, BUZZER_FREQ_HZ, BUZZER_DURATION_MS);
    } else {
        digitalWrite(PIN_LED_RED,   LOW);
        digitalWrite(PIN_LED_GREEN, HIGH);
        noTone(PIN_BUZZER);
    }
}

// ─── LCD DISPLAY ─────────────────────────────────────────────────────────────
void updateDisplay(float accel, float gyro, bool isSeizure) {
    lcd.setCursor(0, 0);
    lcd.print(F("A:"));
    lcd.print(accel, 2);
    lcd.print(F("g G:"));
    // Pad to clear old chars
    if (gyro < 100) lcd.print(' ');
    lcd.print((int)gyro);

    lcd.setCursor(0, 1);
    if (isSeizure) {
        lcd.print(F("!! SEIZURE !!   "));
    } else if (aboveThreshold) {
        lcd.print(F("WARNING...      "));
    } else {
        lcd.print(F("Status: NORMAL  "));
    }
}

// ─── CSV SERIAL LOG ──────────────────────────────────────────────────────────
void logCSV(float accel, float gyro, bool isSeizure) {
    Serial.print(millis());
    Serial.print(',');
    Serial.print(accel, 3);
    Serial.print(',');
    Serial.print(gyro, 1);
    Serial.print(',');
    Serial.println(isSeizure ? F("SEIZURE") : (aboveThreshold ? F("WARNING") : F("NORMAL")));
}
