"""
config.py
Configuration for the real-time seizure monitoring dashboard.
Edit SERIAL_PORT to match your system before running dashboard.py.
"""

# ── Serial ────────────────────────────────────────────────────────────────────
SERIAL_PORT  = "COM3"       # Windows: "COM3"  |  Linux/macOS: "/dev/ttyUSB0"
SERIAL_BAUD  = 9600
SERIAL_TIMEOUT = 1.0        # seconds

# ── Display ───────────────────────────────────────────────────────────────────
WINDOW_WIDTH  = 1200        # pixels
WINDOW_HEIGHT = 800         # pixels
BUFFER_LEN    = 100         # number of data points shown in scrolling window
UPDATE_MS     = 100         # animation refresh interval (ms) → ~10 Hz

# ── Detection thresholds (mirrored from Arduino config.h) ────────────────────
ACCEL_THRESHOLD = 3.0       # g
GYRO_THRESHOLD  = 250.0     # deg/s
HR_THRESHOLD    = 120.0     # bpm
GSR_THRESHOLD   = 700.0     # raw ADC units

# ── Colours ───────────────────────────────────────────────────────────────────
COLOR_NORMAL  = "#f0f8ff"   # background when status = NORMAL
COLOR_SEIZURE = "#ffe4e4"   # background when status = SEIZURE
COLOR_WARNING = "#fff8e0"   # background when status = WARNING

PLOT_COLORS = {
    "accel": "#1f77b4",
    "gyro":  "#ff7f0e",
    "hr":    "#2ca02c",
    "gsr":   "#d62728",
}

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_DIR      = "logs"
LOG_FILENAME = "seizure_data_{timestamp}.csv"   # {timestamp} is auto-filled
