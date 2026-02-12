import json
import serial
import threading
import queue
import time
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Optional, Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageType(Enum):
    """Types of messages sent to mobile app"""
    RADAR_DATA = "radar_data"
    GPS_DATA = "gps_data"
    SYSTEM_STATUS = "system_status"
    EMERGENCY_ALERT = "emergency_alert"
    COUNTDOWN_UPDATE = "countdown_update"
    VIDEO_STATUS = "video_status"

@dataclass
class RadarData:
    """Radar data structure"""
    left_distance: float
    right_distance: float
    left_detected: bool
    right_detected: bool
    crash_detected: bool
    timestamp: float

@dataclass
class GPSData:
    """GPS data structure"""
    latitude: float
    longitude: float
    altitude: float
    speed: float
    satellites: int
    timestamp: float

@dataclass
class SystemStatus:
    """System status structure"""
    camera_connected: bool
    radar_left_connected: bool
    radar_right_connected: bool
    gps_connected: bool
    sms_connected: bool
    battery_level: float
    timestamp: float

class USBCommunicator:
    """Handles USB serial communication with mobile app"""
    
    def __init__(self, port: str = '/dev/ttyACM0', baudrate: int = 115200):
        """
        Initialize USB communicator
        
        Args:
            port: USB serial port (typically /dev/ttyACM0)
            baudrate: Communication baud rate
        """
        self.port = port
        self.baudrate = baudrate
        self.serial_conn: Optional[serial.Serial] = None
        self.running = False
        self.message_queue = queue.Queue(maxsize=100)
        self.read_thread: Optional[threading.Thread] = None
        self.write_thread: Optional[threading.Thread] = None
        
        # App command handlers
        self.command_handlers = {
            'start_video': self._handle_start_video,
            'stop_video': self._handle_stop_video,
            'cancel_emergency': self._handle_cancel_emergency,
            'set_emergency_contact': self._handle_set_emergency_contact,
            'get_status': self._handle_get_status
        }
        
    def connect(self) -> bool:
        """Establish USB serial connection"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=1,
                rtscts=True,  # Hardware flow control
                dsrdtr=True
            )
            
            if self.serial_conn.is_open:
                logger.info(f"Connected to USB serial port {self.port}")
                self._start_threads()
                return True
            else:
                logger.error(f"Failed to open USB serial port {self.port}")
                return False
                
        except Exception as e:
            logger.error(f"USB connection error: {e}")
            return False
    
    def _start_threads(self):
        """Start read and write threads"""
        self.running = True
        
        # Start read thread
        self.read_thread = threading.Thread(
            target=self._read_loop,
            daemon=True,
            name="USB-Read-Thread"
        )
        self.read_thread.start()
        
        # Start write thread
        self.write_thread = threading.Thread(
            target=self._write_loop,
            daemon=True,
            name="USB-Write-Thread"
        )
        self.write_thread.start()
        
        logger.info("USB communication threads started")
    
    def _read_loop(self):
        """Continuously read commands from mobile app"""
        while self.running and self.serial_conn:
            try:
                # Read line from USB serial
                line = self.serial_conn.readline().decode('utf-8').strip()
                if line:
                    self._process_command(line)
                    
            except UnicodeDecodeError:
                logger.warning("Failed to decode USB message")
            except Exception as e:
                logger.error(f"USB read error: {e}")
                time.sleep(0.1)
    
    def _write_loop(self):
        """Continuously send messages to mobile app"""
        while self.running and self.serial_conn:
            try:
                # Get message from queue
                message = self.message_queue.get(timeout=0.1)
                if message:
                    # Convert to JSON and send
                    json_str = json.dumps(message) + '\n'
                    self.serial_conn.write(json_str.encode('utf-8'))
                    
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"USB write error: {e}")
    
    def _process_command(self, command_str: str):
        """Process JSON command from mobile app"""
        try:
            command = json.loads(command_str)
            cmd_type = command.get('type')
            data = command.get('data', {})
            
            if cmd_type in self.command_handlers:
                self.command_handlers[cmd_type](data)
            else:
                logger.warning(f"Unknown command type: {cmd_type}")
                
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON command: {command_str}")
        except Exception as e:
            logger.error(f"Command processing error: {e}")
    
    def send_message(self, msg_type: MessageType, data: Dict[str, Any]):
        """
        Send message to mobile app
        
        Args:
            msg_type: Type of message
            data: Message data
        """
        message = {
            'type': msg_type.value,
            'data': data,
            'timestamp': time.time()
        }
        
        try:
            # Non-blocking queue put
            self.message_queue.put_nowait(message)
        except queue.Full:
            logger.warning("Message queue full, dropping message")
    
    def send_radar_data(self, radar_data: RadarData):
        """Send radar data to mobile app"""
        self.send_message(
            MessageType.RADAR_DATA,
            asdict(radar_data)
        )
    
    def send_gps_data(self, gps_data: GPSData):
        """Send GPS data to mobile app"""
        self.send_message(
            MessageType.GPS_DATA,
            asdict(gps_data)
        )
    
    def send_system_status(self, status: SystemStatus):
        """Send system status to mobile app"""
        self.send_message(
            MessageType.SYSTEM_STATUS,
            asdict(status)
        )
    
    def send_emergency_alert(self, crash_data: Dict[str, Any]):
        """Send emergency alert to mobile app"""
        self.send_message(
            MessageType.EMERGENCY_ALERT,
            crash_data
        )
    
    def send_countdown_update(self, seconds_left: int):
        """Send countdown update during emergency"""
        self.send_message(
            MessageType.COUNTDOWN_UPDATE,
            {'seconds_left': seconds_left}
        )
    
    def send_video_status(self, streaming: bool):
        """Send video streaming status"""
        self.send_message(
            MessageType.VIDEO_STATUS,
            {'streaming': streaming}
        )
    
    # Command handlers
    def _handle_start_video(self, data: Dict[str, Any]):
        """Handle start video command"""
        logger.info("Received start video command")
        # This will be called by main.py to start camera
        
    def _handle_stop_video(self, data: Dict[str, Any]):
        """Handle stop video command"""
        logger.info("Received stop video command")
        # This will be called by main.py to stop camera
        
    def _handle_cancel_emergency(self, data: Dict[str, Any]):
        """Handle emergency cancellation"""
        logger.info("Received cancel emergency command")
        # This will be called by main.py to cancel emergency
        
    def _handle_set_emergency_contact(self, data: Dict[str, Any]):
        """Handle emergency contact update"""
        contact = data.get('contact')
        logger.info(f"Setting emergency contact to: {contact}")
        
    def _handle_get_status(self, data: Dict[str, Any]):
        """Handle status request"""
        logger.info("Received get status command")
        # Status will be sent via periodic updates
    
    def disconnect(self):
        """Cleanly disconnect USB communication"""
        self.running = False
        
        if self.read_thread:
            self.read_thread.join(timeout=2)
            
        if self.write_thread:
            self.write_thread.join(timeout=2)
            
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            
        logger.info("USB communication disconnected")
