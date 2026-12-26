#!/bin/bash
# Start the iPad Dashboard server

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
SRC_DIR="$PROJECT_DIR/src"

echo "🚀 Starting iPad Dashboard Server..."
echo ""

# Check if backend.py exists
if [ ! -f "$SRC_DIR/backend.py" ]; then
    echo "❌ backend.py not found in $SRC_DIR"
    exit 1
fi

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "⚠️  Warning: Running as root is not recommended"
fi

# Get server IP
SERVER_IP=$(hostname -I | awk '{print $1}')

if [ -z "$SERVER_IP" ]; then
    SERVER_IP="localhost"
fi

echo "📍 Server will run on:"
echo "   Local:   http://localhost:8888/"
echo "   Network: http://$SERVER_IP:8888/"
echo ""
echo "📱 Open on your iPad:"
echo "   http://$SERVER_IP:8888/"
echo ""
echo "Press Ctrl+C to stop the server"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start the server
cd "$SRC_DIR" || exit 1
export IPAD_DASHBOARD_PROJECT="$PROJECT_DIR"
exec python3 backend.py
