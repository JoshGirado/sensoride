#!/usr/bin/env python3
"""
Main application for Motorcycle Safety System
Coordinates all modules and handles system logic
"""

import time
import threading
import signal
import sys
import logging
from datetime import datetime
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('motorcycle_safety.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import modules
from config import *
from usb_comm import USBCommunicator, RadarData, GPSData, SystemStatus
from radar import RadarManager
from gps import GPSReader
from sms import SMSModule
from camera import CameraStreamer


class MotorcycleSafetySystem:
    """Main system controller"""
    
    def __init__(self):
        """Initialize system"""
        self.running = False
        
        # Initialize modules
        self.usb = USBCommunicator(**USB_CONFIG)
        self.radar = RadarManager(
            left_port=UART_CONFIG['RADAR_LEFT']['port'],
            right_port=UART_CONFIG['RADAR_RIGHT']['port']
        )
        self.gps = GPSReader(**UART_CONFIG['GPS'])
        self.sms = SMSModule(**UART_CONFIG['SMS'])
        self.camera = CameraStreamer()
        
        # System state
        self.emergency_mode = False
        self.emergency_countdown = 0
        self.emergency_canceled = False
        self.video_streaming = False
        
        # Threads
        self.main_thread: Optional[threading.Thread] = None
        self.emergency_thread: Optional[threading.Thread] = None
        
        # Statistics
        self.start_time = time.time()
        self.updates_sent = 0
        
    def start(self):
        """Start the safety system"""
        logger.info("Starting Motorcycle Safety System...")
        
        # Set up signal handlers for clean shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Connect modules
        logger.info("Connecting modules...")
        
        # Start USB communication
        if not self.usb.connect():
            logger.error("Failed to connect USB communication")
            return False
        
        # Start radar sensors
        if not self.radar.start():
            logger.warning("Radar sensors not available")
        
        # Start GPS
        if not self.gps.connect():
            logger.warning("GPS not available")
        
        # Start SMS module
        if not self.sms.connect():
            logger.warning("SMS module not available")
        
        # Main loop
        self.running = True
        self.main_thread = threading.Thread(
            target=self._main_loop,
            daemon=True,
            name="Main-System-Thread"
        )
        self.main_thread.start()
        
        logger.info("Motorcycle Safety System started successfully")
        return True
    
    def _main_loop(self):
        """Main system loop"""
        last_status_update = 0
        last_radar_update = 0
        last_gps_update = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                # Update radar readings (20Hz)
                if current_time - last_radar_update >= RADAR_CONFIG['UPDATE_INTERVAL']:
                    self.radar.update()
                    self._process_radar_data()
                    last_radar_update = current_time
                
                # Update GPS data (1Hz)
                if current_time - last_gps_update >= GPS_CONFIG['UPDATE_INTERVAL']:
                    self._process_gps_data()
                    last_gps_update = current_time
                
                # Send system status (2Hz)
                if current_time - last_status_update >= 0.5:
                    self._send_system_status()
                    last_status_update = current_time
                
                # Check for crash detection
                if not self.emergency_mode and self.radar.crash_detected:
                    self._trigger_emergency()
                
                # Small sleep to prevent CPU overload
                time.sleep(0.01)
                
            except Exception as e:
                logger.error(f"Main loop error: {e}")
                time.sleep(0.1)
    
    def _process_radar_data(self):
        """Process radar data and send to app"""
        # Get radar distances
        left_dist = self.radar.left_distance
        right_dist = self.radar.right_distance
        
        # Check for detections in warning range
        min_dist = RADAR_CONFIG['MIN_DISTANCE']
        max_dist = RADAR_CONFIG['MAX_DISTANCE']
        
        left_detected = self.radar.get_left_detected(min_dist, max_dist)
        right_detected = self.radar.get_right_detected(min_dist, max_dist)
        
        # Create radar data message
        radar_data = RadarData(
            left_distance=left_dist,
            right_distance=right_dist,
            left_detected=left_detected,
            right_detected=right_detected,
            crash_detected=self.radar.crash_detected,
            timestamp=time.time()
        )
        
        # Send to mobile app
        self.usb.send_radar_data(radar_data)
        self.updates_sent += 1
        
        # Log detections
        if left_detected or right_detected:
            side = "Left" if left_detected else "Right"
            if left_detected and right_detected:
                side = "Both"
            logger.debug(f"Radar detection: {side} side, L:{left_dist:.2f}m, R:{right_dist:.2f}m")
    
    def _process_gps_data(self):
        """Process GPS data and send to app"""
        position = self.gps.get_position()
        
        if self.gps.is_valid():
            # Create GPS data message
            gps_data = GPSData(
                latitude=position.latitude,
                longitude=position.longitude,
                altitude=position.altitude,
                speed=position.speed,
                satellites=position.satellites,
                timestamp=position.timestamp
            )
            
            # Send to mobile app
            self.usb.send_gps_data(gps_data)
    
    def _send_system_status(self):
        """Send system status to mobile app"""
        status = SystemStatus(
            camera_connected=self.camera.is_streaming(),
            radar_left_connected=self.radar.left_radar.running,
            radar_right_connected=self.radar.right_radar.running,
            gps_connected=self.gps.running,
            sms_connected=self.sms.running,
            battery_level=self._get_battery_level(),  # Implement this based on your hardware
            timestamp=time.time()
        )
        
        self.usb.send_system_status(status)
    
    def _trigger_emergency(self):
        """Trigger emergency sequence"""
        if self.emergency_mode:
            return  # Already in emergency
        
        logger.warning("CRASH DETECTED! Starting emergency sequence...")
        self.emergency_mode = True
        self.emergency_canceled = False
        
        # Get current location
        position = self.gps.get_position()
        
        # Send emergency alert to app
        self.usb.send_emergency_alert({
            'crash_detected': True,
            'latitude': position.latitude,
            'longitude': position.longitude,
            'timestamp': time.time()
        })
        
        # Start emergency countdown thread
        self.emergency_thread = threading.Thread(
            target=self._emergency_countdown,
            daemon=True,
            name="Emergency-Thread"
        )
        self.emergency_thread.start()
    
    def _emergency_countdown(self):
        """Emergency countdown sequence"""
        from config import EMERGENCY_CONFIG
        
        countdown = EMERGENCY_CONFIG['COUNTDOWN_SECONDS']
        
        while countdown > 0 and self.emergency_mode and not self.emergency_canceled:
            # Send countdown update
            self.usb.send_countdown_update(countdown)
            logger.info(f"Emergency countdown: {countdown} seconds")
            
            # Wait 1 second
            time.sleep(1)
            countdown -= 1
        
        # Check if emergency was canceled
        if self.emergency_canceled:
            logger.info("Emergency canceled by user")
            self.emergency_mode = False
            return
        
        # Countdown finished - send emergency SMS
        if self.emergency_mode:
            logger.error("EMERGENCY! Sending SMS...")
            
            # Get current location
            position = self.gps.get_position()
            
            # Send SMS with location
            if self.sms.running:
                success = self.sms.send_location_sms(
                    position.latitude,
                    position.longitude
                )
                if success:
                    logger.info("Emergency SMS sent successfully")
                else:
                    logger.error("Failed to send emergency SMS")
            
            # Reset emergency mode
            self.emergency_mode = False
    
    def cancel_emergency(self):
        """Cancel emergency sequence"""
        if self.emergency_mode:
            logger.info("Canceling emergency...")
            self.emergency_canceled = True
    
    def start_video_stream(self):
        """Start video streaming"""
        if not self.video_streaming:
            success = self.camera.start_stream()
            if success:
                self.video_streaming = True
                self.usb.send_video_status(True)
                logger.info("Video streaming started")
            else:
                logger.error("Failed to start video streaming")
    
    def stop_video_stream(self):
        """Stop video streaming"""
        if self.video_streaming:
            self.camera.stop_stream()
            self.video_streaming = False
            self.usb.send_video_status(False)
            logger.info("Video streaming stopped")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()
        sys.exit(0)
    
    def stop(self):
        """Stop the safety system"""
        logger.info("Stopping Motorcycle Safety System...")
        self.running = False
        
        # Stop video streaming
        if self.video_streaming:
            self.stop_video_stream()
        
        # Stop modules
        self.radar.stop()
        self.gps.disconnect()
        self.sms.disconnect()
        self.usb.disconnect()
        
        # Wait for threads
        if self.main_thread:
            self.main_thread.join(timeout=3)
        
        if self.emergency_thread:
            self.emergency_thread.join(timeout=3)
        
        # Log statistics
        runtime = time.time() - self.start_time
        logger.info(f"System ran for {runtime:.1f} seconds")
        logger.info(f"Sent {self.updates_sent} updates")
        logger.info("Motorcycle Safety System stopped")


def main():
    """Main entry point"""
    print("=" * 50)
    print("Motorcycle Safety System - Raspberry Pi 5")
    print("=" * 50)
    
    # Create and start system
    system = MotorcycleSafetySystem()
    
    if system.start():
        try:
            # Keep main thread alive
            while system.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nShutdown requested...")
        finally:
            system.stop()
    else:
        logger.error("Failed to start system")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
