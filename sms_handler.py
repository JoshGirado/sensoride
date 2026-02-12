import serial
import time
import logging
from config import UART_CONFIG, EMERGENCY_CONTACTS

class SMSHandler:
    """Handles SMS sending via GSM module"""
    
    def __init__(self):
        self.port = UART_CONFIG['sms']['port']
        self.baudrate = UART_CONFIG['sms']['baudrate']
        self.serial_conn = None
        self.logger = logging.getLogger('SMSHandler')
    
    def connect(self):
        """Connect to SMS module"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=UART_CONFIG['sms']['timeout']
            )
            time.sleep(2)  # Wait for module initialization
            
            # Initialize GSM module
            self._send_at_command('AT')
            time.sleep(1)
            self._send_at_command('ATE0')  # Echo off
            self._send_at_command('AT+CMGF=1')  # Text mode
            
            self.logger.info("SMS module connected and initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect SMS module: {e}")
            return False
    
    def _send_at_command(self, command, timeout=2):
        """Send AT command to GSM module"""
        try:
            self.serial_conn.write(f"{command}\r\n".encode())
            time.sleep(timeout)
            
            # Read response
            response = b""
            while self.serial_conn.in_waiting > 0:
                response += self.serial_conn.read(self.serial_conn.in_waiting)
            
            return response.decode('utf-8', errors='ignore')
            
        except Exception as e:
            self.logger.error(f"AT command failed: {e}")
            return ""
    
    def send_emergency_sms(self, location_data, additional_info=""):
        """
        Send emergency SMS to all contacts
        
        Args:
            location_data: Dict with latitude/longitude
            additional_info: Additional crash info
        """
        if not self.connect():
            self.logger.error("Cannot send SMS: Module not connected")
            return False
        
        # Create emergency message
        lat = location_data.get('latitude', 0.0)
        lon = location_data.get('longitude', 0.0)
        
        message = (
            "🚨 MOTORCYCLE ACCIDENT ALERT 🚨\n\n"
            f"Emergency: Motorcycle accident detected\n"
            f"Location: https://maps.google.com/?q={lat},{lon}\n"
            f"Coordinates: {lat:.6f}, {lon:.6f}\n"
            f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        )
        
        if additional_info:
            message += f"\nAdditional Info: {additional_info}"
        
        # Send to all emergency contacts
        success_count = 0
        for contact in EMERGENCY_CONTACTS:
            try:
                # Set message text
                self._send_at_command(f'AT+CMGS="{contact}"')
                time.sleep(1)
                
                # Send message content
                self.serial_conn.write(f"{message}\x1A".encode())
                time.sleep(3)  # Wait for sending
                
                self.logger.info(f"Emergency SMS sent to {contact}")
                success_count += 1
                
            except Exception as e:
                self.logger.error(f"Failed to send SMS to {contact}: {e}")
        
        # Cleanup
        if self.serial_conn:
            self.serial_conn.close()
        
        return success_count > 0
