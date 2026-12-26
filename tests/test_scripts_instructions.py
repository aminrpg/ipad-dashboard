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


class InstructionsTests(unittest.TestCase):
    def test_setup_prints_existing_dashboard_entrypoint(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-setup-instructions-', dir=SCRATCH))
        archive = base / 'candidate.tar.gz'
        build = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.1', '--output', str(archive)], text=True, capture_output=True, timeout=30)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        data = archive.read_bytes()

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
            env = {**os.environ, 'HOME': str(base), 'TMPDIR': str(base)}
            result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh'), '--version', 'v2.2.1', '--release-api', url + '/latest'], text=True, capture_output=True, env=env, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            install = base / 'ipad-dashboard'
            self.assertIn('Start with: cd "{}" && ./scripts/start.sh'.format(install), result.stdout)
            self.assertIn('No dependencies installed and no service started or restarted.', result.stdout)
            self.assertNotIn('/index_v2.html', result.stdout)
            self.assertTrue((install / 'src/index.html').is_file())
            self.assertTrue((install / 'src/backend.py').is_file())
            start = install / 'scripts/start.sh'
            self.assertTrue(start.is_file())
            self.assertTrue(os.access(start, os.X_OK))
            self.assertIn('http://localhost:8888/', start.read_text())
            self.assertIn('exec python3 backend.py', start.read_text())
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
