#!/bin/bash
# One-command setup script for iPad Dashboard

set -e

INSTALL_DIR="$HOME/ipad-dashboard"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🚀 iPad Dashboard v2.0.0 Installer"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Python3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    echo "   Run: sudo apt install python3 -y"
    exit 1
fi

echo "✅ Python 3 found"

# Check if already installed
if [ -d "$INSTALL_DIR" ]; then
    echo "⚠️  $INSTALL_DIR already exists"
    read -p "   Remove and reinstall? (y/N): " confirm
    if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
        rm -rf "$INSTALL_DIR"
        echo "✅ Removed old installation"
    else
        echo "❌ Installation cancelled"
        exit 1
    fi
fi

# Download latest release
echo "📥 Downloading latest release..."
cd ~
wget -q --show-progress https://github.com/aminrpg/ipad-dashboard/releases/latest/download/ipad-dashboard.tar.gz

# Extract
echo "📦 Extracting files..."
mkdir -p "$INSTALL_DIR"
tar xzf ipad-dashboard.tar.gz -C "$INSTALL_DIR"
rm ipad-dashboard.tar.gz

cd "$INSTALL_DIR"

# Make scripts executable
chmod +x scripts/*.sh 2>/dev/null || true

# Get local IP
LOCAL_IP=$(hostname -I | awk '{print $1}')

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Installation Complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📋 Next steps:"
echo ""
echo "1️⃣  Optional: Install dependencies"
echo "   sudo apt-get install python3-psnawp python3-qrcode python3-pil"
echo ""
echo "2️⃣  Add photos (optional):"
echo "   cp /path/to/*.jpg $INSTALL_DIR/src/photos/"
echo ""
echo "3️⃣  Start the server:"
echo "   cd $INSTALL_DIR/src"
echo "   python3 backend.py"
echo ""
echo "4️⃣  Open on iPad:"
echo "   Safari → http://$LOCAL_IP:8888/index_v2.html"
echo "   Share → Add to Home Screen"
echo ""
echo "5️⃣  Auto-start (optional):"
echo "   cd $INSTALL_DIR/scripts"
echo "   sudo ./install_service.sh"
echo ""
echo "📖 Documentation: $INSTALL_DIR/README.md"
echo ""
