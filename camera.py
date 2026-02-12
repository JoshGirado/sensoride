import subprocess
import threading
import time
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CameraStreamer:
    """Camera streamer using GStreamer"""
    
    def __init__(self):
        """Initialize camera streamer"""
        self.gst_process: Optional[subprocess.Popen] = None
        self.streaming = False
        self.stream_thread: Optional[threading.Thread] = None
        
        # Load configuration
        from config import CAMERA_CONFIG
        self.pipeline = CAMERA_CONFIG['gstreamer_pipeline']
        
    def start_stream(self) -> bool:
        """
        Start GStreamer video stream
        
        Returns:
            bool: True if stream started successfully
        """
        if self.streaming:
            logger.warning("Camera already streaming")
            return True
        
        try:
            # Build GStreamer pipeline
            # This creates a UDP stream on port 5000
            # Mobile app should connect to Raspberry Pi's IP on this port
            gst_command = [
                'gst-launch-1.0',
                '-v',
                'v4l2src', 'device=/dev/video0',
                '!', 'video/x-raw,width=1280,height=720,framerate=30/1',
                '!', 'videoconvert',
                '!', 'video/x-raw,format=I420',
                '!', 'jpegenc', 'quality=85',
                '!', 'rtpjpegpay',
                '!', 'udpsink', 'host=127.0.0.1', 'port=5000'
            ]
            
            # Alternative pipeline for better performance on Pi 5:
            # Uses hardware acceleration when available
            gst_command_alt = [
                'gst-launch-1.0',
                '-v',
                'v4l2src', 'device=/dev/video0',
                '!', 'video/x-raw,width=1280,height=720,framerate=30/1',
                '!', 'videoconvert',
                '!', 'v4l2h264enc',  # Hardware encoder if available
                '!', 'h264parse',
                '!', 'rtph264pay', 'config-interval=1', 'pt=96',
                '!', 'udpsink', 'host=127.0.0.1', 'port=5000'
            ]
            
            logger.info("Starting GStreamer pipeline...")
            self.gst_process = subprocess.Popen(
                gst_command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait a moment to check if process started
            time.sleep(2)
            
            if self.gst_process.poll() is None:
                self.streaming = True
                
                # Start monitoring thread
                self.stream_thread = threading.Thread(
                    target=self._monitor_stream,
                    daemon=True,
                    name="Camera-Stream-Thread"
                )
                self.stream_thread.start()
                
                logger.info("Camera stream started successfully")
                return True
            else:
                stdout, stderr = self.gst_process.communicate()
                logger.error(f"GStreamer failed to start: {stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Camera start error: {e}")
            return False
    
    def _monitor_stream(self):
        """Monitor GStreamer process"""
        while self.streaming and self.gst_process:
            try:
                # Check if process is still running
                if self.gst_process.poll() is not None:
                    logger.error("GStreamer process stopped unexpectedly")
                    self.streaming = False
                    break
                    
                # Read output (non-blocking)
                try:
                    line = self.gst_process.stderr.readline()
                    if line:
                        logger.debug(f"GStreamer: {line.strip()}")
                except:
                    pass
                    
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Camera monitor error: {e}")
                break
    
    def stop_stream(self):
        """Stop camera stream"""
        self.streaming = False
        
        if self.gst_process:
            try:
                # Send SIGTERM to GStreamer
                self.gst_process.terminate()
                
                # Wait for process to end
                try:
                    self.gst_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    logger.warning("GStreamer didn't terminate, forcing kill")
                    self.gst_process.kill()
                    
            except Exception as e:
                logger.error(f"Camera stop error: {e}")
            finally:
                self.gst_process = None
        
        if self.stream_thread:
            self.stream_thread.join(timeout=2)
        
        logger.info("Camera stream stopped")
    
    def is_streaming(self) -> bool:
        """Check if camera is streaming"""
        return self.streaming and self.gst_process is not None
    
    def get_stream_info(self) -> dict:
        """Get stream information"""
        return {
            'streaming': self.is_streaming(),
            'protocol': 'RTP/UDP',
            'port': 5000,
            'format': 'JPEG',
            'resolution': '1280x720',
            'fps': 30
        }
