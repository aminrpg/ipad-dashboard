#!/bin/bash
# Install dashboard dependencies

echo "📦 Installing iPad Dashboard Dependencies..."
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "⚠️  Don't run this with sudo"
    echo "   Run as normal user: ./install_dependencies.sh"
    exit 1
fi

echo "1️⃣ Installing system packages (qrcode, PIL)..."
if ! sudo apt-get update -qq; then
    echo "❌ Failed to update system package lists"
    exit 1
fi
sudo apt-get install -y python3-qrcode python3-pil python3-pip python3-venv

if [ $? -eq 0 ]; then
    echo "✅ System packages installed"
else
    echo "❌ Failed to install system packages"
    exit 1
fi

echo ""
echo "2️⃣ Installing PSNAWP from pip..."

# Try pip install
if pip install --break-system-packages PSNAWP 2>/dev/null; then
    echo "✅ PSNAWP installed successfully"
elif pip3 install --break-system-packages PSNAWP 2>/dev/null; then
    echo "✅ PSNAWP installed successfully (pip3)"
else
    echo "⚠️  pip install failed, trying with venv..."
    echo ""
    echo "Creating virtual environment..."
    VENV="$HOME/.ipad-dashboard-venv"
    if [ -e "$VENV" ] || [ -L "$VENV" ]; then
        echo "❌ $VENV already exists; leaving it unchanged"
        exit 1
    fi
    if ! python3 -m venv --system-site-packages "$VENV"; then
        echo "❌ Failed to create virtual environment"
        exit 1
    fi
    if ! "$VENV/bin/python3" -m pip install PSNAWP; then
        echo "❌ Failed to install PSNAWP in virtual environment"
        exit 1
    fi
    
    echo ""
    echo "✅ PSNAWP installed in virtual environment"
    echo ""
    echo "⚠️  To use the dashboard with venv:"
    echo "   source ~/.ipad-dashboard-venv/bin/activate"
    echo "   cd ~/ipad-dashboard/src"
    echo "   python3 backend.py"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Installation complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📋 Installed packages:"
echo "  • python3-qrcode (from apt)"
echo "  • python3-pil (from apt)"
echo "  • PSNAWP (from pip)"
echo ""
echo "🚀 You can now start the dashboard:"
echo "   cd ~/ipad-dashboard/src"
echo "   python3 backend.py"
echo ""
