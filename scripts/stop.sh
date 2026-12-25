#!/bin/bash
# Stop the dashboard server

echo "🛑 Stopping iPad Dashboard..."

# Find and kill the process
pkill -f "python3.*backend.py"

if [ $? -eq 0 ]; then
    echo "✅ Server stopped successfully"
else
    echo "ℹ️  No running server found"
fi
