#!/bin/bash
# Script to deploy dashboard to Raspberry Pi

echo "🚀 iPad Dashboard Deployment Script"
echo "====================================="

# Configuration
PI_USER="pi"
PI_HOST="192.168.1.15"
REMOTE_DIR="ipad_dashboard"
LOCAL_DIR="$(cd "$(dirname "$0")" && pwd)"

echo ""
read -p "Enter Raspberry Pi IP address [default: $PI_HOST]: " input_host
if [ ! -z "$input_host" ]; then
    PI_HOST="$input_host"
fi

echo ""
echo "📦 Copying files to $PI_USER@$PI_HOST:~/$REMOTE_DIR/"
echo ""

# Create remote directory
ssh $PI_USER@$PI_HOST "mkdir -p ~/$REMOTE_DIR/photos"

# Copy files
scp "$LOCAL_DIR/index.html" $PI_USER@$PI_HOST:~/$REMOTE_DIR/
scp "$LOCAL_DIR/backend.py" $PI_USER@$PI_HOST:~/$REMOTE_DIR/
scp "$LOCAL_DIR/README.md" $PI_USER@$PI_HOST:~/$REMOTE_DIR/
scp "$LOCAL_DIR/photos/README.txt" $PI_USER@$PI_HOST:~/$REMOTE_DIR/photos/

# Copy photos if any
if ls "$LOCAL_DIR/photos/"*.{jpg,jpeg,png,gif} 1> /dev/null 2>&1; then
    echo "📷 Copying photos..."
    scp "$LOCAL_DIR/photos/"*.{jpg,jpeg,png,gif} $PI_USER@$PI_HOST:~/$REMOTE_DIR/photos/ 2>/dev/null
fi

echo ""
echo "✅ Files copied successfully!"
echo ""
echo "📋 Next steps:"
echo "   1. SSH to your Pi: ssh $PI_USER@$PI_HOST"
echo "   2. Go to dashboard: cd ~/$REMOTE_DIR"
echo "   3. Run the server: python3 backend.py"
echo ""
echo "🌐 Then open on iPad: http://$PI_HOST:8888/"
echo ""
echo "💡 For auto-start on boot, see README.md (systemd section)"
echo ""
