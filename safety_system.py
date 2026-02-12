import threading
import time
import json
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any
import logging

# Import modules
from radar_manager import RadarManager, RadarSide
from gps_handler import GPSHandler
from camera_streamer import CameraStreamer
from sms_handler import SMSHandler
from crash_detector import CrashDetector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class AlertLevel(Enum):
    """Alert levels based on distance."""
    NONE = 0
    GREEN = 1    # 2.5m - 2.0m
    YELLOW = 2   # 2.0m - 1.0m
    RED = 3      # 1.0m - 0.5m
    CRITICAL = 4 # < 0.5m

@dataclass
class SystemState:
    """Current state of the safety system."""
    left_distance: Optional[float] = None
    right_distance: Optional[float] = None
    gps_lat: Optional[float] = None
    gps_lon: Optional[float] = None
    gps_speed: Optional[float] = None
    alert_level: AlertLevel = AlertLevel.NONE
    alert_side: Optional[RadarSide] = None
    crash_detected: bool = False

class MotorcycleSafetySystem:
    """Main controller class."""
    
    def __init__(self):
        self.state = SystemState()
        self.running = True
        self.mobile_app_connected = False
        
        # Initialize components
        self.radar_manager = RadarManager(
            left_uart_port="/dev/ttyAMA2",
            right_uart_port="/dev/ttyAMA3"
        )
        
        self.gps_handler = GPSHandler(port="/dev/ttyAMA0", baudrate=9600)
        self.camera_streamer = CameraStreamer()
        self.sms_handler = SMSHandler(port="/dev/ttyAMA4", baudrate=115200)
        self.crash_detector = CrashDetector()
        
        # Connect crash detector callbacks
        self.crash_detector.on_crash_detected = self._handle_crash_detected
        self.crash_detector.on_crash_canceled = self._handle_crash_canceled
        
        # Mobile app interface (WebSocket server)
        self.app_interface = MobileAppInterface()
        self.app_interface.on_cancel_request = self.crash_detector.cancel_emergency
        
    def start(self):
        """Start all system components."""
        logging.info("Starting Motorcycle Safety System")
        
        try:
            # Start components
            self.radar_manager.start()
            self.gps_handler.start()
            self.camera_streamer.start()
            self.sms_handler.initialize()
            self.app_interface.start()
            
            # Main processing loop
            self._main_loop()
            
        except KeyboardInterrupt:
            logging.info("Shutdown requested")
        except Exception as e:
            logging.error(f"System error: {e}")
        finally:
            self.shutdown()
    
    def _main_loop(self):
        """Main processing loop."""
        logging.info("Entering main processing loop")
        
        while self.running:
            try:
                # Update system state
                self._update_state()
                
                # Process alerts
                self._process_alerts()
                
                # Send updates to mobile app
                self._send_app_updates()
                
                # Small delay to prevent CPU overload
                time.sleep(0.02)  # 50Hz update rate
                
            except Exception as e:
                logging.error(f"Main loop error: {e}")
                time.sleep(1)
    
    def _update_state(self):
        """Update system state from sensors."""
        # Get radar distances
        self.state.left_distance = self.radar_manager.get_distance(RadarSide.LEFT)
        self.state.right_distance = self.radar_manager.get_distance(RadarSide.RIGHT)
        
        # Get GPS data
        gps_data = self.gps_handler.get_current_data()
        if gps_data:
            self.state.gps_lat = gps_data.latitude
            self.state.gps_lon = gps_data.longitude
            self.state.gps_speed = gps_data.speed
    
    def _process_alerts(self):
        """Process radar data and determine alert levels."""
        min_distance = None
        alert_side = None
        
        # Find closest object
        if self.state.left_distance is not None and 0.5 <= self.state.left_distance <= 2.5:
            min_distance = self.state.left_distance
            alert_side = RadarSide.LEFT
            
        if self.state.right_distance is not None and 0.5 <= self.state.right_distance <= 2.5:
            if min_distance is None or self.state.right_distance < min_distance:
                min_distance = self.state.right_distance
                alert_side = RadarSide.RIGHT
        
        # Determine alert level
        if min_distance is None:
            self.state.alert_level = AlertLevel.NONE
            self.state.alert_side = None
        elif min_distance >= 2.0:
            self.state.alert_level = AlertLevel.GREEN
            self.state.alert_side = alert_side
        elif min_distance >= 1.0:
            self.state.alert_level = AlertLevel.YELLOW
            self.state.alert_side = alert_side
        elif min_distance >= 0.5:
            self.state.alert_level = AlertLevel.RED
            self.state.alert_side = alert_side
        else:
            # Critical - trigger crash detection
            self.state.alert_level = AlertLevel.CRITICAL
            self.state.alert_side = alert_side
            self.crash_detector.trigger_critical_distance(
                distance=min_distance,
                side=alert_side
            )
    
    def _send_app_updates(self):
        """Send updates to mobile app."""
        if not self.mobile_app_connected:
            return
            
        app_data = {
            "type": "sensor_update",
            "timestamp": time.time(),
            "left_distance": self.state.left_distance,
            "right_distance": self.state.right_distance,
            "alert_level": self.state.alert_level.value,
            "alert_side": self.state.alert_side.value if self.state.alert_side else None,
            "gps": {
                "lat": self.state.gps_lat,
                "lon": self.state.gps_lon,
                "speed": self.state.gps_speed
            },
            "crash_detected": self.state.crash_detected
        }
        
        self.app_interface.send_data(json.dumps(app_data))
    
    def _handle_crash_detected(self):
        """Handle confirmed crash detection."""
        self.state.crash_detected = True
        
        # Send emergency SMS
        location_str = f"{self.state.gps_lat},{self.state.gps_lon}"
        message = (
            "EMERGENCY: Motorcycle crash detected!\n"
            f"Location: {location_str}\n"
            f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            "Please send assistance."
        )
        
        self.sms_handler.send_emergency_sms(
            phone_number="+1234567890",  # Configure emergency number
            message=message
        )
        
        # Notify mobile app
        if self.mobile_app_connected:
            emergency_data = {
                "type": "emergency_triggered",
                "timestamp": time.time(),
                "location": {
                    "lat": self.state.gps_lat,
                    "lon": self.state.gps_lon
                }
            }
            self.app_interface.send_data(json.dumps(emergency_data))
    
    def _handle_crash_canceled(self):
        """Handle crash detection cancellation."""
        self.state.crash_detected = False
        logging.info("Crash detection canceled by user")
    
    def shutdown(self):
        """Gracefully shutdown all components."""
        logging.info("Shutting down safety system")
        self.running = False
        
        self.radar_manager.stop()
        self.gps_handler.stop()
        self.camera_streamer.stop()
        self.app_interface.stop()

if __name__ == "__main__":
    system = MotorcycleSafetySystem()
    system.start()
