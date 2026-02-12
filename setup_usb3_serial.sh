#!/bin/bash

echo "=========================================="
echo "Raspberry Pi 5 - USB 3.0 Serial Setup"
echo "=========================================="
echo ""
echo "This setup assumes:"
echo "1. USB-C port is used for POWER ONLY"
echo "2. USB 3.0 port (blue) connects to PHONE"
echo "3. USB 2.0 port connects to CAMERA"
echo ""

CURRENT_USER=$(whoami)

# 1. Update system
echo "Updating system..."
sudo apt update
sudo apt upgrade -y

# 2. Install required packages
echo "Installing packages..."
sudo apt install -y python3-serial python3-usb setserial

# 3. Configure USB
echo "Configuring USB..."
sudo tee -a /boot/firmware/config.txt > /dev/null << EOF

# USB Configuration for Motorcycle System
dtparam=usb_max_current_enable=1
max_usb_current=1
EOF

# 4. Create udev rules
echo "Creating udev rules..."
sudo tee /etc/udev/rules.d/99-motorcycle-usb.rules > /dev/null << EOF
# Motorcycle System USB Rules
SUBSYSTEM=="usb", ATTR{idVendor}=="0525", ATTR{idProduct}=="a4a7", MODE="0666"
SUBSYSTEM=="tty", KERNEL=="ttyUSB[0-9]*", SYMLINK+="ttyMotorcycleSerial", MODE="0666"
SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", SYMLINK+="ttyMotorcycleSerial", MODE="0666"
EOF

# 5. Set permissions
echo "Setting permissions..."
sudo usermod -a -G dialout $CURRENT_USER
sudo usermod -a -G plugdev $CURRENT_USER

# 6. Create startup script
echo "Creating startup script..."
sudo tee /usr/local/bin/start_usb_serial.sh > /dev/null << 'EOF'
#!/bin/bash
# Wait for USB to stabilize
sleep 5

# Check for connected USB devices
if ls /dev/ttyUSB* 1> /dev/null 2>&1; then
    echo "USB serial device detected"
    # Set permissions
    sudo chmod 666 /dev/ttyUSB*
    sudo chmod 666 /dev/ttyMotorcycleSerial 2>/dev/null || true
fi

# Start main application
cd /home/$USER/motorcycle_safety_system
python3 main.py
EOF

sudo chmod +x /usr/local/bin/start_usb_serial.sh

# 7. Create systemd service
echo "Creating systemd service..."
sudo tee /etc/systemd/system/motorcycle-system.service > /dev/null << EOF
[Unit]
Description=Motorcycle Safety System
After=multi-user.target network.target
Requires=network.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=/home/$CURRENT_USER/motorcycle_safety_system
ExecStart=/usr/local/bin/start_usb_serial.sh
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# 8. Enable services
echo "Enabling services..."
sudo systemctl daemon-reload
sudo systemctl enable motorcycle-system.service

# 9. Final instructions
echo ""
echo "=========================================="
echo "SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "CONNECTION GUIDE:"
echo "1. Power: USB-C port → 5V 3A power supply"
echo "2. Phone: USB 3.0 port (blue) → Phone (USB-A to USB-C cable)"
echo "3. Camera: USB 2.0 port (black) → Philips P506"
echo ""
echo "On phone, select 'File Transfer' mode when connected"
echo ""
echo "To test:"
echo "1. Connect everything"
echo "2. Reboot Pi: sudo reboot"
echo "3. Check connection: ls /dev/ttyMotorcycleSerial"
echo "4. Start system: sudo systemctl start motorcycle-system.service"
echo ""
read -p "Reboot now? (y/n): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    sudo reboot
fi
