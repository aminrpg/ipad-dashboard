#!/bin/bash
# Simple start script for iPad Dashboard

echo "🚀 Starting iPad Dashboard Server..."
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "⚠️  Warning: Running as root is not recommended"
fi

# Get local IP
LOCAL_IP=$(hostname -I | awk '{print $1}')

echo "📍 Server will run on:"
echo "   Local:   http://localhost:8888"
echo "   Network: http://$LOCAL_IP:8888"
echo ""
echo "📱 Open on your iPad: http://$LOCAL_IP:8888"
echo ""
echo "Press Ctrl+C to stop the server"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start the server
python3 backend.py
