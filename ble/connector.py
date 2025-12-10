"""
BLE Connection Manager
Handles connecting to devices and managing BLE operations
"""

import asyncio
import logging
from typing import Optional, Callable
from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError

from config import settings
from utils import log_separator, format_hex_data


class BLEConnector:
    """Manager for BLE connections and operations"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize connector
        
        Args:
            logger: Logger instance for debug output
        """
        self.logger = logger or logging.getLogger(__name__)
        self.client: Optional[BleakClient] = None
        self.device: Optional[BLEDevice] = None
        self.is_connected = False
    
    async def connect(self, device: BLEDevice, timeout: Optional[float] = None) -> bool:
        """
        Connect to a BLE device
        
        Args:
            device: BLE device to connect to
            timeout: Connection timeout (uses config default if None)
            
        Returns:
            True if connected successfully
        """
        timeout = timeout or settings.CONNECTION_TIMEOUT_SECONDS
        self.device = device
        
        self.logger.info("=" * 70)
        self.logger.info(f"Attempting to connect to: {device.name} ({device.address})")
        self.logger.info(f"Timeout: {timeout}s")
        self.logger.info("=" * 70)
        
        try:
            self.client = BleakClient(device.address, timeout=timeout)
            await self.client.connect()
            self.is_connected = True
            
            self.logger.info(f"[OK] Successfully connected to {device.name}")
            self.logger.info(f"[OK] Connection established: {self.client.is_connected}")
            
            # Enumerate all services and characteristics for debugging
            await self._enumerate_services()
            
            return True
            
        except BleakError as e:
            self.logger.error(f"[ERROR] BLE connection error: {e}")
            self.logger.error("Possible causes:")
            self.logger.error("  - Device went out of range")
            self.logger.error("  - Device is already connected to another device")
            self.logger.error("  - Device requires pairing/bonding first")
            self.logger.error("  - Bluetooth interference")
            return False
            
        except asyncio.TimeoutError:
            self.logger.error(f"[ERROR] Connection timeout after {timeout}s")
            self.logger.error("Troubleshooting:")
            self.logger.error("  - Move device closer to PC")
            self.logger.error("  - Reset device (button while charging)")
            self.logger.error("  - Check if device is in pairing mode")
            return False
            
        except Exception as e:
            self.logger.error(f"[ERROR] Unexpected error during connection: {e}", exc_info=True)
            return False
    
    async def connect_with_retry(self, device: BLEDevice, max_attempts: Optional[int] = None) -> bool:
        """
        Connect to device with retry logic
        
        Args:
            device: BLE device to connect to
            max_attempts: Maximum retry attempts (uses config default if None)
            
        Returns:
            True if connected successfully
        """
        max_attempts = max_attempts or settings.CONNECTION_RETRY_ATTEMPTS
        
        for attempt in range(1, max_attempts + 1):
            self.logger.info(f"Connection attempt {attempt}/{max_attempts}")
            
            if await self.connect(device):
                return True
            
            # Failed, retry if attempts remaining
            if attempt < max_attempts:
                delay = settings.CONNECTION_RETRY_DELAY_SECONDS * attempt  # Exponential backoff
                self.logger.info(f"Retrying in {delay}s...")
                await asyncio.sleep(delay)
        
        self.logger.error(f"Failed to connect after {max_attempts} attempts")
        return False
    
    async def disconnect(self):
        """Disconnect from the device"""
        if self.client and self.is_connected:
            try:
                self.logger.info("Disconnecting from device...")
                await asyncio.wait_for(
                    self.client.disconnect(),
                    timeout=settings.DISCONNECT_TIMEOUT_SECONDS
                )
                self.is_connected = False
                self.logger.info("[OK] Disconnected successfully")
            except Exception as e:
                self.logger.error(f"Error during disconnect: {e}")
    
    async def _enumerate_services(self):
        """Enumerate all services and characteristics for debugging"""
        if not self.client or not self.client.is_connected:
            return
        
        self.logger.info("=" * 70)
        self.logger.info("DEVICE SERVICES AND CHARACTERISTICS")
        self.logger.info("=" * 70)
        
        try:
            services = self.client.services
            service_list = list(services)
            self.logger.info(f"Total services found: {len(service_list)}")
            
            for service in service_list:
                self.logger.info(f"\nService: {service.uuid}")
                self.logger.info(f"   Description: {service.description}")
                
                char_list = list(service.characteristics)
                self.logger.info(f"   Characteristics: {len(char_list)}")
                
                for char in char_list:
                    properties = ", ".join(char.properties)
                    self.logger.info(f"   ├─ Characteristic: {char.uuid}")
                    self.logger.info(f"   │  Description: {char.description}")
                    self.logger.info(f"   │  Properties: {properties}")
                    self.logger.info(f"   │  Handle: {char.handle}")
                    
                    # Highlight if this is the heart rate characteristic
                    if char.uuid.lower() == settings.HEART_RATE_MEASUREMENT_CHAR_UUID.lower():
                        self.logger.info(f"   │   THIS IS THE HEART RATE MEASUREMENT CHARACTERISTIC!")
                        self.logger.info(f"   │   Can notify: {'notify' in char.properties}")
            
            log_separator(self.logger, "=", 70)
            
            # Validate presence of expected heart rate service
            await self._validate_heart_rate_service()
            
        except Exception as e:
            self.logger.error(f"Error enumerating services: {e}", exc_info=True)
    
    async def _validate_heart_rate_service(self):
        """Validate that the device has the expected Heart Rate service"""
        if not self.client:
            return
        
        self.logger.info("\n[VALIDATING] Heart Rate Service...")
        log_separator(self.logger, "-", 70)
        
        # Check for Heart Rate Service
        hr_service_found = False
        hr_char_found = False
        
        for service in self.client.services:
            if service.uuid.lower() == settings.HEART_RATE_SERVICE_UUID.lower():
                hr_service_found = True
                self.logger.info(f"[OK] Heart Rate Service FOUND: {service.uuid}")
                
                # Check for Heart Rate Measurement characteristic
                for char in service.characteristics:
                    if char.uuid.lower() == settings.HEART_RATE_MEASUREMENT_CHAR_UUID.lower():
                        hr_char_found = True
                        self.logger.info(f"[OK] Heart Rate Measurement Characteristic FOUND: {char.uuid}")
                        self.logger.info(f"  Properties: {', '.join(char.properties)}")
                        
                        if "notify" not in char.properties:
                            self.logger.warning(" Warning: Characteristic does not support notifications!")
                        else:
                            self.logger.info("[OK] Characteristic supports notifications")
                break
        
        if not hr_service_found:
            self.logger.error("[ERROR] HEART RATE SERVICE NOT FOUND!")
            self.logger.error(f"  Expected UUID: {settings.HEART_RATE_SERVICE_UUID}")
            self.logger.error("\n[DEBUGGING] Guidance:")
            self.logger.error("  1. This might not be a heart rate monitor device")
            self.logger.error("  2. Device may require pairing/authentication first")
            self.logger.error("  3. Check the device manual for correct BLE services")
            self.logger.error("  4. Try using a BLE scanner app to verify device capabilities")
            self.logger.error("\n  Available services are listed above ")
            
        elif not hr_char_found:
            self.logger.error("[ERROR] HEART RATE MEASUREMENT CHARACTERISTIC NOT FOUND!")
            self.logger.error(f"  Expected UUID: {settings.HEART_RATE_MEASUREMENT_CHAR_UUID}")
            self.logger.error("\n[DEBUGGING] Guidance:")
            self.logger.error("  1. Service exists but characteristic is missing")
            self.logger.error("  2. Device may have a non-standard implementation")
            self.logger.error("  3. Check device firmware version")
            self.logger.error("\n  Available characteristics are listed above ")
        
        log_separator(self.logger, "=", 70)
    
    async def subscribe_to_heart_rate(self, callback: Callable[[int, bytearray], None]) -> bool:
        """
        Subscribe to heart rate notifications
        
        Args:
            callback: Async callback function to handle notifications
            
        Returns:
            True if subscription successful
        """
        if not self.client or not self.client.is_connected:
            self.logger.error("Cannot subscribe: Not connected")
            return False
        
        self.logger.info("\n Setting up heart rate notifications...")
        log_separator(self.logger, "-", 70)
        
        try:
            # Verify characteristic exists
            char_uuid = settings.HEART_RATE_MEASUREMENT_CHAR_UUID
            
            # Check if characteristic exists and supports notifications
            char_found = False
            char_can_notify = False
            for service in self.client.services:
                for char in service.characteristics:
                    if char.uuid.lower() == char_uuid.lower():
                        char_found = True
                        char_can_notify = "notify" in char.properties
                        self.logger.debug(f"Found characteristic with properties: {char.properties}")
                        break
                if char_found:
                    break
            
            if not char_found:
                self.logger.error(f"[ERROR] Cannot find characteristic: {char_uuid}")
                self.logger.error("  Please review the service enumeration above")
                return False
            
            if not char_can_notify:
                self.logger.error(f"[ERROR] Characteristic does not support notifications!")
                self.logger.error(f"  This characteristic cannot send real-time data")
                return False
            
            # Subscribe to notifications
            self.logger.info(f"Subscribing to characteristic: {char_uuid}")
            self.logger.debug(f"Callback function: {callback.__name__}")
            await self.client.start_notify(char_uuid, callback)
            
            self.logger.info("[OK] Successfully subscribed to heart rate notifications!")
            self.logger.info("[OK] Callback is set up and waiting for notifications from device...")
            self.logger.info("NOTE: Device must be worn on body to send heart rate data!")
            log_separator(self.logger, "=", 70)
            
            return True
            
        except Exception as e:
            self.logger.error(f"[ERROR] Error subscribing to notifications: {e}", exc_info=True)
            self.logger.error("\n[DEBUGGING] Guidance:")
            self.logger.error("  1. Characteristic may not support notifications")
            self.logger.error("  2. Device may require specific pairing procedure")
            self.logger.error("  3. Try disconnecting and reconnecting")
            return False
    
    async def unsubscribe_from_heart_rate(self):
        """Unsubscribe from heart rate notifications"""
        if self.client and self.client.is_connected:
            try:
                await self.client.stop_notify(settings.HEART_RATE_MEASUREMENT_CHAR_UUID)
                self.logger.info("Unsubscribed from heart rate notifications")
            except Exception as e:
                self.logger.error(f"Error unsubscribing: {e}")
    
    async def read_battery_level(self) -> Optional[int]:
        """
        Read battery level from device if available
        
        Returns:
            Battery level percentage or None
        """
        if not self.client or not self.client.is_connected:
            return None
        
        try:
            battery_data = await self.client.read_gatt_char(settings.BATTERY_LEVEL_CHAR_UUID)
            battery_level = int(battery_data[0])
            self.logger.info(f"Battery level: {battery_level}%")
            return battery_level
        except Exception as e:
            self.logger.debug(f"Could not read battery level: {e}")
            return None
    
    async def try_read_heart_rate(self) -> Optional[bytes]:
        """
        Try to read heart rate characteristic directly (some devices support read)
        
        Returns:
            Raw heart rate data if successful
        """
        if not self.client or not self.client.is_connected:
            return None
        
        try:
            self.logger.info("[TESTING] Attempting to READ heart rate characteristic directly...")
            hr_data = await self.client.read_gatt_char(settings.HEART_RATE_MEASUREMENT_CHAR_UUID)
            self.logger.info(f"[OK] Successfully read {len(hr_data)} bytes from heart rate characteristic!")
            return hr_data
        except Exception as e:
            self.logger.debug(f"Cannot read heart rate characteristic (expected - it's notify only): {e}")
            return None
    
    async def enable_polar_measurement(self) -> bool:
        """
        Try to enable Polar PMD measurement (Polar proprietary service)
        Some Polar devices require explicit start command
        
        Returns:
            True if command sent successfully
        """
        if not self.client or not self.client.is_connected:
            return False
        
        # Polar PMD Control Point characteristic
        POLAR_PMD_CP_UUID = "fb005c81-02e7-f387-1cad-8acd2d8df0c8"
        
        try:
            self.logger.info(" Attempting to enable Polar measurement mode...")
            
            # Check if Polar PMD service exists
            pmd_found = False
            for service in self.client.services:
                for char in service.characteristics:
                    if char.uuid.lower() == POLAR_PMD_CP_UUID.lower():
                        pmd_found = True
                        self.logger.info(f"[OK] Found Polar PMD Control Point: {char.uuid}")
                        break
                if pmd_found:
                    break
            
            if not pmd_found:
                self.logger.info("  Polar PMD Control Point not found (may not be needed)")
                return False
            
            # Try to read Device Information to understand device better
            try:
                model_data = await self.client.read_gatt_char("00002a24-0000-1000-8000-00805f9b34fb")
                model = model_data.decode('utf-8').strip('\x00')
                self.logger.info(f" Device Model: {model}")
            except:
                pass
            
            # For Polar devices, heart rate usually broadcasts automatically when worn
            # But we can try sending a start command (0x02 0x00 for ECG/HR measurement)
            # Common start commands:
            # 0x01 0x00 - Request ECG stream
            # 0x02 0x00 - Request HR stream  
            # However, for the standard Heart Rate Service, this usually isn't needed
            
            self.logger.info("  For Polar 360, heart rate should broadcast automatically when:")
            self.logger.info("    1. Device is worn on body with good skin contact")
            self.logger.info("    2. Device detects heartbeat (may take 10-30 seconds)")
            self.logger.info("    3. Device is in 'training' or 'active' mode")
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Could not enable Polar measurement: {e}")
            return False
