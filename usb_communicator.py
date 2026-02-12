import serial
import threading
import queue
import time
import logging
from config import USB_SERIAL_PORT, USB_BAUDRATE, SAMPLE_RATE

class USBCommunicator:
    """Handles USB communication with Flutter app"""
    
    def __init__(self):
        self.serial_port = USB_SERIAL_PORT
        self.baudrate = USB_BAUDRATE
        self.serial_conn = None
        self.running = False
        self.write_thread = None
        self.read_thread = None
        
        # Queues for thread-safe communication
        self.write_queue = queue.Queue()
        self.command_callbacks = {}
        
        self.logger = logging.getLogger('USBCommunicator')
    
    def setup_usb_gadget(self):
        """
        Setup Raspberry Pi 5 as USB gadget
        Run these commands once on setup:
        
        1. Enable USB gadget mode in config.txt:
           dtoverlay=dwc2
           dtoverlay=uart4  # For serial over USB
           
        2. Create gadget serial function:
           sudo modprobe g_serial
           
        3. Set up on boot by adding to /etc/rc.local:
           modprobe g_serial
        """
        self.logger.info("Setting up USB Gadget mode...")
        
        # These commands would typically be run at boot
        # For now, we'll just log instructions
        self.logger.info("""
        To enable USB serial communication:
        
        1. Edit /boot/config.txt and add:
           dtoverlay=dwc2
           dtoverlay=uart4
           
        2. Create file /etc/systemd/system/usb-gadget.service:
           [Unit]
           Description=USB Gadget Serial
           After=multi-user.target
           
           [Service]
           Type=oneshot
           ExecStart=/sbin/modprobe g_serial
           
           [Install]
           WantedBy=multi-user.target
           
        3. Enable the service:
           sudo systemctl enable usb-gadget.service
        """)
    
    def connect(self):
        """Connect to USB serial port"""
        try:
            self.serial_conn = serial.Serial(
                port=self.serial_port,
                baudrate=self.baudrate,
                timeout=0.1
            )
            
            if self.serial_conn.is_open:
                self.logger.info(f"USB Serial connected on {self.serial_port}")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to connect USB serial: {e}")
            
        return False
    
    def start(self):
        """Start USB communication threads"""
        if not self.connect():
            # Try alternative USB port
            self.serial_port = '/dev/ttyACM0'
            if not self.connect():
                self.logger.error("Could not connect to any USB serial port")
                return False
        
        self.running = True
        
        # Start write thread
        self.write_thread = threading.Thread(target=self._write_loop)
        self.write_thread.daemon = True
        self.write_thread.start()
        
        # Start read thread (for commands from app)
        self.read_thread = threading.Thread(target=self._read_loop)
        self.read_thread.daemon = True
        self.read_thread.start()
        
        self.logger.info("USB communication started")
        return True
    
    def send_data(self, json_data):
        """Send JSON data to Flutter app"""
        if isinstance(json_data, dict):
            json_data = json.dumps(json_data)
        
        # Add newline for easier parsing in Flutter
        if not json_data.endswith('\n'):
            json_data += '\n'
        
        self.write_queue.put(json_data.encode('utf-8'))
    
    def _write_loop(self):
        """Background thread that sends data to app"""
        while self.running and self.serial_conn:
            try:
                if not self.write_queue.empty():
                    data = self.write_queue.get_nowait()
                    self.serial_conn.write(data)
                    self.serial_conn.flush()
                else:
                    time.sleep(1/SAMPLE_RATE)  # Control send rate
                    
            except queue.Empty:
                time.sleep(0.01)
            except Exception as e:
                self.logger.error(f"USB write error: {e}")
                time.sleep(0.1)
    
    def _read_loop(self):
        """Background thread that reads commands from app"""
        while self.running and self.serial_conn:
            try:
                if self.serial_conn.in_waiting > 0:
                    # Read line from app
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    
                    if line:
                        self._handle_app_command(line)
                        
            except Exception as e:
                self.logger.error(f"USB read error: {e}")
                time.sleep(0.1)
    
    def _handle_app_command(self, command):
        """Handle commands from Flutter app"""
        try:
            cmd_data = json.loads(command)
            cmd_type = cmd_data.get('type')
            
            self.logger.info(f"Received command from app: {cmd_type}")
            
            # Call registered callback for this command type
            if cmd_type in self.command_callbacks:
                self.command_callbacks[cmd_type](cmd_data)
                
        except json.JSONDecodeError:
            self.logger.warning(f"Invalid JSON from app: {command}")
        except Exception as e:
            self.logger.error(f"Error handling app command: {e}")
    
    def register_command_handler(self, command_type, callback):
        """Register callback for specific app commands"""
        self.command_callbacks[command_type] = callback
        self.logger.info(f"Registered handler for command: {command_type}")
    
    def stop(self):
        """Stop USB communication"""
        self.running = False
        
        if self.write_thread:
            self.write_thread.join(timeout=1.0)
        if self.read_thread:
            self.read_thread.join(timeout=1.0)
            
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        
        self.logger.info("USB communication stopped")
