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
    echo "✅ PSN API configured successfully!"
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    echo "📋 Next steps:"
    echo ""
    echo "1. Update backend to use PSN API:"
    echo "   cp backend_with_psn.py backend.py"
    echo ""
    echo "2. Restart server:"
    echo "   ./stop.sh"
    echo "   ./start.sh"
    echo ""
    echo "3. Test PSN endpoint:"
    echo "   curl http://localhost:8888/api/psn-status"
    echo ""
    echo "4. Update frontend to use /api/psn-status instead of /api/ps5-status"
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
