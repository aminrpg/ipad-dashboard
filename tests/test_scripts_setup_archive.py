import hashlib
import http.server
import json
import os
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))


class SetupArchiveTests(unittest.TestCase):
    def test_setup_preserves_existing_home_archive(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-setup-test-', dir=SCRATCH))
        home = base / 'home'
        home.mkdir()
        archive = home / 'ipad-dashboard.tar.gz'
        archive.write_bytes(b'existing archive')
        candidate = base / 'candidate.tar.gz'
        build = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.1', '--output', str(candidate)], text=True, capture_output=True, timeout=30)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        data = candidate.read_bytes()

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                payload = self.server.routes.get(self.path)
                self.send_response(200 if payload is not None else 404)
                self.end_headers()
                if payload is not None:
                    self.wfile.write(payload)
            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        url = 'http://127.0.0.1:%d' % server.server_port
        server.routes = {
            '/latest': json.dumps({'tag_name': 'v2.2.1', 'assets': [
                {'name': 'ipad-dashboard.tar.gz', 'browser_download_url': url + '/archive'},
                {'name': 'ipad-dashboard.tar.gz.sha256', 'browser_download_url': url + '/sha256'},
            ]}).encode(),
            '/archive': data,
            '/sha256': (hashlib.sha256(data).hexdigest() + '  ipad-dashboard.tar.gz\n').encode(),
        }
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            env = {**os.environ, 'HOME': str(home), 'TMPDIR': str(base)}
            result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh'), '--version', 'v2.2.1', '--release-api', url + '/latest'], text=True, capture_output=True, env=env, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(archive.is_file())
            self.assertEqual(archive.read_bytes(), b'existing archive')
            self.assertTrue((home / 'ipad-dashboard/src/backend.py').is_file())
            self.assertTrue((home / 'ipad-dashboard/scripts/start.sh').is_file())
            self.assertFalse((home / 'ipad-dashboard/ipad-dashboard').exists())
            stage = Path(next(line.split(': ', 1)[1] for line in result.stdout.splitlines() if line.startswith('Retained downloads and staging:')))
            self.assertNotEqual(stage / 'ipad-dashboard.tar.gz', archive)
            self.assertEqual((stage / 'ipad-dashboard.tar.gz').read_bytes(), data)
            self.assertEqual((stage / 'ipad-dashboard.tar.gz.sha256').read_bytes(), server.routes['/sha256'])
            self.assertEqual((stage / 'release.json').read_bytes(), server.routes['/latest'])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
