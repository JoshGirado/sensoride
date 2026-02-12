import serial
import threading
import time
import logging
from queue import Queue
from config import UART_CONFIG, DISTANCE_THRESHOLDS

class RadarSensor:
    """Handles a single LD6001A radar sensor"""
    
    def __init__(self, sensor_name, config):
        """
        Initialize radar sensor
        
        Args:
            sensor_name: 'left' or 'right'
            config: UART configuration from config.py
        """
        self.sensor_name = sensor_name
        self.port = config['port']
        self.baudrate = config['baudrate']
        self.timeout = config['timeout']
        self.current_distance = 999.0  # Initialize with safe distance
        self.is_connected = False
        self.serial_conn = None
        
        # Threading for continuous reading
        self.read_queue = Queue()
        self.running = False
        self.read_thread = None
        
        self.setup_logging()
        
    def setup_logging(self):
        """Setup logging for this sensor"""
        self.logger = logging.getLogger(f'Radar_{self.sensor_name}')
        
    def connect(self):
        """Connect to the radar sensor via UART"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            
            if self.serial_conn.is_open:
                self.is_connected = True
                self.logger.info(f"Connected to {self.sensor_name} radar at {self.port}")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to connect to {self.sensor_name} radar: {e}")
            
        return False
    
    def start_reading(self):
        """Start continuous distance reading in background thread"""
        if not self.is_connected:
            if not self.connect():
                return False
        
        self.running = True
        self.read_thread = threading.Thread(target=self._read_loop)
        self.read_thread.daemon = True
        self.read_thread.start()
        return True
    
    def _read_loop(self):
        """Background thread that continuously reads radar data"""
        while self.running:
            try:
                if self.serial_conn.in_waiting > 0:
                    # LD6001A typically sends ASCII data like: "DIST:1.23m\n"
                    raw_data = self.serial_conn.readline().decode('utf-8').strip()
                    
                    # Parse distance value (adjust based on actual sensor output)
                    distance = self._parse_distance(raw_data)
                    
                    if distance is not None:
                        self.current_distance = distance
                        self.read_queue.put(distance)
                        
            except UnicodeDecodeError:
                pass  # Ignore incomplete readings
            except Exception as e:
                self.logger.error(f"Error reading {self.sensor_name} radar: {e}")
                time.sleep(0.1)
    
    def _parse_distance(self, raw_data):
        """
        Parse distance from sensor data
        Modify this based on your LD6001A's actual output format
        """
        try:
            # Example parsing for "DIST:1.23" format
            if 'DIST:' in raw_data:
                dist_str = raw_data.split(':')[1]
                # Remove any non-numeric characters except decimal point
                dist_str = ''.join(c for c in dist_str if c.isdigit() or c == '.')
                return float(dist_str)
            
            # If sensor sends plain number
            return float(raw_data)
            
        except (ValueError, IndexError):
            return None
    
    def get_distance(self):
        """Get latest distance reading"""
        return self.current_distance
    
    def stop(self):
        """Stop reading and close connection"""
        self.running = False
        if self.read_thread:
            self.read_thread.join(timeout=1.0)
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        self.is_connected = False


class UARTManager:
    """Manages all UART sensors (left/right radar)"""
    
    def __init__(self):
        self.left_radar = None
        self.right_radar = None
        self.logger = logging.getLogger('UARTManager')
        
    def initialize(self):
        """Initialize both radar sensors"""
        try:
            # Enable UARTs on Raspberry Pi 5
            self._enable_uarts()
            
            # Initialize left radar
            self.left_radar = RadarSensor(
                'left',
                UART_CONFIG['radar_left']
            )
            
            # Initialize right radar
            self.right_radar = RadarSensor(
                'right',
                UART_CONFIG['radar_right']
            )
            
            # Start reading from both sensors
            left_started = self.left_radar.start_reading()
            right_started = self.right_radar.start_reading()
            
            self.logger.info(f"Left radar started: {left_started}")
            self.logger.info(f"Right radar started: {right_started}")
            
            return left_started and right_started
            
        except Exception as e:
            self.logger.error(f"Failed to initialize UART sensors: {e}")
            return False
    
    def _enable_uarts(self):
        """
        Enable extra UARTs on Raspberry Pi 5
        Run these commands on first setup:
        sudo raspi-config -> Interface Options -> Serial Port -> Enable
        """
        self.logger.info("Make sure UARTs are enabled in /boot/config.txt")
        self.logger.info("Add these lines to /boot/config.txt:")
        self.logger.info("enable_uart=1")
        self.logger.info("dtoverlay=uart2")
        self.logger.info("dtoverlay=uart3")
        self.logger.info("dtoverlay=uart4")
        self.logger.info("dtoverlay=uart5")
    
    def get_distances(self):
        """Get distances from both sensors"""
        if not self.left_radar or not self.right_radar:
            return {'left': 999.0, 'right': 999.0}
        
        return {
            'left': self.left_radar.get_distance(),
            'right': self.right_radar.get_distance()
        }
    
    def cleanup(self):
        """Cleanup all sensor connections"""
        if self.left_radar:
            self.left_radar.stop()
        if self.right_radar:
            self.right_radar.stop()
