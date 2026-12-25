#!/bin/bash
# Uninstall the systemd service

SERVICE_FILE="/etc/systemd/system/ipad-dashboard.service"

echo "🗑️  Uninstalling iPad Dashboard Service..."

# Check if running with sudo
if [ "$EUID" -ne 0 ]; then 
    echo "⚠️  This script needs sudo privileges"
    echo "   Run with: sudo ./uninstall_service.sh"
    exit 1
fi

# Stop service
systemctl stop ipad-dashboard.service 2>/dev/null

# Disable service
systemctl disable ipad-dashboard.service 2>/dev/null

# Remove service file
if [ -f "$SERVICE_FILE" ]; then
    rm "$SERVICE_FILE"
    echo "✅ Service file removed"
else
    echo "ℹ️  Service file not found"
fi

# Reload systemd
systemctl daemon-reload

echo ""
echo "✅ Uninstallation complete!"
echo ""
