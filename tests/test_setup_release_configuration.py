"""Offline configuration release tests; temporary fixtures are retained."""
import hashlib
import http.server
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]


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


class SetupConfigurationTests(unittest.TestCase):
    def test_template_matches_backend_defaults(self):
        spec = importlib.util.spec_from_file_location('config_test_backend', ROOT / 'src/backend.py')
        backend = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(backend)
        self.assertEqual(json.loads((ROOT / 'config.example.json').read_text()), backend.DEFAULTS)

    def test_real_update_preserves_config_ps5_and_photos(self):
        base = Path(tempfile.mkdtemp(prefix='update-config-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        archive = base / 'candidate.tar.gz'
        build = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.8', '--output', str(archive)], capture_output=True, text=True)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Routes)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = 'http://127.0.0.1:%d' % server.server_port
        Routes.routes = {'/release': json.dumps({'tag_name': 'v2.2.8', 'assets': [
            {'name': 'ipad-dashboard.tar.gz', 'browser_download_url': url + '/archive'}]}).encode(),
            '/archive': archive.read_bytes()}
        bins = base / 'bin'
        bins.mkdir()
        systemctl = bins / 'systemctl'
        systemctl.write_text('#!/bin/sh\nexit 1\n')
        systemctl.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH']}
        try:
            for case in ('existing', 'absent'):
                install = base / case
                install.mkdir()
                private = {'src/ps5_config.json': b'ps5 private', 'src/photos/family.jpg': b'private photo', 'custom.txt': b'other data'}
                if case == 'existing':
                    private['config.json'] = b'{"city":"Paris", "custom":"keep"}\n'
                for name, data in private.items():
                    path = install / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                command = ['bash', str(ROOT / 'update.sh'), '--install-dir', str(install), '--release-api', url + '/release', '--yes']
                for _ in range(2):
                    result = subprocess.run(command, capture_output=True, text=True, timeout=30, env=env)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertTrue((install / 'config.example.json').is_file(), 'release template was not installed')
                    self.assertEqual((install / 'config.example.json').read_bytes(), (ROOT / 'config.example.json').read_bytes())
                    state = json.loads((install / '.ipad-dashboard-update-state.json').read_text())
                    self.assertEqual(state['files']['config.example.json'], hashlib.sha256((ROOT / 'config.example.json').read_bytes()).hexdigest())
                    self.assertNotIn('config.json', state['files'])
                    for name, data in private.items():
                        self.assertEqual((install / name).read_bytes(), data)
                    if case == 'absent':
                        self.assertFalse((install / 'config.json').exists())
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_previous_v221_updater_rejects_template_and_separate_updater_migrates(self):
        base = Path(tempfile.mkdtemp(prefix='previous-updater-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        archive = base / 'candidate.tar.gz'
        build = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.8', '--output', str(archive)], capture_output=True, text=True)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        previous = subprocess.run(['git', 'show', 'c7f3659:update.sh'], cwd=ROOT, capture_output=True, check=True).stdout
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Routes)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        url = 'http://127.0.0.1:%d' % server.server_port
        Routes.routes = {'/release': json.dumps({'tag_name': 'v2.2.8', 'assets': [
            {'name': 'ipad-dashboard.tar.gz', 'browser_download_url': url + '/archive'}]}).encode(), '/archive': archive.read_bytes()}
        install = base / 'install'; (install / 'src/photos').mkdir(parents=True)
        (install / 'config.json').write_bytes(b'private settings')
        (install / 'src/photos/private.jpg').write_bytes(b'private photo')
        old = install / 'update.sh'; old.write_bytes(previous); old.chmod(0o755)
        state = {'format': 1, 'version': 'v2.2.1', 'files': {'update.sh': hashlib.sha256(previous).hexdigest()}}
        (install / '.ipad-dashboard-update-state.json').write_text(json.dumps(state))
        bins = base / 'bin'; bins.mkdir()
        systemctl = bins / 'systemctl'; systemctl.write_text('#!/bin/sh\nexit 1\n'); systemctl.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH']}
        def command(script):
            return ['bash', str(script), '--install-dir', str(install), '--release-api', url + '/release', '--yes']
        try:
            rejected = subprocess.run(command(old), capture_output=True, text=True, timeout=30, env=env)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn('Unapproved release file: config.example.json', rejected.stderr)
            self.assertEqual(old.read_bytes(), previous)
            self.assertEqual(json.loads((install / '.ipad-dashboard-update-state.json').read_text()), state)
            migrated = subprocess.run(command(ROOT / 'update.sh'), capture_output=True, text=True, timeout=30, env=env)
            self.assertEqual(migrated.returncode, 0, migrated.stdout + migrated.stderr)
            self.assertEqual(old.read_bytes(), (ROOT / 'update.sh').read_bytes())
            self.assertEqual((install / 'config.example.json').read_bytes(), (ROOT / 'config.example.json').read_bytes())
            self.assertEqual((install / 'config.json').read_bytes(), b'private settings')
            self.assertEqual((install / 'src/photos/private.jpg').read_bytes(), b'private photo')
        finally:
            server.shutdown(); server.server_close(); thread.join()

    def test_setup_accepts_template_without_creating_or_overwriting_user_config(self):
        base = Path(tempfile.mkdtemp(prefix='setup-config-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        # Use an independently constructed minimal valid archive, not the builder allowlist.
        names = ('update.sh', 'VERSION', 'src/index.html', 'src/backend.py', 'scripts/start.sh',
                 'src/dashboard-layout.css', 'src/icons/icon.svg', 'src/icons/icon-180.png',
                 'src/icons/icon-192.png', 'src/icons/icon-512.png', 'src/manifest.json', 'requirements.txt',
                 'src/psn_api_psnawp.py', 'scripts/setup_psn.sh')
        files = {name: (ROOT / name).read_bytes() for name in names}
        files['config.example.json'] = b'{"city": "Tehran"}\n'
        manifest = {'version': 'v2.2.8', 'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode='w:gz') as tar:
            for name, data in {**files, 'release-manifest.json': json.dumps(manifest).encode()}.items():
                info = tarfile.TarInfo('ipad-dashboard/' + name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        archive = stream.getvalue()
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Routes)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = 'http://127.0.0.1:%d' % server.server_port
        Routes.routes = {'/release': json.dumps({'tag_name': 'v2.2.8', 'assets': [
            {'name': 'ipad-dashboard.tar.gz', 'browser_download_url': url + '/archive'},
            {'name': 'ipad-dashboard.tar.gz.sha256', 'browser_download_url': url + '/checksum'}]}).encode(),
            '/archive': archive, '/checksum': (hashlib.sha256(archive).hexdigest() + '  ipad-dashboard.tar.gz\n').encode()}
        install = base / 'install'
        command = ['bash', str(ROOT / 'scripts/setup.sh'), '--version', 'v2.2.8', '--release-api', url + '/release', '--install-dir', str(install)]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((install / 'config.example.json').read_bytes(), files['config.example.json'])
            self.assertFalse((install / 'config.json').exists())
            (install / 'config.json').write_bytes(b'private settings')
            photo = install / 'src/photos/private.jpg'
            photo.parent.mkdir()
            photo.write_bytes(b'private photo')
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((install / 'config.json').read_bytes(), b'private settings')
            self.assertEqual(photo.read_bytes(), b'private photo')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()