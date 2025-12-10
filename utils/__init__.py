"""Utils package initialization"""
from .logger import setup_logger, log_separator, log_header, log_dict, get_timestamp, default_logger
from .formatters import (
    format_heart_rate,
    format_rssi,
    format_timestamp,
    format_hex_data,
    format_device_info,
    format_rr_intervals,
    format_battery_level
)
