#!/bin/bash
# One-command setup script for iPad Dashboard

set -e

INSTALL_DIR="$HOME/ipad-dashboard"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🚀 iPad Dashboard v2.1.0 Installer"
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
if [ -e "$INSTALL_DIR" ] || [ -L "$INSTALL_DIR" ]; then
    echo "⚠️  $INSTALL_DIR already exists; leaving it unchanged"
    echo "❌ Installation cancelled. Choose a different home directory or update the existing installation."
    exit 1
fi

# Keep each download in a unique, retained directory; never overwrite an existing archive.
echo "📥 Downloading latest release..."
DOWNLOAD_DIR=$(mktemp -d "${TMPDIR:-/tmp}/ipad-dashboard-download.XXXXXXXX")
ARCHIVE="$DOWNLOAD_DIR/ipad-dashboard.tar.gz"
wget -q --show-progress -O "$ARCHIVE" https://github.com/aminrpg/ipad-dashboard/releases/latest/download/ipad-dashboard.tar.gz

# Extract
echo "📦 Extracting files..."
mkdir "$INSTALL_DIR"
tar xzf "$ARCHIVE" -C "$INSTALL_DIR"
echo "📦 Download retained at $ARCHIVE"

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
echo "   cd $INSTALL_DIR/scripts"
echo "   ./install_dependencies.sh"
echo ""
echo "2️⃣  Add photos (optional):"
echo "   cp /path/to/*.jpg $INSTALL_DIR/src/photos/"
echo ""
echo "3️⃣  Start the server:"
echo "   cd $INSTALL_DIR/src"
echo "   python3 backend.py"
echo ""
echo "4️⃣  Open on iPad:"
echo "   Safari → http://$LOCAL_IP:8888/"
echo "   Share → Add to Home Screen"
echo ""
echo "5️⃣  Auto-start (optional):"
echo "   cd $INSTALL_DIR/scripts"
echo "   sudo ./install_service.sh"
echo ""
echo "📖 Documentation: $INSTALL_DIR/README.md"
echo ""
