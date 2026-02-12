import json
import time
from config import DISTANCE_THRESHOLDS

class DataPackager:
    """Packages all system data into JSON for Flutter app"""
    
    @staticmethod
    def create_sensor_packet(distances, gps_data, system_status):
        """
        Create main sensor data packet
        
        Args:
            distances: Dict with left/right distances
            gps_data: GPS location data
            system_status: System status information
        """
        packet = {
            'type': 'sensor_data',
            'timestamp': time.time(),
            'data': {
                'radar': {
                    'left': {
                        'distance': distances.get('left', 999.0),
                        'zone': DataPackager._get_distance_zone(distances.get('left', 999.0)),
                        'color': DataPackager._get_zone_color(distances.get('left', 999.0))
                    },
                    'right': {
                        'distance': distances.get('right', 999.0),
                        'zone': DataPackager._get_distance_zone(distances.get('right', 999.0)),
                        'color': DataPackager._get_zone_color(distances.get('right', 999.0))
                    }
                },
                'gps': {
                    'latitude': gps_data.get('latitude', 0.0),
                    'longitude': gps_data.get('longitude', 0.0),
                    'speed': gps_data.get('speed', 0.0),
                    'altitude': gps_data.get('altitude', 0.0),
                    'timestamp': gps_data.get('timestamp', ''),
                    'valid': gps_data.get('valid', False)
                },
                'system': system_status
            }
        }
        
        return json.dumps(packet)
    
    @staticmethod
    def create_crash_packet(crash_data):
        """Create crash detection packet"""
        packet = {
            'type': 'crash_alert',
            'timestamp': time.time(),
            'data': crash_data
        }
        return json.dumps(packet)
    
    @staticmethod
    def create_camera_info_packet(camera_info):
        """Create camera stream information packet"""
        packet = {
            'type': 'camera_info',
            'timestamp': time.time(),
            'data': camera_info
        }
        return json.dumps(packet)
    
    @staticmethod
    def create_system_status_packet(status, message):
        """Create system status packet"""
        packet = {
            'type': 'system_status',
            'timestamp': time.time(),
            'data': {
                'status': status,  # 'ready', 'error', 'warning'
                'message': message
            }
        }
        return json.dumps(packet)
    
    @staticmethod
    def _get_distance_zone(distance):
        """Get zone name for distance"""
        if distance <= DISTANCE_THRESHOLDS['CRASH']:
            return 'crash'
        elif distance <= DISTANCE_THRESHOLDS['DANGER']:
            return 'danger'
        elif distance <= DISTANCE_THRESHOLDS['WARNING']:
            return 'warning'
        elif distance <= DISTANCE_THRESHOLDS['SAFE']:
            return 'safe'
        else:
            return 'clear'
    
    @staticmethod
    def _get_zone_color(distance):
        """Get color for distance zone (matches Flutter app)"""
        if distance <= DISTANCE_THRESHOLDS['CRASH']:
            return '#FF0000'  # Red
        elif distance <= DISTANCE_THRESHOLDS['DANGER']:
            return '#FF4500'  # Orange-Red
        elif distance <= DISTANCE_THRESHOLDS['WARNING']:
            return '#FFFF00'  # Yellow
        elif distance <= DISTANCE_THRESHOLDS['SAFE']:
            return '#00FF00'  # Green
        else:
            return '#00FF00'  # Green for clear
