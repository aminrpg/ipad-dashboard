#!/usr/bin/env python3
"""Retained offline fixture built from the real v2.2.0 git tag."""
import hashlib
import http.server
import io
import json
import os
from pathlib import Path
import pty
import shutil
import subprocess
import tarfile
import tempfile
import threading
import unittest
import urllib.request
import importlib.util
import functools

ROOT = Path(__file__).resolve().parents[1]
RUN = Path(tempfile.mkdtemp(prefix='real-legacy-upgrade-', dir=os.environ.get('RELEASE_TEST_SCRATCH', tempfile.gettempdir())))

class Routes(http.server.BaseHTTPRequestHandler):
    routes = {}
    def do_GET(self):
        data = self.routes.get(self.path)
        self.send_response(200 if data is not None else 404)
        self.end_headers()
        if data is not None:
            self.wfile.write(data)
    def log_message(self, *args):
        pass

class LegacyUpgrade(unittest.TestCase):
    def test_tagged_legacy_to_current(self):
        tag = subprocess.run(['git', 'rev-parse', '--verify', 'refs/tags/v2.2.0'], cwd=ROOT, text=True, capture_output=True)
        if tag.returncode:
            self.skipTest('local v2.2.0 tag unavailable; legacy artifact not fetched')
        print('Retained real legacy fixtures:', RUN, flush=True)
        source = RUN / 'source 2.2.0'; source.mkdir()
        archive = subprocess.run(['git', 'archive', 'v2.2.0'], cwd=ROOT, check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
            tf.extractall(source, filter='data')
        old = RUN / 'legacy.tar.gz'
        proc = subprocess.run(['python3', str(source / 'release_package.py'), '--source', str(source), '--tag', 'v2.2.0', '--output', str(old)], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        new = RUN / 'current.tar.gz'
        proc = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.1', '--output', str(new)], text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        install = RUN / 'install با فاصله'; install.mkdir()
        bindir = RUN / 'bin'; bindir.mkdir()
        (bindir / 'systemctl').write_text('#!/bin/sh\nexit 0\n')
        (bindir / 'systemctl').chmod(0o755)
        env = {**os.environ, 'PATH': str(bindir) + ':' + os.environ['PATH']}
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Routes)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        base = 'http://127.0.0.1:%d' % server.server_port
        def serve(tag, asset):
            Routes.routes = {'/latest': json.dumps({'tag_name': tag, 'assets': [{'name': 'ipad-dashboard.tar.gz', 'browser_download_url': base + '/asset'}]}).encode(), '/asset': asset.read_bytes()}
        def command(updater):
            return ['bash', str(updater), '--install-dir', str(install), '--release-api', base + '/latest', '--yes']
        def snapshot():
            return {str(p.relative_to(install)): hashlib.sha256(p.read_bytes()).hexdigest() for p in install.rglob('*') if p.is_file()}
        try:
            serve('v2.2.0', old)
            first = subprocess.run(command(source / 'update.sh'), env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            state = json.loads((install / '.ipad-dashboard-update-state.json').read_text())
            self.assertEqual(state['version'], 'v2.2.0')
            self.assertEqual(state['files']['update.sh'], hashlib.sha256((install / 'update.sh').read_bytes()).hexdigest())
            for name, data in {'src/photos/.پنهان عکس.jpg': b'photo', 'src/photos/خانواده/photo 1.jpg': b'family', 'config.json': b'config', '.config.json': b'hidden config', 'src/ps5_config.json': b'ps5', 'src/.ps5 settings.json': b'hidden ps5', 'VERSION': b'2.2.0\n'}.items():
                path = install / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
            dropin = RUN / 'systemd/ipad-dashboard.service.d/override.conf'; dropin.parent.mkdir(parents=True); dropin.write_bytes(b'[Service]\nEnvironment=MY_SETTING=private\n')
            before = snapshot()
            serve('v2.2.1', new)
            attempt = subprocess.run(command(install / 'update.sh'), env=env, capture_output=True, text=True, timeout=30)
            # The already-installed v2.2.0 updater has a fixed allowlist and cannot
            # accept the newly required VERSION and PWA paths. This is a blocker,
            # not a condition that can be fixed by changing the new tarball alone.
            self.assertNotEqual(attempt.returncode, 0)
            self.assertIn('Unapproved release file', attempt.stderr)
            self.assertEqual(snapshot(), before)
            self.assertEqual(dropin.read_bytes(), b'[Service]\nEnvironment=MY_SETTING=private\n')
            master, slave = pty.openpty()
            upgraded = subprocess.Popen(command(ROOT / 'update.sh'), env=env, stdin=slave, stdout=slave, stderr=slave)
            os.close(slave); os.write(master, b'MIGRATE\n'); upgraded.wait(timeout=30)
            transcript = b''
            try:
                while True: transcript += os.read(master, 65536)
            except OSError: pass
            os.close(master)
            self.assertEqual(upgraded.returncode, 0, transcript.decode(errors='replace'))
            self.assertIn('VERSION', transcript.decode(errors='replace'))
            self.assertIn('previous: v2.2.0', transcript.decode(errors='replace'))
            self.assertEqual((install / 'VERSION').read_bytes(), b'2.2.1\n')
            self.assertEqual((install / 'config.example.json').read_bytes(), (ROOT / 'config.example.json').read_bytes())
            self.assertEqual((install / 'update.sh').read_bytes(), (ROOT / 'update.sh').read_bytes())
            for name, digest in before.items():
                if name.startswith('src/photos/') or name in ('config.json', '.config.json', 'src/ps5_config.json', 'src/.ps5 settings.json'):
                    self.assertEqual(hashlib.sha256((install / name).read_bytes()).hexdigest(), digest)
            self.assertEqual(dropin.read_bytes(), b'[Service]\nEnvironment=MY_SETTING=private\n')
            state = json.loads((install / '.ipad-dashboard-update-state.json').read_text())
            self.assertEqual(state['version'], 'v2.2.1')
            self.assertEqual(state['files']['VERSION'], hashlib.sha256(b'2.2.1\n').hexdigest())
            backups = list(RUN.glob('ipad-dashboard-update-*/backup/VERSION'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), b'2.2.0\n')
            spec = importlib.util.spec_from_file_location('restarted_backend', install / 'src/backend.py')
            backend = importlib.util.module_from_spec(spec); spec.loader.exec_module(backend)
            runtime = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(backend.DashboardHandler, directory=str(install / 'src')))
            t = threading.Thread(target=runtime.serve_forever, daemon=True); t.start()
            try:
                with urllib.request.urlopen('http://127.0.0.1:%d/api/version' % runtime.server_port) as response:
                    self.assertEqual(json.load(response)['version'], '2.2.1')
            finally:
                runtime.shutdown(); runtime.server_close(); t.join()
            # A mismatched tag is rejected before any installed files change.
            before = snapshot(); serve('v9.9.9', new)
            mismatch = subprocess.run(command(install / 'update.sh'), env=env, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn('mismatch', mismatch.stderr)
            self.assertEqual(snapshot(), before)
        finally:
            server.shutdown(); server.server_close(); thread.join()

if __name__ == '__main__':
    unittest.main(verbosity=2)
