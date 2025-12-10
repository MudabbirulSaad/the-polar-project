"""
Configuration settings for Polar BLE Heart Rate Monitor
All configurable parameters are centralized here for easy modification
"""

# BLE Service and Characteristic UUIDs (Standard Bluetooth SIG)
HEART_RATE_SERVICE_UUID = "0000180d-0000-1000-8000-00805f9b34fb"
HEART_RATE_MEASUREMENT_CHAR_UUID = "00002a37-0000-1000-8000-00805f9b34fb"
BATTERY_SERVICE_UUID = "0000180f-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL_CHAR_UUID = "00002a19-0000-1000-8000-00805f9b34fb"
DEVICE_INFO_SERVICE_UUID = "0000180a-0000-1000-8000-00805f9b34fb"

# Device Detection Patterns
POLAR_DEVICE_NAME_PATTERNS = [
    "Polar",
    "H10",
    "H9",
    "OH1",
    "Verity Sense",
]

# Scan Settings
SCAN_TIMEOUT_SECONDS = 10.0
SCAN_RETRY_ATTEMPTS = 3
SCAN_RETRY_DELAY_SECONDS = 2.0

# Connection Settings
CONNECTION_TIMEOUT_SECONDS = 15.0
CONNECTION_RETRY_ATTEMPTS = 3
CONNECTION_RETRY_DELAY_SECONDS = 3.0
DISCONNECT_TIMEOUT_SECONDS = 5.0

# Heart Rate Validation
MIN_VALID_HEART_RATE = 30
MAX_VALID_HEART_RATE = 250

# Signal Strength (RSSI) Thresholds
RSSI_EXCELLENT = -50
RSSI_GOOD = -60
RSSI_FAIR = -70
RSSI_POOR = -80

# Logging Configuration
LOG_LEVEL = "DEBUG"  # DEBUG, INFO, WARNING, ERROR
LOG_TO_FILE = True
LOG_FILE_PATH = "polar_monitor.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Display Settings
SHOW_TIMESTAMP = True
SHOW_RAW_DATA = True  # Show hex dump of raw BLE data for debugging
COLORIZE_OUTPUT = True
HEART_RATE_UPDATE_INTERVAL = 1.0  # seconds (informational, actual rate depends on device)

# Data Collection
COLLECT_RR_INTERVALS = True  # For heart rate variability analysis
COLLECT_ENERGY_EXPENDED = True  # If supported by device
