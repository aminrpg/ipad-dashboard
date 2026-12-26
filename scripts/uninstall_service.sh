#!/bin/bash
# Disable the unit without removing its file, enablement links, or user data.
set -e
SERVICE_FILE="/etc/systemd/system/ipad-dashboard.service"
DROPIN_DIR="/etc/systemd/system/ipad-dashboard.service.d"
DROPIN_FILE="$DROPIN_DIR/90-ipad-dashboard-disabled.conf"

echo "🛑 Disable iPad Dashboard service (all files will be retained)"
if [ "$#" -ne 1 ] || [ "$1" != "--disable" ]; then
    echo "No changes made. To opt in, run: sudo $0 --disable"
    echo "Manual removal of the service file and configuration was not performed."
    exit 1
fi
if [ "$EUID" -ne 0 ]; then
    echo "❌ This operation requires sudo privileges."
    exit 1
fi
if [ ! -f "$SERVICE_FILE" ] || [ -L "$SERVICE_FILE" ]; then
    echo "❌ Regular service file not found: $SERVICE_FILE"
    exit 1
fi
if [ -e "$DROPIN_FILE" ] || [ -L "$DROPIN_FILE" ]; then
    echo "❌ Disable drop-in already exists; leaving it unchanged: $DROPIN_FILE"
    exit 1
fi
# An always-false condition blocks future starts without systemctl disable,
# which removes enablement symlinks. The current service may keep running.
mkdir -p "$DROPIN_DIR"
set -o noclobber
cat > "$DROPIN_FILE" <<'EOF'
[Unit]
ConditionPathExists=!/
EOF
if ! systemctl daemon-reload; then
    echo "❌ Reload failed. The retained drop-in may not be active; no files were removed." >&2
    exit 1
fi
if ! systemctl stop ipad-dashboard.service; then
    echo "❌ Could not stop the service. The retained drop-in blocks future starts after a successful reload." >&2
    exit 1
fi
echo "✅ Service stopped and future starts blocked by $DROPIN_FILE."
echo "Enablement links, unit, configuration and data were retained; manual removal was not performed."
echo "Restoring service requires manually reviewing and removing the disable drop-in."
