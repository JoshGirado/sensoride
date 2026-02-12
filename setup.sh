#!/bin/bash
# setup.sh - Raspberry Pi 5 Motorcycle Safety System Setup

echo "Setting up Motorcycle Safety System..."

# Update system
echo "Updating system..."
sudo apt update
sudo apt upgrade -y

# Install required packages
echo "Installing required packages..."
sudo apt install -y \
    python3-pip \
    python3-serial \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    v4l-utils \
    libcamera-apps

# Enable UART interfaces
echo "Configuring UART interfaces..."

# Backup original config.txt
sudo cp /boot/config.txt /boot/config.txt.backup

# Enable additional UARTs on Pi 5
sudo bash -c 'cat >> /boot/config.txt << EOF

# Motorcycle Safety System UART Configuration
# Enable UART0 (ttyAMA0) - Primary UART
enable_uart=1

# Enable additional UARTs (ttyAMA1-4) on Pi 5
dtoverlay=uart2
dtoverlay=uart3
dtoverlay=uart4
dtoverlay=uart5

# Disable Bluetooth to free up UART0 if needed
#dtoverlay=disable-bt
EOF'

source venv/bin/activate

# Install Python packages
echo "Installing Python packages..."
pip3 install -r requirements.txt

# Create systemd service
echo "Creating systemd service..."
sudo tee /etc/systemd/system/motorcycle-safety.service > /dev/null << EOF
[Unit]
Description=Motorcycle Safety System
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/motorcycle_safety_system
ExecStart=/usr/bin/python3 /home/pi/motorcycle_safety_system/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable service
sudo systemctl daemon-reload
sudo systemctl enable motorcycle-safety.service

# Set permissions for USB and UART
echo "Setting permissions..."
sudo usermod -a -G dialout sensoride
sudo usermod -a -G video sensoride

# Create data directory
mkdir -p /home/sensoride/motorcycle_safety_system/data

echo ""
echo "Setup complete!"
echo "Please reboot the Raspberry Pi: sudo reboot"
echo ""
echo "After reboot, system will start automatically."
echo "To check status: sudo systemctl status motorcycle-safety"
echo "To view logs: tail -f /home/pi/motorcycle_safety_system/motorcycle_safety.log"
