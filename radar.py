import serial
import threading
import time
from dataclasses import dataclass
from enum import Enum
import logging
import struct

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RadarSide(Enum):
    """Radar sensor side"""
    LEFT = "left"
    RIGHT = "right"

@dataclass
class RadarReading:
    """Single radar reading"""
    distance: float  # meters
    velocity: float  # m/s
    signal_strength: float
    timestamp: float
    valid: bool

class LD6001ARadar:
    """Driver for LD6001A 60GHz mmWave radar sensor"""
    
    # Sensor protocol constants
    FRAME_HEADER = b'\x53\x59'
    FRAME_END = b'\x54\x43'
    DATA_LENGTH = 18
    
    def __init__(self, port: str, baudrate: int = 115200, side: RadarSide = RadarSide.LEFT):
        """
        Initialize radar sensor
        
        Args:
            port: UART port (e.g., /dev/ttyAMA3)
            baudrate: UART baud rate
            side: LEFT or RIGHT sensor
        """
        self.port = port
        self.baudrate = baudrate
        self.side = side
        self.serial_conn: Optional[serial.Serial] = None
        self.running = False
        self.read_thread: Optional[threading.Thread] = None
        self.current_reading = RadarReading(
            distance=0.0,
            velocity=0.0,
            signal_strength=0.0,
            timestamp=time.time(),
            valid=False
        )
        self.lock = threading.Lock()
        
    def connect(self) -> bool:
        """Connect to radar sensor via UART"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=0.1,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            
            if self.serial_conn.is_open:
                logger.info(f"Connected to {self.side.value} radar on {self.port}")
                self._start_reading()
                return True
            else:
                logger.error(f"Failed to open {self.side.value} radar port {self.port}")
                return False
                
        except Exception as e:
            logger.error(f"{self.side.value} radar connection error: {e}")
            return False
    
    def _start_reading(self):
        """Start continuous reading thread"""
        self.running = True
        self.read_thread = threading.Thread(
            target=self._read_loop,
            daemon=True,
            name=f"Radar-{self.side.value}-Thread"
        )
        self.read_thread.start()
        logger.info(f"{self.side.value} radar reading thread started")
    
    def _read_loop(self):
        """Continuously read and parse radar data"""
        buffer = bytearray()
        
        while self.running and self.serial_conn:
            try:
                # Read available data
                data = self.serial_conn.read(self.serial_conn.in_waiting or 1)
                if data:
                    buffer.extend(data)
                    
                    # Process complete frames
                    while len(buffer) >= self.DATA_LENGTH:
                        # Find frame header
                        header_pos = buffer.find(self.FRAME_HEADER)
                        if header_pos == -1:
                            buffer.clear()
                            break
                            
                        # Remove bytes before header
                        if header_pos > 0:
                            buffer = buffer[header_pos:]
                        
                        # Check if we have a complete frame
                        if len(buffer) >= self.DATA_LENGTH:
                            frame = buffer[:self.DATA_LENGTH]
                            buffer = buffer[self.DATA_LENGTH:]
                            
                            # Verify frame end
                            if frame[-2:] == self.FRAME_END:
                                self._parse_frame(frame)
                            
            except Exception as e:
                logger.error(f"{self.side.value} radar read error: {e}")
                time.sleep(0.01)
    
    def _parse_frame(self, frame: bytes):
        """
        Parse radar data frame
        
        Frame structure (18 bytes):
        - 0-1: Header (0x53, 0x59)
        - 2-3: Data length (0x00, 0x06)
        - 4: Data type (0x01 for distance/velocity)
        - 5-6: Distance (cm, little endian)
        - 7-8: Velocity (cm/s, little endian)
        - 9-10: Signal strength
        - 11-16: Reserved
        - 17-18: End (0x54, 0x43)
        """
        try:
            # Check frame type
            if frame[4] != 0x01:
                return
            
            # Extract distance (convert from cm to meters)
            distance_cm = struct.unpack('<H', frame[5:7])[0]
            distance_m = distance_cm / 100.0
            
            # Extract velocity (convert from cm/s to m/s)
            velocity_cm_s = struct.unpack('<h', frame[7:9])[0]
            velocity_m_s = velocity_cm_s / 100.0
            
            # Extract signal strength
            signal_strength = struct.unpack('<H', frame[9:11])[0]
            
            # Validate reading
            valid = (0.1 <= distance_m <= 10.0)  # Valid range for sensor
            
            with self.lock:
                self.current_reading = RadarReading(
                    distance=distance_m,
                    velocity=velocity_m_s,
                    signal_strength=signal_strength,
                    timestamp=time.time(),
                    valid=valid
                )
                
        except Exception as e:
            logger.error(f"{self.side.value} radar parse error: {e}")
    
    def get_reading(self) -> RadarReading:
        """Get current radar reading"""
        with self.lock:
            return self.current_reading
    
    def get_distance(self) -> float:
        """Get current distance in meters"""
        with self.lock:
            return self.current_reading.distance if self.current_reading.valid else 0.0
    
    def disconnect(self):
        """Disconnect from radar sensor"""
        self.running = False
        
        if self.read_thread:
            self.read_thread.join(timeout=2)
            
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            
        logger.info(f"{self.side.value} radar disconnected")


class RadarManager:
    """Manages both left and right radar sensors"""
    
    def __init__(self, left_port: str, right_port: str):
        """
        Initialize radar manager
        
        Args:
            left_port: UART port for left radar
            right_port: UART port for right radar
        """
        self.left_radar = LD6001ARadar(
            port=left_port,
            side=RadarSide.LEFT
        )
        
        self.right_radar = LD6001ARadar(
            port=right_port,
            side=RadarSide.RIGHT
        )
        
        self.left_distance = 0.0
        self.right_distance = 0.0
        self.crash_detected = False
        self.last_update = time.time()
        
    def start(self) -> bool:
        """Start both radar sensors"""
        left_ok = self.left_radar.connect()
        right_ok = self.right_radar.connect()
        
        if not left_ok:
            logger.error("Failed to connect to left radar")
            
        if not right_ok:
            logger.error("Failed to connect to right radar")
            
        return left_ok or right_ok  # At least one radar working
    
    def update(self):
        """Update radar readings"""
        self.left_distance = self.left_radar.get_distance()
        self.right_distance = self.right_radar.get_distance()
        self.last_update = time.time()
        
        # Check for crash detection (both sides < threshold)
        from config import RADAR_CONFIG
        crash_threshold = RADAR_CONFIG['CRASH_THRESHOLD']
        self.crash_detected = (
            self.left_distance > 0 and self.left_distance <= crash_threshold and
            self.right_distance > 0 and self.right_distance <= crash_threshold
        )
    
    def get_left_detected(self, min_dist: float, max_dist: float) -> bool:
        """Check if object detected on left side within range"""
        return min_dist <= self.left_distance <= max_dist
    
    def get_right_detected(self, min_dist: float, max_dist: float) -> bool:
        """Check if object detected on right side within range"""
        return min_dist <= self.right_distance <= max_dist
    
    def stop(self):
        """Stop both radar sensors"""
        self.left_radar.disconnect()
        self.right_radar.disconnect()
        logger.info("Radar manager stopped")
