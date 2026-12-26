#!/bin/bash
# Deploy a fresh dashboard installation to a Raspberry Pi.
set -e

PI_USER="pi"
PI_HOST="192.168.1.1"
REMOTE_DIR="ipad-dashboard"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "🚀 iPad Dashboard Deployment Script"
echo "====================================="
read -r -p "Enter Raspberry Pi IP address [default: $PI_HOST]: " input_host
if [ -n "$input_host" ]; then
    PI_HOST="$input_host"
fi
if [[ ! "$PI_HOST" =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]]; then
    echo "❌ Invalid host: $PI_HOST" >&2
    exit 1
fi

echo "📦 Copying files to $PI_USER@$PI_HOST:~/$REMOTE_DIR/"
# Never overwrite an existing deployment or its photos/configuration.
ssh "$PI_USER@$PI_HOST" "if [ -e ~/$REMOTE_DIR ] || [ -L ~/$REMOTE_DIR ]; then echo 'Destination already exists; deployment cancelled' >&2; exit 1; fi; mkdir ~/$REMOTE_DIR"
scp -r "$PROJECT_DIR/src" "$PROJECT_DIR/scripts" "$PI_USER@$PI_HOST:~/$REMOTE_DIR/"
scp "$PROJECT_DIR/VERSION" "$PROJECT_DIR/README.md" "$PROJECT_DIR/config.json" "$PROJECT_DIR/requirements.txt" "$PI_USER@$PI_HOST:~/$REMOTE_DIR/"

echo "✅ Files copied successfully!"
echo "📋 SSH to your Pi: ssh $PI_USER@$PI_HOST"
echo "   Start the server: cd ~/$REMOTE_DIR && ./scripts/start.sh"
echo "🌐 Then open on iPad: http://$PI_HOST:8888/"
