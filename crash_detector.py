import time
import threading
import logging
from config import DISTANCE_THRESHOLDS, CRASH_COUNTDOWN

class CrashDetector:
    """Monitors distances and detects potential crashes"""
    
    def __init__(self, sms_handler, gps_handler):
        self.sms_handler = sms_handler
        self.gps_handler = gps_handler
        self.crash_detected = False
        self.crash_countdown_active = False
        self.countdown_thread = None
        self.crash_callback = None
        self.logger = logging.getLogger('CrashDetector')
        
        # Crash detection thresholds
        self.crash_threshold = DISTANCE_THRESHOLDS['CRASH']
        
    def update_distances(self, left_distance, right_distance):
        """
        Update distances and check for crash conditions
        
        Returns:
            dict: Status information for app
        """
        # Check if either sensor detects crash distance
        crash_side = None
        if left_distance <= self.crash_threshold:
            crash_side = 'left'
        elif right_distance <= self.crash_threshold:
            crash_side = 'right'
        
        # Determine zone for each side
        left_zone = self._get_distance_zone(left_distance)
        right_zone = self._get_distance_zone(right_distance)
        
        # Handle crash detection
        status = {
            'left': {
                'distance': left_distance,
                'zone': left_zone,
                'warning': left_zone == 'CRASH'
            },
            'right': {
                'distance': right_distance,
                'zone': right_zone,
                'warning': right_zone == 'CRASH'
            },
            'crash_detected': False,
            'crash_side': None,
            'countdown_active': self.crash_countdown_active
        }
        
        if crash_side and not self.crash_countdown_active:
            self.logger.warning(f"Crash detected on {crash_side} side: {min(left_distance, right_distance):.2f}m")
            status['crash_detected'] = True
            status['crash_side'] = crash_side
            self._start_crash_countdown(crash_side)
        
        return status
    
    def _get_distance_zone(self, distance):
        """Determine which zone the distance falls into"""
        if distance <= DISTANCE_THRESHOLDS['CRASH']:
            return 'CRASH'
        elif distance <= DISTANCE_THRESHOLDS['DANGER']:
            return 'DANGER'
        elif distance <= DISTANCE_THRESHOLDS['WARNING']:
            return 'WARNING'
        elif distance <= DISTANCE_THRESHOLDS['SAFE']:
            return 'SAFE'
        else:
            return 'CLEAR'
    
    def _start_crash_countdown(self, crash_side):
        """Start 5-second countdown before sending emergency SMS"""
        if self.crash_countdown_active:
            return
        
        self.crash_countdown_active = True
        self.countdown_thread = threading.Thread(
            target=self._crash_countdown,
            args=(crash_side,)
        )
        self.countdown_thread.daemon = True
        self.countdown_thread.start()
        
        # Notify app
        if self.crash_callback:
            self.crash_callback({
                'type': 'crash_countdown_started',
                'side': crash_side,
                'countdown': CRASH_COUNTDOWN
            })
    
    def _crash_countdown(self, crash_side):
        """Countdown thread that sends SMS if not cancelled"""
        countdown = CRASH_COUNTDOWN
        
        while countdown > 0 and self.crash_countdown_active:
            # Notify app every second
            if self.crash_callback:
                self.crash_callback({
                    'type': 'crash_countdown_update',
                    'side': crash_side,
                    'countdown': countdown
                })
            
            time.sleep(1)
            countdown -= 1
        
        # If countdown completed (not cancelled), send emergency SMS
        if countdown == 0 and self.crash_countdown_active:
            self._send_emergency_alert(crash_side)
        
        # Reset for next detection
        self.crash_countdown_active = False
    
    def cancel_crash_countdown(self):
        """Cancel the crash countdown (called from app)"""
        if self.crash_countdown_active:
            self.crash_countdown_active = False
            self.logger.info("Crash countdown cancelled by user")
            
            if self.crash_callback:
                self.crash_callback({
                    'type': 'crash_countdown_cancelled'
                })
    
    def _send_emergency_alert(self, crash_side):
        """Send emergency SMS with location"""
        location = self.gps_handler.get_location()
        
        if location['valid']:
            additional_info = f"Crash detected on {crash_side} side"
            success = self.sms_handler.send_emergency_sms(location, additional_info)
            
            if success:
                self.logger.info("Emergency SMS sent successfully")
            else:
                self.logger.error("Failed to send emergency SMS")
        else:
            self.logger.error("Cannot send SMS: No valid GPS location")
        
        # Notify app
        if self.crash_callback:
            self.crash_callback({
                'type': 'emergency_sms_sent',
                'success': success,
                'location': location
            })
    
    def set_crash_callback(self, callback):
        """Set callback function for crash events"""
        self.crash_callback = callback
