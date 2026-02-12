import serial
import threading
import time
import logging
from enum import Enum
from dataclasses import dataclass
from typing import Optional

class RadarSide(Enum):
    LEFT = "left"
    RIGHT = "right"

@dataclass
class RadarData:
    distance: Optional[float] = None
    velocity: Optional[float] = None
    angle: Optional[float] = None
    signal_strength: Optional[float] = None
    timestamp: float = 0.0

class LD6001ARadar:
    """Interface for LD6001A radar sensor."""
    
    # Based on LD6001A protocol documentation
    HEADER = b'\x53\x59'
    FOOTER = b'\x54\x43'
    
    def __init__(self, port: str, baudrate: int = 256000):
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        self.running = False
        self.current_data = RadarData()
        self.lock = threading.Lock()
        self.thread = None
        
    def connect(self):
        """Establish serial connection."""
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.1
            )
            logging.info(f"Connected to radar at {self.port}")
            return True
        except Exception as e:
            logging.error(f"Failed to connect to radar {self.port}: {e}")
            return False
    
    def _parse_data_packet(self, packet: bytes) -> Optional[RadarData]:
        """Parse LD6001A data packet."""
        if len(packet) < 20:  # Minimum packet length
            return None
            
        try:
            # Parse distance (bytes 4-7, little-endian float)
            distance_raw = packet[4:8]
            distance = float(int.from_bytes(distance_raw, 'little')) / 100.0  # Convert to meters
            
            # Parse velocity (bytes 8-11)
            velocity_raw = packet[8:12]
            velocity = float(int.from_bytes(velocity_raw, 'little', signed=True)) / 100.0
            
            # Parse angle (bytes 12-15)
            angle_raw = packet[12:16]
            angle = float(int.from_bytes(angle_raw, 'little', signed=True)) / 100.0
            
            # Parse signal strength (bytes 16-19)
            signal_raw = packet[16:20]
            signal_strength = float(int.from_bytes(signal_raw, 'little'))
            
            return RadarData(
                distance=distance,
                velocity=velocity,
                angle=angle,
                signal_strength=signal_strength,
                timestamp=time.time()
            )
            
        except Exception as e:
            logging.error(f"Failed to parse radar packet: {e}")
            return None
    
    def _read_loop(self):
        """Continuous reading thread."""
        buffer = bytearray()
        
        while self.running and self.serial:
            try:
                # Read available data
                if self.serial.in_waiting > 0:
                    chunk = self.serial.read(self.serial.in_waiting)
                    buffer.extend(chunk)
                    
                    # Look for complete packets
                    while len(buffer) >= 24:  # Minimum packet size
                        # Find header
                        header_idx = buffer.find(self.HEADER)
                        if header_idx == -1:
                            buffer.clear()
                            break
                            
                        # Remove bytes before header
                        if header_idx > 0:
                            buffer = buffer[header_idx:]
                            
                        # Check if we have complete packet
                        if len(buffer) >= 24:
                            # Verify footer
                            if buffer[22:24] == self.FOOTER:
                                packet = buffer[:24]
                                data = self._parse_data_packet(packet)
                                
                                if data:
                                    with self.lock:
                                        self.current_data = data
                                
                                # Remove processed packet
                                buffer = buffer[24:]
                            else:
                                # Invalid packet, skip first byte
                                buffer = buffer[1:]
                
                time.sleep(0.001)  # Prevent CPU overload
                
            except Exception as e:
                logging.error(f"Radar read error: {e}")
                time.sleep(0.1)
    
    def start(self):
        """Start radar reading."""
        if not self.connect():
            return False
            
        self.running = True
        self.thread = threading.Thread(target=self._read_loop, daemon=True)
        self.thread.start()
        return True
    
    def stop(self):
        """Stop radar reading."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        if self.serial:
            self.serial.close()
    
    def get_distance(self) -> Optional[float]:
        """Get current distance measurement."""
        with self.lock:
            return self.current_data.distance if self.current_data else None

class RadarManager:
    """Manages left and right radar sensors."""
    
    def __init__(self, left_uart_port: str, right_uart_port: str):
        self.left_radar = LD6001ARadar(left_uart_port)
        self.right_radar = LD6001ARadar(right_uart_port)
        self.running = False
        
    def start(self):
        """Start both radar sensors."""
        logging.info("Starting radar sensors")
        left_started = self.left_radar.start()
        right_started = self.right_radar.start()
        
        self.running = left_started and right_started
        return self.running
    
    def stop(self):
        """Stop both radar sensors."""
        self.running = False
        self.left_radar.stop()
        self.right_radar.stop()
    
    def get_distance(self, side: RadarSide) -> Optional[float]:
        """Get distance from specified radar."""
        if side == RadarSide.LEFT:
            return self.left_radar.get_distance()
        else:
            return self.right_radar.get_distance()
    
    def get_both_distances(self) -> tuple:
        """Get distances from both radars."""
        return (
            self.left_radar.get_distance(),
            self.right_radar.get_distance()
        )
