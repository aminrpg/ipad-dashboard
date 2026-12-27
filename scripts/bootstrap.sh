#!/bin/bash
# Bootstrap from one pinned release; retained downloads are not deleted.
set -euo pipefail
exec python3 - "$@" <<'PY'
import argparse, hashlib, http.server, io, json, os, re, subprocess, sys, tarfile, tempfile, threading, urllib.parse, urllib.request
from pathlib import Path

p = argparse.ArgumentParser(description='Install or upgrade iPad Dashboard from one release')
p.add_argument('--release-api', default='https://api.github.com/repos/aminrpg/ipad-dashboard/releases/latest')
p.add_argument('--install-dir', type=Path, default=Path.home() / 'ipad-dashboard')
a = p.parse_args()

def fail(message): raise ValueError(message)
def fetch(url, limit):
    def safe(url):
        u = urllib.parse.urlsplit(url)
        return u.scheme == 'https' or (u.scheme == 'http' and u.hostname in ('127.0.0.1', 'localhost', '::1'))
    if not safe(url): fail('Unsafe download URL')
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not safe(newurl): fail('Unsafe redirect URL')
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    req = urllib.request.Request(url, headers={'User-Agent': 'ipad-dashboard-bootstrap'})
    with urllib.request.build_opener(Redirect()).open(req, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit: fail('Download too large')
    return data

def main():
    api = urllib.parse.urlsplit(a.release_api)
    if a.release_api == 'https://api.github.com/repos/aminrpg/ipad-dashboard/releases/latest':
        base = 'https://github.com/aminrpg/ipad-dashboard/releases/download/'
    elif api.scheme == 'http' and api.hostname in ('127.0.0.1', 'localhost', '::1') and not api.username:
        base = 'http://' + api.netloc + '/releases/download/'
    else: fail('Only the official latest API or a loopback test API is accepted')
    release = json.loads(fetch(a.release_api, 2_000_000))
    tag = release.get('tag_name')
    if not isinstance(tag, str) or not re.fullmatch(r'v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)', tag): fail('Invalid release tag')
    print('Selected release:', tag, flush=True)
    names = ('ipad-dashboard.tar.gz', 'update.sh')
    assets = release.get('assets')
    if not isinstance(assets, list): fail('Invalid release assets')
    urls = {}
    for name in (names[0], names[0] + '.sha256', names[1], names[1] + '.sha256'):
        expected = base + tag + '/' + name
        matches = [x for x in assets if isinstance(x, dict) and x.get('name') == name]
        if len(matches) != 1 or matches[0].get('browser_download_url') != expected: fail('Missing or mismatched tagged asset: ' + name)
        urls[name] = expected
    stage = Path(tempfile.mkdtemp(prefix='ipad-dashboard-bootstrap-'))
    print('Retained downloads:', stage, flush=True)
    data = {}
    for name in names:
        data[name] = fetch(urls[name], 100_000_000 if name.endswith('.gz') else 1_000_000)
        checksum = fetch(urls[name + '.sha256'], 4096)
        (stage / name).write_bytes(data[name])
        (stage / (name + '.sha256')).write_bytes(checksum)
        expected = (hashlib.sha256(data[name]).hexdigest() + '  ' + name + '\n').encode()
        if checksum != expected: fail('Checksum mismatch: ' + name)
    # Bind the separately distributed updater to the manifest in the same archive.
    with tarfile.open(fileobj=io.BytesIO(data[names[0]]), mode='r:gz') as tar:
        members = tar.getmembers()
        def member(name):
            found = [m for m in members if m.name == 'ipad-dashboard/' + name]
            if len(found) != 1 or not found[0].isfile() or found[0].size > 2_000_000: fail('Invalid archive member: ' + name)
            return tar.extractfile(found[0]).read()
        manifest = json.loads(member('release-manifest.json'))
        bundled = member('update.sh')
        if manifest.get('version') != tag or manifest.get('files', {}).get('update.sh') != hashlib.sha256(bundled).hexdigest() or bundled != data['update.sh']:
            fail('Updater and release manifest mismatch')
    print('Checksums confirm consistency, not independent authenticity; trust GitHub release source and HTTPS.')
    # Serve precisely the verified bytes to the updater, preventing a second latest lookup or download race.
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/release':
                payload = json.dumps({'tag_name': tag, 'assets': [{'name': names[0], 'browser_download_url': 'http://127.0.0.1:%d/archive' % self.server.server_port}]}).encode()
            elif self.path == '/archive': payload = data[names[0]]
            else: self.send_error(404); return
            self.send_response(200); self.end_headers(); self.wfile.write(payload)
        def log_message(self, *args): pass
    root = a.install_dir.absolute()
    for part in (root, *root.parents):
        if part.is_symlink(): fail('Symlink in installation path: ' + str(part))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        if not root.exists():
            if not root.parent.is_dir(): fail('Installation parent does not exist')
            root.mkdir(mode=0o700)
        if not root.is_dir(): fail('Installation path is not a directory')
        result = subprocess.run(['bash', str(stage / 'update.sh'), '--install-dir', str(root), '--release-api', 'http://127.0.0.1:%d/release' % server.server_port, '--yes'])
    finally:
        server.shutdown(); server.server_close(); thread.join()
    if result.returncode: fail('Updater failed; retained installation and staging for inspection')
    print('Start with: cd "%s" && ./scripts/start.sh' % root)

try: main()
except (Exception, KeyboardInterrupt) as exc:
    print('Bootstrap failed:', exc, file=sys.stderr); sys.exit(1)
PY
