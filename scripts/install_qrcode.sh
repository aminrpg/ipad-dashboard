#!/bin/bash
# Install QR support for the interpreter used by the systemd service.
set -e
SERVICE_PYTHON=/usr/bin/python3

echo "📦 Checking QR code support for $SERVICE_PYTHON..."
if "$SERVICE_PYTHON" -c 'import qrcode, qrcode.image.svg, PIL' >/dev/null 2>&1; then
    echo "✅ QR support is already available to the service interpreter."
    exit 0
fi
if ! command -v apt-get >/dev/null 2>&1; then
    echo "❌ apt-get is unavailable; QR fallback SVG remains available. No pip install attempted." >&2
    exit 1
fi
if [ "$EUID" -eq 0 ]; then
    APT=(apt-get)
else
    if ! command -v sudo >/dev/null 2>&1; then
        echo "❌ sudo is required to install Debian system packages." >&2
        exit 1
    fi
    APT=(sudo apt-get)
fi
if ! "${APT[@]}" update; then
    echo "❌ apt update failed; QR fallback SVG remains available." >&2
    exit 1
fi
if ! "${APT[@]}" install -y python3-qrcode python3-pil; then
    echo "❌ QR package installation failed; QR fallback SVG remains available." >&2
    exit 1
fi
if ! "$SERVICE_PYTHON" -c 'import qrcode, qrcode.image.svg, PIL' >/dev/null 2>&1; then
    echo "❌ The service interpreter still cannot import QR dependencies." >&2
    exit 1
fi
echo "✅ QR support is available to $SERVICE_PYTHON."
