import serial
import threading
import pynmea2
import logging
from config import UART_CONFIG

class GPSHandler:
    """Handles GPS module via UART"""
    
    def __init__(self):
        self.port = UART_CONFIG['gps']['port']
        self.baudrate = UART_CONFIG['gps']['baudrate']
        self.serial_conn = None
        self.current_location = {
            'latitude': 0.0,
            'longitude': 0.0,
            'speed': 0.0,
            'altitude': 0.0,
            'timestamp': '',
            'valid': False
        }
        self.running = False
        self.read_thread = None
        self.logger = logging.getLogger('GPSHandler')
    
    def connect(self):
        """Connect to GPS module"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=UART_CONFIG['gps']['timeout']
            )
            self.logger.info(f"GPS connected to {self.port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect GPS: {e}")
            return False
    
    def start(self):
        """Start GPS reading thread"""
        if not self.connect():
            return False
        
        self.running = True
        self.read_thread = threading.Thread(target=self._read_gps)
        self.read_thread.daemon = True
        self.read_thread.start()
        return True
    
    def _read_gps(self):
        """Read and parse GPS data continuously"""
        while self.running:
            try:
                if self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                    
                    if line.startswith('$GPGGA') or line.startswith('$GPRMC'):
                        self._parse_nmea(line)
                        
            except Exception as e:
                self.logger.error(f"GPS read error: {e}")
                time.sleep(0.1)
    
    def _parse_nmea(self, nmea_string):
        """Parse NMEA sentence and update location"""
        try:
            msg = pynmea2.parse(nmea_string)
            
            if isinstance(msg, pynmea2.GGA):  # Fix data
                self.current_location.update({
                    'latitude': msg.latitude,
                    'longitude': msg.longitude,
                    'altitude': msg.altitude,
                    'valid': (msg.gps_qual is not None and msg.gps_qual > 0)
                })
                
            elif isinstance(msg, pynmea2.RMC):  Recommended minimum data
                self.current_location.update({
                    'speed': msg.spd_over_grnd * 1.852 if msg.spd_over_grnd else 0.0,  # knots to km/h
                    'timestamp': f"{msg.datestamp} {msg.timestamp}"
                })
                
        except pynmea2.ParseError:
            pass  # Ignore parse errors
        except Exception as e:
            self.logger.debug(f"NMEA parse error: {e}")
    
    def get_location(self):
        """Get current location data"""
        return self.current_location.copy()
    
    def stop(self):
        """Stop GPS reading"""
        self.running = False
        if self.read_thread:
            self.read_thread.join(timeout=1.0)
        if self.serial_conn:
            self.serial_conn.close()
