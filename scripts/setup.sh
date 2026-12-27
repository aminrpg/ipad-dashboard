#!/bin/bash
# Fresh installation or verified-archive updater preparation; retain all downloads.
set -euo pipefail
exec python3 - "$@" <<'PY'
import argparse, hashlib, io, json, os, re, sys, tarfile, tempfile, urllib.parse, urllib.request
from pathlib import Path

p = argparse.ArgumentParser(description='Install a pinned release into a new directory, or prepare its updater')
p.add_argument('--version', required=True, help='Exact expected release tag, e.g. v2.2.1')
p.add_argument('--release-api', default='https://api.github.com/repos/aminrpg/ipad-dashboard/releases/latest')
p.add_argument('--install-dir', type=Path, default=Path.home() / 'ipad-dashboard')
p.add_argument('--prepare-updater', action='store_true', help='Only prepare a separate updater; never modify an existing installation')
a = p.parse_args()
ALLOWED = {'update.sh', 'VERSION', 'README.md', 'requirements.txt', 'config.example.json',
           'src/backend.py', 'src/backend_fixed.py', 'src/backend_with_psn.py', 'src/index.html',
           'src/dashboard-layout.css', 'src/ps5_scanner.py', 'src/psn_api.py', 'src/psn_api_psnawp.py',
           'src/weather_api_v2.py', 'src/icons/icon.svg', 'src/manifest.json', 'src/icons/icon-180.png',
           'src/icons/icon-192.png', 'src/icons/icon-512.png', 'scripts/start.sh', 'scripts/stop.sh',
           'scripts/setup.sh', 'scripts/setup_psn.sh', 'scripts/install_dependencies.sh',
           'scripts/install_qrcode.sh', 'scripts/install_service.sh', 'scripts/uninstall_service.sh', 'scripts/deploy.sh'}
REQUIRED = {'config.example.json', 'update.sh', 'VERSION', 'src/index.html', 'src/backend.py', 'scripts/start.sh',
            'src/dashboard-layout.css', 'src/icons/icon.svg', 'src/icons/icon-180.png',
            'src/icons/icon-192.png', 'src/icons/icon-512.png', 'src/manifest.json', 'requirements.txt',
            'src/psn_api_psnawp.py', 'scripts/setup_psn.sh'}
TAG = re.compile(r'v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?\Z')
def fail(message):
    raise ValueError(message)
def fetch(url, limit):
    def safe(value):
        u = urllib.parse.urlparse(value)
        return u.scheme == 'https' or (u.scheme == 'http' and u.hostname in ('127.0.0.1', 'localhost', '::1'))
    if not isinstance(url, str) or not safe(url): fail('Only HTTPS or loopback HTTP URLs are accepted')
    class SafeRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not safe(newurl): fail('Unsafe redirect URL')
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    req = urllib.request.Request(url, headers={'User-Agent': 'ipad-dashboard-setup', 'Accept': 'application/vnd.github+json'})
    with urllib.request.build_opener(SafeRedirect()).open(req, timeout=30) as response:
        if not safe(response.geturl()): fail('Unsafe redirect URL')
        data = response.read(limit + 1)
    if len(data) > limit: fail('Download exceeds size limit')
    return data
def no_symlink(path):
    for part in (path, *path.parents):
        if part.is_symlink(): fail('Symlink in destination path: ' + str(part))
def main():
    if not TAG.fullmatch(a.version): fail('Invalid expected release tag')
    root = a.install_dir.absolute()
    if not a.prepare_updater:
        no_symlink(root)
        if os.path.lexists(root): fail('Installation path already exists; leaving it unchanged: ' + str(root))
        if not root.parent.is_dir(): fail('Installation parent must already exist: ' + str(root.parent))
    stage = Path(tempfile.mkdtemp(prefix='ipad-dashboard-setup-'))
    print('Retained downloads and staging:', stage, flush=True)
    metadata = fetch(a.release_api, 2_000_000)
    (stage / 'release.json').write_bytes(metadata)
    release = json.loads(metadata)
    if release.get('tag_name') != a.version: fail('Release metadata tag does not match expected ' + a.version)
    assets = release.get('assets')
    if not isinstance(assets, list): fail('Invalid release assets')
    def asset(name):
        matches = [x for x in assets if isinstance(x, dict) and x.get('name') == name]
        if len(matches) != 1: fail('Expected exactly one asset: ' + name)
        return matches[0].get('browser_download_url')
    archive = fetch(asset('ipad-dashboard.tar.gz'), 100_000_000)
    (stage / 'ipad-dashboard.tar.gz').write_bytes(archive)
    checksum = fetch(asset('ipad-dashboard.tar.gz.sha256'), 4096)
    (stage / 'ipad-dashboard.tar.gz.sha256').write_bytes(checksum)
    if not re.fullmatch(rb'[0-9a-f]{64} [ *]ipad-dashboard\.tar\.gz\n?', checksum): fail('Invalid archive checksum file')
    if hashlib.sha256(archive).hexdigest().encode() != checksum[:64]: fail('Archive checksum mismatch')
    content = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        for member in tar:
            name = member.name
            parts = name.split('/')
            if name.startswith('/') or any(part in ('', '.', '..') for part in parts) or parts[0] != 'ipad-dashboard':
                fail('Unsafe archive path: ' + name)
            if not member.isfile() or member.issym() or member.islnk(): fail('Unsupported archive entry: ' + name)
            if len(parts) < 2: fail('Invalid archive layout')
            rel = '/'.join(parts[1:])
            if rel in content: fail('Duplicate archive entry: ' + rel)
            if rel != 'release-manifest.json' and rel not in ALLOWED: fail('Unapproved release file: ' + rel)
            if member.size > 20_000_000: fail('Release file too large: ' + rel)
            content[rel] = tar.extractfile(member).read()
            if sum(map(len, content.values())) > 100_000_000: fail('Expanded archive too large')
    if 'release-manifest.json' not in content: fail('Missing release manifest')
    manifest = json.loads(content.pop('release-manifest.json'))
    files = manifest.get('files')
    if manifest.get('version') != a.version: fail('Release tag and manifest version mismatch')
    if not isinstance(files, dict) or set(files) != set(content) or not REQUIRED.issubset(content): fail('Invalid release layout or manifest file list')
    for name, data in content.items():
        if files[name] != hashlib.sha256(data).hexdigest(): fail('Checksum mismatch: ' + name)
    version = a.version[1:].encode('ascii')
    if content['VERSION'] not in (version, version + b'\n'): fail('VERSION and release tag mismatch')
    print('Verified checksums and release tag', a.version)
    print('Checksums and HTTPS do not independently authenticate this release; verify its source separately.')
    if a.prepare_updater:
        dest = stage / 'update.sh'
        with dest.open('xb') as out: out.write(content['update.sh'])
        os.chmod(dest, 0o755)
        print('Prepared separate updater:', dest)
        print('Back up and verify your entire existing installation before using it; migration requires explicit approval.')
        return
    no_symlink(root)
    root.mkdir(mode=0o700)  # atomic refusal; keep the new tree private while writing
    try:
        for name, data in sorted(content.items()):
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            no_symlink(dest)
            with dest.open('xb') as out: out.write(data)
            os.chmod(dest, 0o755 if name.endswith('.sh') else 0o644)
            if hashlib.sha256(dest.read_bytes()).hexdigest() != files[name]: fail('Installed file checksum mismatch: ' + name)
    except Exception:
        print('Installation may be partial; it has been retained at', root, file=sys.stderr)
        raise
    print('Installed', a.version, 'at', root)
    print('Start with: cd "{}" && ./scripts/start.sh'.format(root))
    print('No dependencies installed and no service started or restarted.')
try:
    main()
except (Exception, KeyboardInterrupt) as exc:
    print('Setup failed:', exc, file=sys.stderr)
    sys.exit(1)
PY
