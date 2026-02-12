sudo apt install -y python3 python3-pip python3-venv git
python3 --version
pip install flask
mkdir motorcycle_safety
cd motorcycle_safety
python3 -m venv venv
source venv/bin/activate
pip install flask
--resume-retries
resume
pip install flask
sudo apt install -y python3-opencv
pythong3 -c "import cv2; print(cv2._version_)"
python3 -c "import cv2; print(cv2._version_)"
pip install pyserial
sudo apt install -y gpsd gpsd-clients
sudo apt install -y minicom
sudo nano /boot/firmware/config.txt
sudo reboot
ls /dev/ttyAMA*
shutdown
config.py
Shutdown
P.shutdown
shutdown
usb_max_current_enable=1
set usb_max_current_enable=1
nano config.txt
shutdown
nano config.txt
nano safety.py
nano safety_system.py
nano radar_manager.py
nano gps_handler.py
nano camera_streamer.py
nano sms_handler.py
nano crash_detector.py
sudo apt install python3-pip python3-venv
sudo apt install gstreamer1.0-tools gstreamer1.0-plugins-good gstreamer1.0-plugins-bad gstreamer1.0-plugins-ugly gstreamer1.0-libav
pip3 install pyserial pynmea2 websockets
nano app_websocket_server.py]
nano app_websocket_server.py
[200~gst-launch-1.0 v4l2src device=/dev/video0 ! video/x-raw,width=1920,height=1080,framerate=30/1 ! videoconvert ! v4l2h264enc extra-controls="encode,frame_level_rate_control_enable=1,h264_profile=4,h264_level=13" bitrate=5000000 ! h264parse ! rtph264pay config-interval=1 pt=96 ! queue ! rtspclientsink location=rtsp://0.0.0.0:8554/stream protocols=udp latency=0~
nano camera_streamer.py
nano config.txt
nano config.py
nano uart_manager.py
nano config.txt
nano gps_handler.py
nano sms_handler.py
nano camera_streamer.py
nano crash_detector.py
nano data_packager.py
nano usb_communicator.py
sudo nano /boot/config.txt
sudo nano boot/firmware/config.txt
sudo nano /etc/modules
[200~sudo nano /etc/systemd/system/usb-gadget.service
sudo nano /etc/systemd/system/usb-gadget.service
sudo systemctl daemon-reload
sudo systemctl enable usb-gadget.service
sudo systemctl start usb-gadget.service
sudo systemctl status usb-gadget.service
sudo nano /etc/udev/rules.d/99-usb-gadget.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
sudo usermod -a -G dialout pi
whoami
sudo usermod -a -G dialout sensoride
sudo ln -sf /dev/ttyGS0 /dev/serial0
sudo chmod 666 /dev/ttyGS0
lsmod | grep g_serial
dmesg | grep -i "gadget\|serial\|dwc2"
ls /dev/tty*
sudo modprobe g_serial
ls /dev/ttyGS0
sudo modprobe dwc2
sudo modprobe g_serial
cat /boot/config.txt | grep "dtoverlay"
sudo nano /boot/config.txt
sudo nano /boot/firmware/config.txt
nano setup_usb_gadget_bookworm.sh
sudo apt update
sudo apt upgrade -y
sudo apt install -y raspberrypi-kernel raspberrypi-kernel-headers                     linux-modules-extra-$(uname -r)                     usbutils
sudo chmod 666 /dev/ttyGS0
lsmod | grep g_serial
ls -la /dev/ttyGS0
sudo screen /dev/ttyGS0 115200
#!/bin/bash
sudo modprobe g_serial
V
sudo modprobe g_serial
lsmod | grep g_serial
dmesg | grep -i "gadget\|serial\|dwc2"
cat /boot/config.txt | grep "dtoverlay"
cat /boot/config.txt
cat /boot/firmware/config.txt
nano fix_usb_gadget.sh
chmod +x fix_usb_gadget.sh
sudo ./fix_usb_gadget.sh
ls /dev/ttyACM*
sudo sed -i '/dtoverlay=dwc2/d' /boot/firmware/config.txt
sudo sed -i '/dtoverlay=uart4/d' /boot/firmware/config.txt
sudo sed -i '/g_serial/d' /etc/modules
sudo sed -i '/dwc2/d' /etc/modules
sudo systemctl disable usb-gadget-serial.service 2>/dev/null
sudo apt update
sudo apt install -y usbutils setserial
sudo nano /etc/udev/rules.d/99-usb-serial.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
sudo nano /boot/firmware/config.txt
nano setup_usb3_serial.sh
chmod +x setup_usb3_serial.sh
nano setup_usb3_serial.sh
nano usb.communicator.py
nano data_packager.py
nano usb_communicator.py
nano main.py
pip install pyserial pynmea2 python-json-logger psutil
sudo apt install gstreamer1.0-tools                  gstreamer1.0-plugins-good                  gstreamer1.0-plugins-bad                  gstreamer1.0-plugins-ugly                  gstreamer1.0-libav
sudo apt install libcomposite
sudo systemctl enable motorcycle-safety.service
pip install pyserial pynmea2 python-json-logger psutil
nano config.py
nano usb_comm.py
nano radar.py
nano gpy.py
nano gps.py
nano sms.py
nano camera.py
nano main.py
nano requirements.txt
# Raspberry Pi 5 Motorcycle Safety System
# Required Python packages
# Serial communication
pyserial>=3.5
# GPS NMEA parsing
pynmea2>=1.18.0
# JSON handling (built-in, but ensure version)
# No external package needed
# Logging (built-in)
# No external package needed
# Threading (built-in)
# No external package needed
# Optional: For better performance monitoring
psutil>=5.9.0
# Install with: pip install -r requirements.txt
nano requirements.txt
pip install -r requirements.txt
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
nano setup.sh
nano setu[.sh
nano setup.sh
git clone <repository-url>
cd motorcycle_safety_system
git clone <repository-url>
chmod +x setup.sh
./setup.sh
nano setup.sh
source /venv/bin/activate
source venv/bin/activate
nano python3 -m venv venv
python3 -m venv venv
chmod +x setup.sh
./setup.sh
nano setup.sh
chmod +x setup.sh
./setup.sh
chmod +x setup.sh
./setup.sh
sudo reboot
systemctl reboot -i
systemd-inhibit
sudo reboot
sudo apt list --upgradable
sudo apt --fix-broken install
sudo kill -9 2110
sudo rm /var/lib/dpkg/lock-frontend
sudo rm /var/lib/dpkg/lock
sudo rm /var/lib/apt/lists/lock
sudo dpkg --configure -a
sudo apt --fix-broken install
sudo apt update
chmod +x fix-apt.sh
./fix-apt.sh
chmod +x setup.sh
./setup.sh
nano setup.sh
chmod +x setup.sh
./setup.sh
cd motorcycle_safety_system
git remote -v
cd ~/motorcycle_safety_system
git init
git add
git add -A
git add -v
git add src/
git add main.py
ls -la
pwd
git init
git status
git add
git add .
git add -A
git add *.py
git add .py
git add --all
git status
git log -1
ls -la
pwd
ls -la data/
ls -la ~/motorcycle_safety_system/
find . -name "*.py"
nano main.oy
nano main.py
cd ..
nano main.py
cd motorcycle_safety_system
nano main.py
cd ..
ls -la main.py
