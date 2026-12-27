import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = os.environ.get('TMPDIR', '/opt/data/cache/scratch')


class Handler(http.server.BaseHTTPRequestHandler):
    routes = {}

    def do_GET(self):
        data = self.routes.get(self.path)
        self.send_response(200 if data is not None else 404)
        self.end_headers()
        if data is not None:
            self.wfile.write(data)

    def log_message(self, *args):
        pass


class SetupReleaseTests(unittest.TestCase):
    def test_real_archive_installs_without_nested_wrapper(self):
        base = Path(tempfile.mkdtemp(prefix='setup-release-test-', dir=SCRATCH))
        archive = base / 'release.tar.gz'
        build = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.3', '--output', str(archive)], capture_output=True, text=True)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        asset = archive.read_bytes()
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = 'http://127.0.0.1:%d' % server.server_port
        Handler.routes = {'/latest': json.dumps({'tag_name': 'v2.2.3', 'assets': [{'name': 'ipad-dashboard.tar.gz', 'browser_download_url': url + '/archive'}, {'name': 'ipad-dashboard.tar.gz.sha256', 'browser_download_url': url + '/checksum'}]}).encode(), '/archive': asset, '/checksum': (hashlib.sha256(asset).hexdigest() + '  ipad-dashboard.tar.gz\n').encode()}
        home = base / 'home'
        home.mkdir()
        try:
            result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh'), '--version', 'v2.2.3', '--release-api', url + '/latest'], env={**os.environ, 'HOME': str(home)}, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            install = home / 'ipad-dashboard'
            self.assertTrue((install / 'src/backend.py').is_file())
            self.assertTrue((install / 'update.sh').is_file())
            self.assertEqual((install / 'config.example.json').read_bytes(), (ROOT / 'config.example.json').read_bytes())
            self.assertFalse((install / 'config.json').exists())
            copy_config = "from pathlib import Path; data = Path('config.example.json').read_bytes(); f = open('config.json', 'xb'); f.write(data); f.close()"
            first = subprocess.run(['python3', '-c', copy_config], cwd=install, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(json.loads((install / 'config.json').read_bytes()), json.loads((ROOT / 'config.example.json').read_bytes()))
            (install / 'config.json').write_bytes(b'personal settings')
            second = subprocess.run(['python3', '-c', copy_config], cwd=install, capture_output=True, text=True)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual((install / 'config.json').read_bytes(), b'personal settings')
            self.assertFalse((install / 'ipad-dashboard').exists())
            self.assertEqual((install / 'VERSION').read_text().strip(), '2.2.3')
            version = subprocess.run(['python3', '-c', 'import backend; print(backend.VERSION)'], cwd=install / 'src', env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, text=True, capture_output=True)
            self.assertEqual(version.returncode, 0, version.stdout + version.stderr)
            self.assertEqual(version.stdout.strip(), '2.2.3')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
