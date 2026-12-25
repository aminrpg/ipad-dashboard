#!/bin/bash

# Install QR code library
echo "📦 Installing QR code library..."

# Try system package first
if command -v apt-get &> /dev/null; then
    echo "🔍 Trying apt install..."
    sudo apt-get update
    sudo apt-get install -y python3-qrcode python3-pil || echo "⚠️  apt install failed, trying pip..."
fi

# If system package not available, use pip with --break-system-packages
if ! python3 -c "import qrcode" &> /dev/null; then
    echo "🔍 Trying pip install..."
    pip3 install --break-system-packages qrcode[pil] || {
        echo "⚠️  pip install failed"
        echo ""
        echo "💡 Alternative: Create virtual environment"
        echo "   python3 -m venv ~/ipad_dashboard_venv"
        echo "   source ~/ipad_dashboard_venv/bin/activate"
        echo "   pip install qrcode[pil]"
        echo ""
        echo "⚠️  QR code will work with fallback SVG (without library)"
    }
fi

echo "✅ Setup complete!"
