#!/bin/bash

echo "=========================================="
echo "Fixing Raspberry Pi 5 USB Gadget Mode"
echo "=========================================="

# Get current user
CURRENT_USER=$(whoami)
echo "User: $CURRENT_USER"

# 1. Update system
echo "Updating packages..."
sudo apt update
sudo apt install -y raspberrypi-kernel-headers

# 2. Enable modules
echo "Enabling kernel modules..."
if ! grep -q "dwc2" /etc/modules; then
    echo "dwc2" | sudo tee -a /etc/modules
fi

if ! grep -q "g_serial" /etc/modules; then
    echo "g_serial" | sudo tee -a /etc/modules
fi

# 3. Load modules now
echo "Loading modules..."
sudo modprobe -v dwc2
sudo modprobe -v g_serial

# 4. Check if device appears
echo "Checking for /dev/ttyGS0..."
sleep 2
if [ -e /dev/ttyGS0 ]; then
    echo "✓ /dev/ttyGS0 found!"
    
    # Set permissions
    sudo chmod 666 /dev/ttyGS0
    
    # Create symlink
    sudo ln -sf /dev/ttyGS0 /dev/serial0
    
    # Create udev rule
    echo "Creating udev rule..."
    sudo tee /etc/udev/rules.d/98-usb-gadget.rules > /dev/null << EOF
KERNEL=="ttyGS0", MODE="0666", SYMLINK+="ttyMotorcycleGadget"
EOF
    
    sudo udevadm control --reload-rules
    sudo udevadm trigger
    
    echo "✓ Permissions and symlinks set"
else
    echo "✗ /dev/ttyGS0 still not found"
    echo "Checking kernel messages..."
    dmesg | tail -20 | grep -i "serial\|gadget\|dwc"
fi

# 5. Create systemd service for auto-start
echo "Creating systemd service..."
sudo tee /etc/systemd/system/usb-gadget-serial.service > /dev/null << EOF
[Unit]
Description=USB Gadget Serial Device
After=multi-user.target
Requires=sys-devices-virtual-tty-ttyGS0.device

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh -c 'modprobe g_serial && chmod 666 /dev/ttyGS0'
ExecStop=/bin/sh -c 'modprobe -r g_serial'

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable usb-gadget-serial.service
sudo systemctl start usb-gadget-serial.service

# 6. Check service status
echo "Service status:"
sudo systemctl status usb-gadget-serial.service

# 7. Final check
echo ""
echo "=========================================="
echo "FINAL CHECKLIST:"
echo "=========================================="
echo "1. Modules loaded:"
lsmod | grep -E "(dwc2|g_serial)" && echo "✓" || echo "✗"
echo ""
echo "2. Device exists:"
ls -la /dev/ttyGS0 2>/dev/null && echo "✓" || echo "✗"
echo ""
echo "3. Symlink created:"
ls -la /dev/serial0 2>/dev/null && echo "✓" || echo "✗"
echo ""
echo "4. User in dialout group:"
groups $CURRENT_USER | grep dialout && echo "✓" || echo "✗ - run: sudo usermod -a -G dialout $CURRENT_USER"
echo ""
echo "5. Service running:"
systemctl is-active usb-gadget-serial.service && echo "✓" || echo "✗"
echo ""
echo "=========================================="
echo "If /dev/ttyGS0 still doesn't exist:"
echo "1. Check USB cable connection"
echo "2. Try different USB port on Pi"
echo "3. Reboot: sudo reboot"
echo "=========================================="
