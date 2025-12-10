"""
Polar Heart Rate Monitor - Real-time BLE Data Extraction
Main entry point for the application
"""

import asyncio
import signal
import sys
from datetime import datetime

from ble import BLEScanner, BLEConnector, HeartRateParser
from utils import setup_logger, log_header, format_heart_rate, format_timestamp, format_rr_intervals
from config import settings


class PolarMonitor:
    """Main application class for monitoring Polar heart rate devices"""
    
    def __init__(self):
        """Initialize the monitor application"""
        self.logger = setup_logger("PolarMonitor")
        self.scanner = BLEScanner(self.logger)
        self.connector = BLEConnector(self.logger)
        self.parser = HeartRateParser(self.logger)
        self.running = False
        self.heart_rate_count = 0
        self.last_heart_rate = None
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(sig, frame):
            self.logger.info("\n\n Interrupt received, shutting down gracefully...")
            self.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def _heart_rate_callback(self, sender: int, data: bytearray):
        """
        Callback for heart rate notifications
        
        Args:
            sender: Characteristic handle
            data: Raw heart rate data
        """
        try:
            self.logger.debug(f"[CALLBACK] Triggered - Sender: {sender}, Data length: {len(data)} bytes")
            
            # Parse the data
            hr_data = self.parser.parse(bytes(data))
            
            if hr_data:
                self.heart_rate_count += 1
                self.last_heart_rate = hr_data.heart_rate
                
                # Format and display
                timestamp = format_timestamp() if settings.SHOW_TIMESTAMP else ""
                hr_formatted = format_heart_rate(hr_data.heart_rate, settings.COLORIZE_OUTPUT)
                
                output_parts = []
                if timestamp:
                    output_parts.append(f"[{timestamp}]")
                output_parts.append(f"Heart Rate: {hr_formatted}")
                
                # Add sensor contact status
                if hr_data.sensor_contact_detected:
                    output_parts.append("| Contact: YES")
                else:
                    output_parts.append("| Contact: NO")
                
                # Add RR intervals if present
                if hr_data.rr_intervals and settings.COLLECT_RR_INTERVALS:
                    rr_str = format_rr_intervals(hr_data.rr_intervals)
                    output_parts.append(f"| {rr_str}")
                
                # Add energy expended if present
                if hr_data.energy_expended is not None and settings.COLLECT_ENERGY_EXPENDED:
                    output_parts.append(f"| Energy: {hr_data.energy_expended} kJ")
                
                # Log the complete message
                self.logger.info(" ".join(output_parts))
                
                # Validate data
                is_valid, msg = self.parser.validate_data(hr_data)
                if not is_valid:
                    self.logger.warning(f" Data validation: {msg}")
            
            else:
                self.logger.error("Failed to parse heart rate data")
                
        except Exception as e:
            self.logger.error(f"Error in heart rate callback: {e}", exc_info=True)
    
    async def run(self):
        """Main application loop"""
        self.running = True
        self._setup_signal_handlers()
        
        # Display header
        log_header(self.logger, "POLAR HEART RATE MONITOR")
        self.logger.info("Real-time BLE Data Extraction Tool")
        self.logger.info("")
        self.logger.info(f"Configuration:")
        self.logger.info(f"  Scan timeout: {settings.SCAN_TIMEOUT_SECONDS}s")
        self.logger.info(f"  Connection timeout: {settings.CONNECTION_TIMEOUT_SECONDS}s")
        self.logger.info(f"  Log level: {settings.LOG_LEVEL}")
        if settings.LOG_TO_FILE:
            self.logger.info(f"  Log file: {settings.LOG_FILE_PATH}")
        self.logger.info("")
        
        try:
            # Step 1: Scan for devices
            self.logger.info("STEP 1: Scanning for Polar devices...")
            self.logger.info("=" * 70)
            devices = await self.scanner.scan_with_retry()
            
            if not devices:
                self.logger.error("\n[ERROR] No Polar devices found!")
                self.logger.error("\n[TROUBLESHOOTING] Checklist:")
                self.logger.error("  - Is the device charged? (>20%)")
                self.logger.error("  - Is the device in pairing mode?")
                self.logger.error("     - Reset: Press button while charging")
                self.logger.error("     - LED should be blinking")
                self.logger.error("  - Is the device close to PC? (< 3 meters)")
                self.logger.error("  - Is Bluetooth enabled on PC?")
                self.logger.error("     - Linux: systemctl status bluetooth")
                self.logger.error("  - Do you have permissions?")
                self.logger.error("     - Try: sudo $(which python) main.py")
                self.logger.error("     - Or add user to bluetooth group")
                return 1
            
            # Step 2: Select device
            device = self.scanner.select_device(devices)
            if not device:
                self.logger.error("No device selected")
                return 1
            
            self.logger.info(f"\n[OK] Selected device: {device.name} ({device.address})")
            
            # Try to read battery if possible (after connection)
            self.logger.info("")
            
            # Step 3: Connect to device
            self.logger.info("\nSTEP 2: Connecting to device...")
            self.logger.info("=" * 70)
            
            if not await self.connector.connect_with_retry(device):
                self.logger.error("\n[ERROR] Failed to connect to device!")
                self.logger.error("\n[TROUBLESHOOTING]:")
                self.logger.error("  1. Device may be connected to another device (phone/watch)")
                self.logger.error("     - Disconnect from other devices first")
                self.logger.error("  2. Try resetting the device")
                self.logger.error("  3. Move closer to the device")
                self.logger.error("  4. Check Bluetooth adapter: hciconfig")
                return 1
            
            # Try to read battery level
            battery = await self.connector.read_battery_level()
            if battery is not None:
                from utils import format_battery_level
                self.logger.info(f"Battery level: {format_battery_level(battery, settings.COLORIZE_OUTPUT)}")
            
            # Try to read device model information
            try:
                model_data = await self.connector.client.read_gatt_char("00002a24-0000-1000-8000-00805f9b34fb")
                model = model_data.decode('utf-8').strip('\x00')
                self.logger.info(f" Device Model: {model}")
            except:
                pass
            
            # TEST: Try to read heart rate characteristic directly
            self.logger.info("")
            hr_test_data = await self.connector.try_read_heart_rate()
            if hr_test_data:
                self.logger.warning("  Heart rate characteristic supports READ!")
                self.logger.warning(f"   Data: {hr_test_data.hex()}")
                # Try to parse it
                test_hr = self.parser.parse(hr_test_data)
                if test_hr:
                    self.logger.info(f"   Parsed HR from READ: {test_hr.heart_rate} BPM")
            
            # Try to enable Polar measurement mode
            self.logger.info("")
            await self.connector.enable_polar_measurement()
            
            # Step 4: Subscribe to heart rate
            self.logger.info("\nSTEP 3: Subscribing to heart rate data...")
            self.logger.info("=" * 70)
            
            if not await self.connector.subscribe_to_heart_rate(self._heart_rate_callback):
                self.logger.error("\n[ERROR] Failed to subscribe to heart rate notifications!")
                self.logger.error("\n[DEBUGGING]:")
                self.logger.error("  Review the service enumeration above")
                self.logger.error("  The expected UUIDs might not match")
                await self.connector.disconnect()
                return 1
            
            # Step 5: Monitor heart rate
            self.logger.info("\n" + "=" * 70)
            self.logger.info(" MONITORING HEART RATE - Press Ctrl+C to stop")
            self.logger.info("=" * 70)
            self.logger.info("  IMPORTANT: Device must be worn on your body to generate heart rate data")
            self.logger.info("  If you're not wearing it, you won't see any readings")
            self.logger.info("")
            
            # Keep running until interrupted
            wait_time = 0
            reminder_interval = 5  # Remind every 5 seconds
            
            while self.running and self.connector.is_connected:
                await asyncio.sleep(1)
                wait_time += 1
                
                # Periodic reminder if no data received
                if wait_time % reminder_interval == 0 and self.heart_rate_count == 0:
                    self.logger.info(f"[WAITING] Heart rate data... ({wait_time}s elapsed)")
                    self.logger.info("   NOTE: Ensure device is worn on body and in contact with skin")
            
            # Cleanup
            self.logger.info("\n" + "=" * 70)
            self.logger.info(" SESSION SUMMARY")
            self.logger.info("=" * 70)
            self.logger.info(f"Total heart rate readings: {self.heart_rate_count}")
            if self.last_heart_rate:
                self.logger.info(f"Last heart rate: {self.last_heart_rate} BPM")
            
            await self.connector.unsubscribe_from_heart_rate()
            await self.connector.disconnect()
            
            self.logger.info("\n Session ended successfully")
            return 0
            
        except KeyboardInterrupt:
            self.logger.info("\n\nInterrupted by user")
            return 0
            
        except Exception as e:
            self.logger.error(f"\n[ERROR] Unexpected error: {e}", exc_info=True)
            self.logger.error("\n[ERROR] Context:")
            self.logger.error("  Please report this error with the full log above")
            return 1
        
        finally:
            # Ensure cleanup
            if self.connector.is_connected:
                await self.connector.disconnect()


async def main():
    """Main entry point"""
    monitor = PolarMonitor()
    exit_code = await monitor.run()
    sys.exit(exit_code)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nExiting...")
        sys.exit(0)
