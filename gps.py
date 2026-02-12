import serial
import threading
import time
from dataclasses import dataclass
from typing import Optional, Tuple
import logging
from pynmea2 import parse, nmea

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class GPSPosition:
    """GPS position data"""
    latitude: float
    longitude: float
    altitude: float
    speed: float  # m/s
    course: float  # degrees
    satellites: int
    hdop: float  # Horizontal dilution of precision
    valid: bool
    timestamp: float

class GPSReader:
    """GPS reader using NMEA protocol over UART"""
    
    def __init__(self, port: str = '/dev/ttyAMA1', baudrate: int = 9600):
        """
        Initialize GPS reader
        
        Args:
            port: UART port for GPS
            baudrate: GPS module baud rate (typically 9600)
        """
        self.port = port
        self.baudrate = baudrate
        self.serial_conn: Optional[serial.Serial] = None
        self.running = False
        self.read_thread: Optional[threading.Thread] = None
        self.current_position = GPSPosition(
            latitude=0.0,
            longitude=0.0,
            altitude=0.0,
            speed=0.0,
            course=0.0,
            satellites=0,
            hdop=99.9,
            valid=False,
            timestamp=time.time()
        )
        self.lock = threading.Lock()
        
    def connect(self) -> bool:
        """Connect to GPS module via UART"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            
            if self.serial_conn.is_open:
                logger.info(f"Connected to GPS on {self.port}")
                self._start_reading()
                return True
            else:
                logger.error(f"Failed to open GPS port {self.port}")
                return False
                
        except Exception as e:
            logger.error(f"GPS connection error: {e}")
            return False
    
    def _start_reading(self):
        """Start continuous reading thread"""
        self.running = True
        self.read_thread = threading.Thread(
            target=self._read_loop,
            daemon=True,
            name="GPS-Thread"
        )
        self.read_thread.start()
        logger.info("GPS reading thread started")
    
    def _read_loop(self):
        """Continuously read and parse GPS data"""
        buffer = ""
        
        while self.running and self.serial_conn:
            try:
                # Read line from GPS
                line = self.serial_conn.readline().decode('ascii', errors='ignore').strip()
                
                if line and line.startswith('$'):
                    self._parse_nmea(line)
                    
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.error(f"GPS read error: {e}")
                time.sleep(0.1)
    
    def _parse_nmea(self, nmea_string: str):
        """Parse NMEA sentence"""
        try:
            msg = parse(nmea_string)
            
            if isinstance(msg, nmea.GGA):  # GPS fix data
                with self.lock:
                    self.current_position.latitude = msg.latitude
                    self.current_position.longitude = msg.longitude
                    self.current_position.altitude = msg.altitude
                    self.current_position.satellites = msg.num_sats
                    self.current_position.hdop = msg.horizontal_dil
                    self.current_position.valid = (msg.gps_qual is not None and msg.gps_qual > 0)
                    self.current_position.timestamp = time.time()
                    
            elif isinstance(msg, nmea.RMC):  # Recommended minimum data
                with self.lock:
                    self.current_position.latitude = msg.latitude
                    self.current_position.longitude = msg.longitude
                    self.current_position.speed = msg.spd_over_grnd * 0.514444  # knots to m/s
                    self.current_position.course = msg.true_course
                    self.current_position.timestamp = time.time()
                    
        except Exception as e:
            # Some NMEA sentences might not parse correctly, that's OK
            pass
    
    def get_position(self) -> GPSPosition:
        """Get current GPS position"""
        with self.lock:
            return self.current_position
    
    def get_lat_lon(self) -> Tuple[float, float]:
        """Get latitude and longitude"""
        with self.lock:
            return (self.current_position.latitude, self.current_position.longitude)
    
    def is_valid(self) -> bool:
        """Check if GPS has valid fix"""
        with self.lock:
            from config import GPS_CONFIG
            return (
                self.current_position.valid and
                self.current_position.satellites >= GPS_CONFIG['MIN_SATELLITES'] and
                self.current_position.hdop < 5.0
            )
    
    def disconnect(self):
        """Disconnect from GPS"""
        self.running = False
        
        if self.read_thread:
            self.read_thread.join(timeout=2)
            
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            
        logger.info("GPS disconnected")
