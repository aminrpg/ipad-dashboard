#!/bin/bash
# Install dashboard as a systemd service
set -e

SERVICE_FILE="/etc/systemd/system/ipad-dashboard.service"
INSTALL_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "📦 Installing iPad Dashboard Service..."

# Check if running with sudo
if [ "$EUID" -ne 0 ]; then 
    echo "⚠️  This script needs sudo privileges to install systemd service"
    echo "   Run with: sudo ./install_service.sh"
    exit 1
fi

# Get the actual user (not root)
ACTUAL_USER=${SUDO_USER:-${USER:-root}}
# Use current directory as install directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Check if directory exists
if [ ! -d "$INSTALL_DIR" ]; then
    echo "❌ Directory $INSTALL_DIR does not exist"
    echo "   Please extract the dashboard files first"
    exit 1
fi

# Refuse to overwrite an existing unit, including a symlink.
if [ -e "$SERVICE_FILE" ] || [ -L "$SERVICE_FILE" ]; then
    echo "❌ Service file already exists; leaving it unchanged: $SERVICE_FILE"
    exit 1
fi
if [ ! -f "$INSTALL_DIR/src/backend.py" ]; then
    echo "❌ backend.py not found in $INSTALL_DIR/src"
    exit 1
fi
# Prevent an existing file from being overwritten in a race.
set -o noclobber
cat > "$SERVICE_FILE" << EOF
[Unit]
Description=iPad Dashboard Server
After=network.target

[Service]
Type=simple
User=$ACTUAL_USER
WorkingDirectory=$INSTALL_DIR/src
ExecStart=/usr/bin/python3 $INSTALL_DIR/src/backend.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

echo "✅ Service file created: $SERVICE_FILE"

# Reload systemd
systemctl daemon-reload

# Enable service
systemctl enable ipad-dashboard.service

# Start service
systemctl start ipad-dashboard.service

# Check status
sleep 2
systemctl status ipad-dashboard.service --no-pager

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Installation complete!"
echo ""
echo "📋 Useful commands:"
echo "   sudo systemctl status ipad-dashboard   # Check status"
echo "   sudo systemctl stop ipad-dashboard     # Stop server"
echo "   sudo systemctl start ipad-dashboard    # Start server"
echo "   sudo systemctl restart ipad-dashboard  # Restart server"
echo "   sudo journalctl -u ipad-dashboard -f   # View logs"
echo ""
