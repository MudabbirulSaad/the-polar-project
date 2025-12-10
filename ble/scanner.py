"""
BLE Device Scanner
Handles scanning and discovery of Polar heart rate devices
"""

import asyncio
import logging
from typing import Optional, List
from bleak import BleakScanner
from bleak.backends.device import BLEDevice

from config import settings
from utils import format_device_info, log_separator


class BLEScanner:
    """Scanner for discovering Polar BLE devices"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize scanner
        
        Args:
            logger: Logger instance for debug output
        """
        self.logger = logger or logging.getLogger(__name__)
        self.discovered_devices: List[BLEDevice] = []
        self.device_rssi: dict[str, int] = {}  # Store RSSI by device address
    
    def _is_polar_device(self, device: BLEDevice) -> bool:
        """
        Check if device matches Polar name patterns
        
        Args:
            device: BLE device to check
            
        Returns:
            True if device matches Polar patterns
        """
        if not device.name:
            return False
        
        device_name = device.name.upper()
        for pattern in settings.POLAR_DEVICE_NAME_PATTERNS:
            if pattern.upper() in device_name:
                self.logger.debug(f"Device '{device.name}' matches pattern '{pattern}'")
                return True
        
        return False
    
    def get_device_rssi(self, device: BLEDevice) -> int:
        """Get RSSI for a device from cache"""
        return self.device_rssi.get(device.address, -100)
    
    async def scan(self, timeout: Optional[float] = None) -> List[BLEDevice]:
        """
        Scan for Polar BLE devices
        
        Args:
            timeout: Scan timeout in seconds (uses config default if None)
            
        Returns:
            List of discovered Polar devices
        """
        timeout = timeout or settings.SCAN_TIMEOUT_SECONDS
        
        self.logger.info(f"Starting BLE scan (timeout: {timeout}s)...")
        self.logger.info("Make sure your Polar device is in pairing mode")
        log_separator(self.logger, "-", 60)
        
        try:
            # Discover all BLE devices
            self.logger.debug("Scanning for all BLE devices...")
            devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
            
            self.logger.info(f"Found {len(devices)} BLE device(s) total")
            
            # Filter for Polar devices
            polar_devices = []
            for address, (device, adv_data) in devices.items():
                rssi = adv_data.rssi if hasattr(adv_data, 'rssi') else (device.rssi if hasattr(device, 'rssi') else -100)
                
                self.logger.debug(
                    f"Device: {device.name or 'Unknown'} ({device.address}) "
                    f"RSSI: {rssi} dBm"
                )
                
                if self._is_polar_device(device):
                    # Store RSSI in our dictionary
                    self.device_rssi[device.address] = rssi
                    polar_devices.append(device)
                    self.logger.info(
                        f"[OK] Found Polar device: {format_device_info(device.name, device.address, rssi)}"
                    )
            
            self.discovered_devices = polar_devices
            
            log_separator(self.logger, "-", 60)
            if polar_devices:
                self.logger.info(f"Scan complete: {len(polar_devices)} Polar device(s) found")
            else:
                self.logger.warning("No Polar devices found!")
                self.logger.warning("Please ensure:")
                self.logger.warning("  1. Device is charged and turned on")
                self.logger.warning("  2. Device is in pairing mode (reset button while charging)")
                self.logger.warning("  3. Device is within 2-3 meters")
                self.logger.warning("  4. No other device is connected to it")
            
            return polar_devices
            
        except Exception as e:
            self.logger.error(f"Error during BLE scan: {e}", exc_info=True)
            self.logger.error("Common causes:")
            self.logger.error("  - Bluetooth adapter not found or disabled")
            self.logger.error("  - Insufficient permissions (try: sudo or add user to 'bluetooth' group)")
            self.logger.error("  - Bluetooth service not running (check: systemctl status bluetooth)")
            raise
    
    async def scan_with_retry(self, max_attempts: Optional[int] = None) -> List[BLEDevice]:
        """
        Scan for devices with retry logic
        
        Args:
            max_attempts: Maximum retry attempts (uses config default if None)
            
        Returns:
            List of discovered Polar devices
        """
        max_attempts = max_attempts or settings.SCAN_RETRY_ATTEMPTS
        
        for attempt in range(1, max_attempts + 1):
            self.logger.info(f"Scan attempt {attempt}/{max_attempts}")
            
            try:
                devices = await self.scan()
                if devices:
                    return devices
                
                # No devices found, retry if attempts remaining
                if attempt < max_attempts:
                    self.logger.info(f"Retrying in {settings.SCAN_RETRY_DELAY_SECONDS}s...")
                    await asyncio.sleep(settings.SCAN_RETRY_DELAY_SECONDS)
                    
            except Exception as e:
                self.logger.error(f"Scan attempt {attempt} failed: {e}")
                if attempt < max_attempts:
                    self.logger.info(f"Retrying in {settings.SCAN_RETRY_DELAY_SECONDS}s...")
                    await asyncio.sleep(settings.SCAN_RETRY_DELAY_SECONDS)
                else:
                    raise
        
        return []
    
    def select_device(self, devices: Optional[List[BLEDevice]] = None) -> Optional[BLEDevice]:
        """
        Select a device from discovered devices
        
        Args:
            devices: List of devices (uses discovered_devices if None)
            
        Returns:
            Selected device or None
        """
        devices = devices or self.discovered_devices
        
        if not devices:
            self.logger.error("No devices to select from")
            return None
        
        if len(devices) == 1:
            device = devices[0]
            self.logger.info(f"Auto-selecting only device: {device.name} ({device.address})")
            return device
        
        # Multiple devices - let user choose
        self.logger.info("Multiple Polar devices found:")
        for idx, device in enumerate(devices, 1):
            rssi = self.get_device_rssi(device)
            self.logger.info(f"  {idx}. {format_device_info(device.name, device.address, rssi)}")
        
        # For now, auto-select the device with strongest signal
        best_device = max(devices, key=lambda d: self.get_device_rssi(d))
        self.logger.info(f"Auto-selecting device with strongest signal: {best_device.name}")
        return best_device
