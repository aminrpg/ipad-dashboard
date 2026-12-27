"""Exercise the bootstrap with a real release package over loopback HTTP."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import pty
import tarfile
import io
import unittest

ROOT = Path(__file__).resolve().parents[1]
TAG = 'v' + (ROOT / 'VERSION').read_text().strip()

class Handler(http.server.BaseHTTPRequestHandler):
    routes = {}
    hits = []
    def do_GET(self):
        self.hits.append(self.path)
        data = self.routes.get(self.path)
        self.send_response(200 if data is not None else 404)
        self.end_headers()
        if data is not None: self.wfile.write(data)
    def log_message(self, *args): pass

class BootstrapTests(unittest.TestCase):
    def test_fresh_install_and_checksum_failure(self):
        run = Path(tempfile.mkdtemp(prefix='bootstrap-test-'))
        print('Retained bootstrap fixtures:', run)
        archive = run / 'package.tar.gz'
        build = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', TAG, '--output', str(archive)], capture_output=True, text=True)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        base = 'http://127.0.0.1:%s' % server.server_port
        prefix = '/releases/download/' + TAG + '/'
        names = ['ipad-dashboard.tar.gz', 'ipad-dashboard.tar.gz.sha256', 'update.sh', 'update.sh.sha256']
        payloads = [archive.read_bytes(), None, (ROOT / 'update.sh').read_bytes(), None]
        for i in (0, 2): payloads[i+1] = (hashlib.sha256(payloads[i]).hexdigest() + '  ' + names[i] + '\n').encode()
        Handler.routes = {prefix + n: p for n, p in zip(names, payloads)}
        Handler.routes['/latest'] = json.dumps({'tag_name': TAG, 'assets': [{'name': n, 'browser_download_url': base + prefix + n} for n in names]}).encode()
        Handler.hits = []
        home = run / 'home'; home.mkdir()
        env = {**os.environ, 'HOME': str(home)}
        cmd = ['bash', str(ROOT / 'scripts/bootstrap.sh'), '--release-api', base + '/latest']
        try:
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((home / 'ipad-dashboard/VERSION').read_text().strip(), TAG[1:])
            self.assertEqual(Handler.hits.count('/latest'), 1)
            self.assertTrue(all(p == '/latest' or p.startswith(prefix) for p in Handler.hits))
            # A real legacy release installed via its own updater is migrated by
            # the separately downloaded updater, with explicit TTY approval.
            old_source = run / 'old-source'; old_source.mkdir()
            old_tree = subprocess.run(['git', 'archive', 'v2.2.0'], cwd=ROOT, capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(old_tree)) as tree: tree.extractall(old_source, filter='data')
            old_archive = run / 'old.tar.gz'
            subprocess.run(['python3', str(old_source / 'release_package.py'), '--source', str(old_source), '--tag', 'v2.2.0', '--output', str(old_archive)], check=True, capture_output=True)
            Handler.routes['/old'] = json.dumps({'tag_name': 'v2.2.0', 'assets': [{'name': 'ipad-dashboard.tar.gz', 'browser_download_url': base + '/old-archive'}]}).encode()
            Handler.routes['/old-archive'] = old_archive.read_bytes()
            legacy_home = run / 'legacy-home'; legacy_home.mkdir()
            legacy = legacy_home / 'ipad-dashboard'; legacy.mkdir()
            bins = run / 'bin'; bins.mkdir(); systemctl = bins / 'systemctl'
            systemctl.write_text('#!/bin/sh\nexit 0\n'); systemctl.chmod(0o755)
            legacy_env = {**env, 'HOME': str(legacy_home), 'PATH': str(bins) + ':' + env['PATH']}
            init = subprocess.run(['bash', str(old_source / 'update.sh'), '--install-dir', str(legacy), '--release-api', base + '/old', '--yes'], env=legacy_env, capture_output=True, text=True)
            self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
            private = {'config.json': b'private', 'src/photos/family.jpg': b'photo', 'extra.txt': b'unknown'}
            for name, value in private.items():
                f = legacy / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(value)
            master, slave = pty.openpty()
            proc = subprocess.Popen(cmd, env=legacy_env, stdin=slave, stdout=slave, stderr=slave)
            os.close(slave); os.write(master, b'y\n'); proc.wait(timeout=30)
            transcript = b''
            try:
                while True: transcript += os.read(master, 65536)
            except OSError: pass
            os.close(master)
            self.assertEqual(proc.returncode, 0, transcript.decode(errors='replace'))
            self.assertIn('Active systemd service detected', transcript.decode(errors='replace'))
            self.assertEqual((legacy / 'VERSION').read_text().strip(), TAG[1:])
            for name, value in private.items(): self.assertEqual((legacy / name).read_bytes(), value)
            self.assertTrue(list(legacy_home.glob('ipad-dashboard-update-*/backup/src/index.html')))
            v221_home = run / 'v221-home'; v221_home.mkdir()
            v221 = v221_home / 'ipad-dashboard'; v221.mkdir()
            previous = subprocess.run(['git', 'show', 'c7f3659:update.sh'], cwd=ROOT, capture_output=True, check=True).stdout
            (v221 / 'update.sh').write_bytes(previous)
            (v221 / '.ipad-dashboard-update-state.json').write_text(json.dumps({'format': 1, 'version': 'v2.2.1', 'files': {'update.sh': hashlib.sha256(previous).hexdigest()}}))
            (v221 / 'config.json').write_bytes(b'keep-221')
            upgraded = subprocess.run(cmd, env={**legacy_env, 'HOME': str(v221_home)}, capture_output=True, text=True, timeout=30)
            self.assertEqual(upgraded.returncode, 0, upgraded.stdout + upgraded.stderr)
            self.assertEqual((v221 / 'VERSION').read_text().strip(), TAG[1:])
            self.assertEqual((v221 / 'config.json').read_bytes(), b'keep-221')
            self.assertEqual((v221 / 'update.sh').read_bytes(), payloads[2])
            (home / 'ipad-dashboard/config.json').write_text('private')
            Handler.routes[prefix + 'update.sh'] = b'tampered'
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('checksum', result.stderr.lower())
            self.assertEqual((home / 'ipad-dashboard/config.json').read_text(), 'private')
            Handler.routes[prefix + 'update.sh'] = payloads[2]
            Handler.routes[prefix + 'ipad-dashboard.tar.gz'] = b'tampered archive'
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('checksum', result.stderr.lower())
            self.assertEqual((home / 'ipad-dashboard/config.json').read_text(), 'private')
            Handler.routes[prefix + 'ipad-dashboard.tar.gz'] = payloads[0]
            metadata = json.loads(Handler.routes['/latest'])
            metadata['assets'][0]['browser_download_url'] = base + '/releases/download/v9.9.9/ipad-dashboard.tar.gz'
            Handler.routes['/latest'] = json.dumps(metadata).encode()
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('mismatched tagged asset', result.stderr.lower())
            self.assertEqual((home / 'ipad-dashboard/config.json').read_text(), 'private')
        finally:
            server.shutdown(); server.server_close(); thread.join()

if __name__ == '__main__': unittest.main()