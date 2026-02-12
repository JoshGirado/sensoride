import subprocess
import threading
import logging
from config import CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS, VIDEO_BITRATE

class CameraStreamer:
    """Handles GStreamer video streaming"""
    
    def __init__(self):
        self.gst_process = None
        self.is_streaming = False
        self.logger = logging.getLogger('CameraStreamer')
        
        # RTP ports for video streaming
        self.video_port = 5000
        
    def build_gstreamer_pipeline(self):
        """
        Build GStreamer pipeline for Philips P506
        Using v4l2src for USB camera
        """
        # For USB camera - use v4l2src
        pipeline = (
            f"v4l2src device=/dev/video0 ! "
            f"video/x-raw,width={CAMERA_WIDTH},height={CAMERA_HEIGHT},framerate={CAMERA_FPS}/1 ! "
            f"videoconvert ! "
            f"videoscale ! "
            f"video/x-raw,width=1280,height=720 ! "  # Scale down for lower latency
            f"x264enc speed-preset=ultrafast tune=zerolatency bitrate={VIDEO_BITRATE} ! "
            f"h264parse ! "
            f"rtph264pay config-interval=1 pt=96 ! "
            f"udpsink host=127.0.0.1 port={self.video_port}"
        )
        
        return pipeline
    
    def start_stream(self):
        """Start GStreamer pipeline in background"""
        try:
            pipeline = self.build_gstreamer_pipeline()
            
            self.logger.info(f"Starting GStreamer pipeline on port {self.video_port}")
            self.logger.info(f"Pipeline: {pipeline}")
            
            # Start GStreamer process
            self.gst_process = subprocess.Popen(
                ['gst-launch-1.0', '-v'] + pipeline.split(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            self.is_streaming = True
            
            # Monitor process in background thread
            monitor_thread = threading.Thread(target=self._monitor_process)
            monitor_thread.daemon = True
            monitor_thread.start()
            
            self.logger.info("Camera stream started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start camera stream: {e}")
            return False
    
    def _monitor_process(self):
        """Monitor GStreamer process for errors"""
        while self.is_streaming and self.gst_process:
            if self.gst_process.poll() is not None:
                self.logger.error("GStreamer process stopped unexpectedly")
                self.is_streaming = False
                break
            time.sleep(1)
    
    def stop_stream(self):
        """Stop GStreamer pipeline"""
        self.is_streaming = False
        
        if self.gst_process:
            self.gst_process.terminate()
            try:
                self.gst_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.gst_process.kill()
            
            self.gst_process = None
            self.logger.info("Camera stream stopped")
    
    def get_stream_info(self):
        """Get stream information for Flutter app"""
        return {
            'type': 'camera_stream',
            'protocol': 'rtp',
            'host': '127.0.0.1',  # Localhost - app should connect via USB network
            'port': self.video_port,
            'codec': 'h264',
            'width': 1280,
            'height': 720,
            'fps': CAMERA_FPS
        }
