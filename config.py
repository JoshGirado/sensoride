UART_CONFIG = {
    'GPS': {
        'port': '/dev/ttyAMA1',
        'baudrate': 9600,
        'timeout': 1
    },
    'SMS': {
        'port': '/dev/ttyAMA2',
        'baudrate': 115200,
        'timeout': 1
    },
    'RADAR_LEFT': {
        'port': '/dev/ttyAMA3',
        'baudrate': 115200,
        'timeout': 0.1
    },
    'RADAR_RIGHT': {
        'port': '/dev/ttyAMA4',
        'baudrate': 115200,
        'timeout': 0.1
    }
}

# USB Serial Configuration for mobile app communication
USB_CONFIG = {
    'port': '/dev/ttyACM0',  # Typical CDC ACM device
    'baudrate': 115200,
    'timeout': 1
}

# Radar Detection Settings
RADAR_CONFIG = {
    'MIN_DISTANCE': 0.5,  # meters
    'MAX_DISTANCE': 2.0,  # meters
    'CRASH_THRESHOLD': 0.4,  # meters
    'UPDATE_INTERVAL': 0.05  # seconds (20Hz)
}

# Camera Settings
CAMERA_CONFIG = {
    'width': 1280,
    'height': 720,
    'framerate': 30,
    'bitrate': 2500000,
    'gstreamer_pipeline': (
        'v4l2src device=/dev/video0 ! '
        'video/x-raw,width=1280,height=720,framerate=30/1 ! '
        'videoconvert ! '
        'video/x-raw,format=I420 ! '
        'jpegenc quality=85 ! '
        'rtpjpegpay ! '
        'application/x-rtp,media=video,encoding-name=JPEG,payload=96 ! '
        'udpsink host=127.0.0.1 port=5000'
    )
}

# GPS Settings
GPS_CONFIG = {
    'UPDATE_INTERVAL': 1.0,  # seconds
    'MIN_SATELLITES': 4  # Minimum satellites for valid fix
}

# Emergency Settings
EMERGENCY_CONFIG = {
    'COUNTDOWN_SECONDS': 5,
    'EMERGENCY_CONTACT': '+9947486229',  # Configure via app
    'SMS_MESSAGE': 'Motorcycle accident detected! Location: {lat}, {lon}'
}

