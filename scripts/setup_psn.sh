#!/bin/bash
# Setup script for PSN API integration
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║         🎮 PSN API Setup for iPad Dashboard                 ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Check Python3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required"
    exit 1
fi

echo "✅ Python 3 found"
echo ""

# The standalone client writes psn_config.json in its working directory.
# Refuse to touch an existing config or symlink.
if [ -e psn_config.json ] || [ -L psn_config.json ]; then
    echo "❌ psn_config.json already exists; leaving it unchanged. Run from a new private directory."
    exit 1
fi

# Install requests if not installed
echo "📦 Checking dependencies..."
python3 -c "import requests" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "   Installing requests..."
    pip3 install requests || python3 -m pip install requests
    if [ $? -eq 0 ]; then
        echo "   ✅ requests installed"
    else
        echo "   ❌ Failed to install requests"
        exit 1
    fi
else
    echo "   ✅ requests already installed"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Getting NPSSO Token"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "1. Open browser and go to: https://www.playstation.com/"
echo "2. Sign in with your PSN account"
echo "3. After login, go to: https://ca.account.sony.com/api/v1/ssocookie"
echo "4. Copy the long token from the JSON response"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

read -p "Enter your NPSSO token (paste here): " NPSSO_TOKEN

if [ -z "$NPSSO_TOKEN" ]; then
    echo "❌ No token provided"
    exit 1
fi

echo ""
echo "🧪 Testing token..."
echo ""

# Test the token
python3 "$PROJECT_DIR/src/psn_api.py" "$NPSSO_TOKEN"

if [ $? -eq 0 ]; then
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo "✅ Standalone PSN client command completed."
    echo "   This does not confirm authentication: the client can return error status with exit code 0."
    echo "   PSN is not integrated into the active backend.py or current dashboard."
    echo "   No backend files were replaced. Review the client output above."
    echo "   The client may have written psn_config.json in the current directory."
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""
else
    echo ""
    echo "❌ Failed to configure PSN API"
    echo "   Check your token and try again"
    echo ""
    exit 1
fi
