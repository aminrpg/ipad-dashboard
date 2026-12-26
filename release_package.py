#!/usr/bin/env python3
"""Build an updater-compatible release without collecting user data."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

# Keep in sync with update.sh's ALLOWED. Never discover files by globbing.
ALLOWED = (
    'update.sh', 'README.md', 'requirements.txt',
    'src/backend.py', 'src/backend_fixed.py', 'src/backend_with_psn.py',
    'src/index.html', 'src/dashboard-layout.css', 'src/ps5_scanner.py',
    'src/psn_api.py', 'src/psn_api_psnawp.py', 'src/weather_api_v2.py',
    'src/icons/icon.svg', 'scripts/start.sh', 'scripts/stop.sh',
    'scripts/setup.sh', 'scripts/setup_psn.sh', 'scripts/install_dependencies.sh',
    'scripts/install_qrcode.sh', 'scripts/install_service.sh',
    'scripts/uninstall_service.sh', 'scripts/deploy.sh',
)
REQUIRED = {'update.sh', 'src/index.html', 'src/backend.py', 'scripts/start.sh',
            'src/dashboard-layout.css', 'src/icons/icon.svg', 'requirements.txt'}
TAG = re.compile(r'v[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.-]+)?\Z')


def build(source, tag, output):
    if not TAG.fullmatch(tag):
        raise ValueError('Invalid release tag')
    source = source.absolute()
    files = {}
    for name in sorted(ALLOWED):
        path = source / name
        for part in (path, *path.parents):
            if part.is_symlink():
                raise ValueError('Symlink in release source: ' + str(part))
            if part == source:
                break
        if not path.exists():
            if name in REQUIRED:
                raise ValueError('Missing required release file: ' + name)
            continue
        if not path.is_file():
            raise ValueError('Not a regular file: ' + name)
        data = path.read_bytes()
        if len(data) > 20_000_000:
            raise ValueError('Release file too large: ' + name)
        files[name] = data
    if sum(map(len, files.values())) > 99_000_000:
        raise ValueError('Release payload too large')
    version = tag[1:]
    html = files['src/index.html'].decode('utf-8')
    backend = files['src/backend.py'].decode('utf-8')
    if not re.search(r'<title>iPad Dashboard v' + re.escape(version) + r'</title>', html):
        raise ValueError('Frontend version does not match tag')
    if not re.search(r'^VERSION\s*=\s*[\'"]' + re.escape(version) + r'[\'"]', backend, re.M):
        raise ValueError('Backend version does not match tag')
    manifest = {'version': tag, 'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    entries = {'release-manifest.json': (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode(), **files}
    # Exclusive create protects existing release assets and even test artifacts.
    with output.open('xb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as gz, tarfile.open(fileobj=gz, mode='w', format=tarfile.USTAR_FORMAT) as tf:
        for name, data in sorted(entries.items()):
            info = tarfile.TarInfo('ipad-dashboard/' + name)
            info.size = len(data)
            info.mode = 0o755 if name.endswith('.sh') else 0o644
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ''
            tf.addfile(info, io.BytesIO(data))
    print('Built', output, 'for', tag, 'with', len(files), 'files')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.source, args.tag, args.output)
    except (OSError, ValueError, UnicodeError) as exc:
        print('Release build failed:', exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
