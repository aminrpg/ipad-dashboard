#!/bin/bash
# One-command setup script for iPad Dashboard

set -e

REPO_URL="https://raw.githubusercontent.com/YOUR_USERNAME/ipad-dashboard/main"
INSTALL_DIR="$HOME/ipad_dashboard"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🚀 iPad Mini 2 Dashboard Installer"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Python3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    echo "   Run: sudo apt install python3 -y"
    exit 1
fi

echo "✅ Python 3 found"

# Create directory
echo "📁 Creating directory: $INSTALL_DIR"
mkdir -p "$INSTALL_DIR/photos"
cd "$INSTALL_DIR"

# Download files (placeholder - replace with actual URLs)
echo "📥 Downloading files..."

# For now, extract from local tar.gz
if [ -f ~/ipad-dashboard-complete.tar.gz ]; then
    tar xzf ~/ipad-dashboard-complete.tar.gz --strip-components=1
    echo "✅ Files extracted"
else
    echo "⚠️  ipad-dashboard-complete.tar.gz not found"
    echo "   Please download it first"
    exit 1
fi

# Make scripts executable
chmod +x *.sh 2>/dev/null || true

# Get local IP
LOCAL_IP=$(hostname -I | awk '{print $1}')

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Installation Complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📋 Next steps:"
echo ""
echo "1️⃣  Add photos (optional):"
echo "   cp /path/to/*.jpg $INSTALL_DIR/photos/"
echo ""
echo "2️⃣  Start the server:"
echo "   cd $INSTALL_DIR"
echo "   ./start.sh"
echo ""
echo "3️⃣  Open on iPad:"
echo "   Safari → http://$LOCAL_IP:8888"
echo "   Share → Add to Home Screen"
echo ""
echo "4️⃣  Auto-start (optional):"
echo "   sudo ./install_service.sh"
echo ""
echo "📖 For more info: cat README.md"
echo ""
