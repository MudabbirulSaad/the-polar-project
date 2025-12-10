"""
BLE Heart Rate Data Parser
Implements parsing of BLE Heart Rate Measurement characteristic data
according to the Bluetooth SIG specification
"""

from dataclasses import dataclass
from typing import Optional
import logging

from config import settings
from utils import format_hex_data


@dataclass
class HeartRateData:
    """Data class to hold parsed heart rate measurement"""
    heart_rate: int
    rr_intervals: list[int]
    energy_expended: Optional[int] = None
    sensor_contact_detected: bool = False
    timestamp: Optional[str] = None
    raw_data: Optional[bytes] = None


class HeartRateParser:
    """Parser for BLE Heart Rate Measurement characteristic (0x2A37)"""
    
    # Flag bits according to Bluetooth Heart Rate Service specification
    FLAG_HR_VALUE_16BIT = 0x01
    FLAG_SENSOR_CONTACT_DETECTED = 0x02
    FLAG_SENSOR_CONTACT_SUPPORTED = 0x04
    FLAG_ENERGY_EXPENDED_PRESENT = 0x08
    FLAG_RR_INTERVAL_PRESENT = 0x10
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize parser
        
        Args:
            logger: Logger instance for debug output
        """
        self.logger = logger or logging.getLogger(__name__)
    
    def parse(self, data: bytes) -> Optional[HeartRateData]:
        """
        Parse heart rate measurement data
        
        Args:
            data: Raw bytes from BLE Heart Rate Measurement characteristic
            
        Returns:
            HeartRateData object or None if parsing fails
        """
        if not data or len(data) < 2:
            self.logger.error(f"Invalid data length: {len(data) if data else 0} bytes")
            return None
        
        try:
            # Log raw data if enabled
            if settings.SHOW_RAW_DATA:
                self.logger.debug(f"Raw heart rate data ({len(data)} bytes):")
                self.logger.debug(f"\n{format_hex_data(data)}")
            
            # Parse flags (first byte)
            flags = data[0]
            self.logger.debug(f"Flags byte: 0x{flags:02x} = {flags:08b}b")
            
            offset = 1
            
            # Parse heart rate value (8-bit or 16-bit)
            if flags & self.FLAG_HR_VALUE_16BIT:
                if len(data) < offset + 2:
                    self.logger.error("Insufficient data for 16-bit heart rate")
                    return None
                heart_rate = int.from_bytes(data[offset:offset+2], byteorder='little')
                offset += 2
                self.logger.debug(f"Heart rate (16-bit): {heart_rate} BPM")
            else:
                heart_rate = data[offset]
                offset += 1
                self.logger.debug(f"Heart rate (8-bit): {heart_rate} BPM")
            
            # Validate heart rate
            if not (settings.MIN_VALID_HEART_RATE <= heart_rate <= settings.MAX_VALID_HEART_RATE):
                self.logger.warning(
                    f"Heart rate {heart_rate} BPM outside valid range "
                    f"({settings.MIN_VALID_HEART_RATE}-{settings.MAX_VALID_HEART_RATE})"
                )
            
            # Check sensor contact status
            sensor_contact_detected = False
            if flags & self.FLAG_SENSOR_CONTACT_SUPPORTED:
                sensor_contact_detected = bool(flags & self.FLAG_SENSOR_CONTACT_DETECTED)
                contact_status = "detected" if sensor_contact_detected else "NOT detected"
                self.logger.debug(f"Sensor contact: {contact_status}")
            
            # Parse energy expended (optional)
            energy_expended = None
            if flags & self.FLAG_ENERGY_EXPENDED_PRESENT:
                if len(data) >= offset + 2:
                    energy_expended = int.from_bytes(data[offset:offset+2], byteorder='little')
                    offset += 2
                    self.logger.debug(f"Energy expended: {energy_expended} kJ")
                else:
                    self.logger.warning("Energy expended flag set but insufficient data")
            
            # Parse RR intervals (optional, multiple values possible)
            rr_intervals = []
            if flags & self.FLAG_RR_INTERVAL_PRESENT:
                while offset + 1 < len(data):
                    rr_value = int.from_bytes(data[offset:offset+2], byteorder='little')
                    # RR interval is in 1/1024 second units, convert to milliseconds
                    rr_ms = int((rr_value / 1024.0) * 1000)
                    rr_intervals.append(rr_ms)
                    offset += 2
                
                if rr_intervals:
                    self.logger.debug(f"RR intervals: {rr_intervals} ms")
            
            # Create and return data object
            return HeartRateData(
                heart_rate=heart_rate,
                rr_intervals=rr_intervals,
                energy_expended=energy_expended,
                sensor_contact_detected=sensor_contact_detected,
                raw_data=data if settings.SHOW_RAW_DATA else None
            )
            
        except Exception as e:
            self.logger.error(f"Error parsing heart rate data: {e}", exc_info=True)
            return None
    
    def validate_data(self, hr_data: HeartRateData) -> tuple[bool, str]:
        """
        Validate parsed heart rate data
        
        Args:
            hr_data: Parsed HeartRateData object
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not hr_data:
            return False, "No data"
        
        if not (settings.MIN_VALID_HEART_RATE <= hr_data.heart_rate <= settings.MAX_VALID_HEART_RATE):
            return False, f"Heart rate {hr_data.heart_rate} out of range"
        
        return True, "Valid"
