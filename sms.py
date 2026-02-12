import serial
import threading
import time
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SMSModule:
    """SMS module for emergency notifications"""
    
    def __init__(self, port: str = '/dev/ttyAMA2', baudrate: int = 115200):
        """
        Initialize SMS module
        
        Args:
            port: UART port for SMS module
            baudrate: Module baud rate (typically 115200)
        """
        self.port = port
        self.baudrate = baudrate
        self.serial_conn: Optional[serial.Serial] = None
        self.emergency_contact = "+1234567890"  # Default, should be configured via app
        self.running = False
        self.lock = threading.Lock()
        
    def connect(self) -> bool:
        """Connect to SMS module via UART"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                rtscts=True  # Hardware flow control
            )
            
            if self.serial_conn.is_open:
                # Initialize module
                if self._initialize_module():
                    logger.info(f"Connected to SMS module on {self.port}")
                    self.running = True
                    return True
                else:
                    logger.error("Failed to initialize SMS module")
                    return False
            else:
                logger.error(f"Failed to open SMS port {self.port}")
                return False
                
        except Exception as e:
            logger.error(f"SMS module connection error: {e}")
            return False
    
    def _initialize_module(self) -> bool:
        """Initialize SMS module with AT commands"""
        try:
            # Test connection
            response = self._send_at_command("AT")
            if "OK" not in response:
                return False
            
            # Set text mode
            self._send_at_command("AT+CMGF=1")
            
            # Set character set
            self._send_at_command('AT+CSCS="GSM"')
            
            # Enable delivery reports
            self._send_at_command("AT+CSMP=17,167,0,0")
            
            # Set SMS storage to SIM
            self._send_at_command('AT+CPMS="SM","SM","SM"')
            
            logger.info("SMS module initialized")
            return True
            
        except Exception as e:
            logger.error(f"SMS initialization error: {e}")
            return False
    
    def _send_at_command(self, command: str, timeout: int = 5) -> str:
        """Send AT command and read response"""
        if not self.serial_conn:
            return ""
        
        try:
            # Clear buffer
            self.serial_conn.reset_input_buffer()
            
            # Send command
            self.serial_conn.write(f"{command}\r\n".encode())
            
            # Read response
            response = ""
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                if self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode('ascii', errors='ignore').strip()
                    if line:
                        response += line + "\n"
                        if "OK" in line or "ERROR" in line:
                            break
                time.sleep(0.01)
            
            return response
            
        except Exception as e:
            logger.error(f"AT command error: {e}")
            return ""
    
    def set_emergency_contact(self, contact: str):
        """Set emergency contact number"""
        with self.lock:
            self.emergency_contact = contact
        logger.info(f"Emergency contact set to: {contact}")
    
    def send_emergency_sms(self, message: str) -> bool:
        """
        Send emergency SMS
        
        Args:
            message: SMS text message
            
        Returns:
            bool: True if SMS sent successfully
        """
        with self.lock:
            if not self.running or not self.serial_conn:
                logger.error("SMS module not ready")
                return False
            
            try:
                # Set message text
                self._send_at_command(f'AT+CMGS="{self.emergency_contact}"')
                time.sleep(0.1)
                
                # Send message content
                self.serial_conn.write(f"{message}\r\n".encode())
                time.sleep(0.1)
                
                # Send Ctrl+Z to end message
                self.serial_conn.write(bytes([26]))
                
                # Wait for confirmation
                time.sleep(2)
                
                # Check response
                response = ""
                if self.serial_conn.in_waiting:
                    response = self.serial_conn.read(self.serial_conn.in_waiting).decode()
                
                if "+CMGS" in response:
                    logger.info("Emergency SMS sent successfully")
                    return True
                else:
                    logger.error(f"Failed to send SMS. Response: {response}")
                    return False
                    
            except Exception as e:
                logger.error(f"SMS send error: {e}")
                return False
    
    def send_location_sms(self, latitude: float, longitude: float) -> bool:
        """
        Send emergency SMS with location
        
        Args:
            latitude: GPS latitude
            longitude: GPS longitude
            
        Returns:
            bool: True if SMS sent successfully
        """
        from config import EMERGENCY_CONFIG
        
        message = EMERGENCY_CONFIG['SMS_MESSAGE'].format(
            lat=latitude,
            lon=longitude
        )
        
        # Add Google Maps link
        maps_link = f"https://maps.google.com/?q={latitude},{longitude}"
        message += f"\nMap: {maps_link}"
        
        return self.send_emergency_sms(message)
    
    def disconnect(self):
        """Disconnect SMS module"""
        self.running = False
        
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            
        logger.info("SMS module disconnected")
