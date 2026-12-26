#!/bin/bash
# Stop only a process launched by this project's start.sh.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
SRC_DIR="$PROJECT_DIR/src"

echo "🛑 Stopping manually launched iPad Dashboard..."
# Linux procfs and pidfds let us check the exact process and avoid PID-reuse races.
# Systemd-managed instances should be stopped with systemctl instead.
python3 - "$PROJECT_DIR" "$SRC_DIR" <<'PY'
import os
import signal
import sys

project, src = sys.argv[1:]
marker = b'IPAD_DASHBOARD_PROJECT=' + os.fsencode(project)
stopped = 0
if not hasattr(os, 'pidfd_open') or not hasattr(signal, 'pidfd_send_signal'):
    print('❌ Safe process signalling requires Linux pidfd support; no process was stopped.', file=sys.stderr)
    sys.exit(1)
try:
    entries = os.listdir('/proc')
except OSError as exc:
    print(f'❌ Cannot inspect processes: {exc}', file=sys.stderr)
    sys.exit(1)
for entry in entries:
    if not entry.isdigit():
        continue
    pid = int(entry)
    try:
        fd = os.pidfd_open(pid)
    except (OSError, ValueError):
        continue
    try:
        root = '/proc/' + entry
        if os.stat(root).st_uid != os.geteuid():
            continue
        with open(root + '/environ', 'rb') as f:
            if marker not in f.read().split(b'\0'):
                continue
        if os.path.realpath(root + '/cwd') != src:
            continue
        with open(root + '/cmdline', 'rb') as f:
            args = f.read().split(b'\0')
        if len(args) < 2 or not os.path.basename(os.fsdecode(args[0])).startswith('python') or args[1] != b'backend.py':
            continue
        signal.pidfd_send_signal(fd, signal.SIGTERM)
        stopped += 1
    except (OSError, ValueError):
        continue
    finally:
        os.close(fd)
if stopped:
    print(f'✅ Sent stop signal to {stopped} project-managed server(s).')
else:
    print('ℹ️  No project-managed manual server found. For a systemd service use systemctl stop ipad-dashboard.service.')
PY
