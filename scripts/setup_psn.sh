#!/bin/bash
# Run as the dashboard service user; do not install or change dependencies here.
set -e
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
echo 'Sign in at https://www.playstation.com/ and privately obtain the NPSSO'
echo 'from https://ca.account.sony.com/api/v1/ssocookie. Never share it.'
exec /usr/bin/python3 "$PROJECT_DIR/src/psn_api_psnawp.py"
