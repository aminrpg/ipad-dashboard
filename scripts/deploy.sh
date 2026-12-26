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

# Transfer only release files, never recursively copy local data or credentials.
# Optional files match the release builder's allowlist.
for dir in src src/icons scripts; do
    if [ ! -d "$PROJECT_DIR/$dir" ] || [ -L "$PROJECT_DIR/$dir" ]; then
        echo "❌ Missing or symlinked source directory: $dir" >&2
        exit 1
    fi
done
root_files=()
src_files=()
icon_files=()
script_files=()
add_file() {
    local name="$1" required="$2" group="$3" path="$PROJECT_DIR/$1"
    if [ -L "$path" ]; then
        echo "❌ Symlinked source file: $name" >&2
        exit 1
    fi
    if [ ! -f "$path" ]; then
        if [ "$required" = yes ]; then
            echo "❌ Missing release file: $name" >&2
            exit 1
        fi
        return
    fi
    case "$group" in
        root) root_files+=("$path") ;;
        src) src_files+=("$path") ;;
        icons) icon_files+=("$path") ;;
        scripts) script_files+=("$path") ;;
    esac
}
for name in VERSION README.md requirements.txt config.example.json update.sh; do
    add_file "$name" yes root
done
for name in backend.py index.html dashboard-layout.css manifest.json; do
    add_file "src/$name" yes src
done
for name in backend_fixed.py backend_with_psn.py ps5_scanner.py psn_api.py psn_api_psnawp.py weather_api_v2.py; do
    add_file "src/$name" no src
done
for name in icon.svg icon-180.png icon-192.png icon-512.png; do
    add_file "src/icons/$name" yes icons
done
add_file scripts/start.sh yes scripts
for name in stop.sh setup.sh setup_psn.sh install_dependencies.sh install_qrcode.sh install_service.sh uninstall_service.sh deploy.sh; do
    add_file "scripts/$name" no scripts
done

echo "📦 Copying files to $PI_USER@$PI_HOST:~/$REMOTE_DIR/"
# mkdir is exclusive: an existing directory, file, or symlink is never reused.
# A failed transfer leaves the new partial directory for manual inspection.
ssh "$PI_USER@$PI_HOST" "if [ -e ~/$REMOTE_DIR ] || [ -L ~/$REMOTE_DIR ]; then echo 'Destination already exists; deployment cancelled' >&2; exit 1; fi; mkdir ~/$REMOTE_DIR && mkdir ~/$REMOTE_DIR/src ~/$REMOTE_DIR/src/icons ~/$REMOTE_DIR/scripts"
scp "${root_files[@]}" "$PI_USER@$PI_HOST:~/$REMOTE_DIR/"
scp "${src_files[@]}" "$PI_USER@$PI_HOST:~/$REMOTE_DIR/src/"
scp "${icon_files[@]}" "$PI_USER@$PI_HOST:~/$REMOTE_DIR/src/icons/"
scp "${script_files[@]}" "$PI_USER@$PI_HOST:~/$REMOTE_DIR/scripts/"

echo "✅ Files copied successfully!"
echo "📋 SSH to your Pi: ssh $PI_USER@$PI_HOST"
echo "   Start the server: cd ~/$REMOTE_DIR && ./scripts/start.sh"
echo "🌐 Then open on iPad: http://$PI_HOST:8888/"
