"""
Data formatting utilities for the Polar BLE Monitor
"""

from datetime import datetime
from typing import Optional

try:
    from colorama import Fore, Style
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    class Fore:
        RED = GREEN = YELLOW = BLUE = CYAN = WHITE = MAGENTA = ""
    class Style:
        BRIGHT = RESET_ALL = ""

from config import settings


def format_heart_rate(bpm: int, colorize: bool = True) -> str:
    """
    Format heart rate value with optional color coding
    
    Args:
        bpm: Heart rate in beats per minute
        colorize: Whether to add color codes
        
    Returns:
        Formatted heart rate string
    """
    if not colorize or not COLORAMA_AVAILABLE:
        return f"{bpm} BPM"
    
    # Color code based on heart rate zones (simplified)
    if bpm < 60:
        color = Fore.CYAN  # Resting
    elif bpm < 100:
        color = Fore.GREEN  # Light
    elif bpm < 140:
        color = Fore.YELLOW  # Moderate
    elif bpm < 170:
        color = Fore.MAGENTA  # Hard
    else:
        color = Fore.RED  # Maximum
    
    return f"{color}{Style.BRIGHT}{bpm} BPM{Style.RESET_ALL}"


def format_rssi(rssi: int, colorize: bool = True) -> str:
    """
    Format RSSI (signal strength) with quality indicator
    
    Args:
        rssi: Signal strength in dBm
        colorize: Whether to add color codes
        
    Returns:
        Formatted RSSI string with quality indicator
    """
    if rssi >= settings.RSSI_EXCELLENT:
        quality = "Excellent"
        color = Fore.GREEN
    elif rssi >= settings.RSSI_GOOD:
        quality = "Good"
        color = Fore.GREEN
    elif rssi >= settings.RSSI_FAIR:
        quality = "Fair"
        color = Fore.YELLOW
    elif rssi >= settings.RSSI_POOR:
        quality = "Poor"
        color = Fore.MAGENTA
    else:
        quality = "Very Poor"
        color = Fore.RED
    
    if colorize and COLORAMA_AVAILABLE:
        return f"{color}{rssi} dBm ({quality}){Style.RESET_ALL}"
    return f"{rssi} dBm ({quality})"


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """
    Format timestamp for display
    
    Args:
        dt: Datetime object, uses current time if None
        
    Returns:
        Formatted timestamp string
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime(settings.LOG_DATE_FORMAT)


def format_hex_data(data: bytes, bytes_per_line: int = 16) -> str:
    """
    Format binary data as hexdump for debugging
    
    Args:
        data: Binary data to format
        bytes_per_line: Number of bytes per line
        
    Returns:
        Formatted hex dump string
    """
    lines = []
    for i in range(0, len(data), bytes_per_line):
        chunk = data[i:i + bytes_per_line]
        hex_part = ' '.join(f'{b:02x}' for b in chunk)
        ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        lines.append(f"{i:04x}  {hex_part:<{bytes_per_line*3}}  |{ascii_part}|")
    return '\n'.join(lines)


def format_device_info(name: str, address: str, rssi: int, colorize: bool = True) -> str:
    """
    Format device information for display
    
    Args:
        name: Device name
        address: Device MAC address
        rssi: Signal strength
        colorize: Whether to add color codes
        
    Returns:
        Formatted device info string
    """
    rssi_str = format_rssi(rssi, colorize)
    if colorize and COLORAMA_AVAILABLE:
        return f"{Fore.CYAN}{name}{Style.RESET_ALL} ({address}) - Signal: {rssi_str}"
    return f"{name} ({address}) - Signal: {rssi_str}"


def format_rr_intervals(rr_intervals: list[int]) -> str:
    """
    Format RR intervals for display
    
    Args:
        rr_intervals: List of RR intervals in milliseconds
        
    Returns:
        Formatted RR intervals string
    """
    if not rr_intervals:
        return "No RR intervals"
    return f"RR: {', '.join(str(rr) for rr in rr_intervals)} ms"


def format_battery_level(level: int, colorize: bool = True) -> str:
    """
    Format battery level with color coding
    
    Args:
        level: Battery level percentage (0-100)
        colorize: Whether to add color codes
        
    Returns:
        Formatted battery level string
    """
    if not colorize or not COLORAMA_AVAILABLE:
        return f"{level}%"
    
    if level > 60:
        color = Fore.GREEN
    elif level > 30:
        color = Fore.YELLOW
    elif level > 15:
        color = Fore.MAGENTA
    else:
        color = Fore.RED
    
    return f"{color}{level}%{Style.RESET_ALL}"
