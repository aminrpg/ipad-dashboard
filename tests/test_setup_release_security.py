import hashlib
import http.server
import io
import json
import os
from pathlib import Path
import pty
import subprocess
import tarfile
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]

class Handler(http.server.BaseHTTPRequestHandler):
    routes = {}
    def do_GET(self):
        value = self.routes.get(self.path)
        self.send_response(200 if value is not None else 404); self.end_headers()
        if value is not None: self.wfile.write(value)
    def log_message(self, *args): pass

class SetupSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp(prefix='setup-security-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        cls.archive = cls.base / 'real.tar.gz'
        subprocess.run(['python3', str(ROOT / 'release_package.py'), '--tag', 'v2.2.7', '--output', str(cls.archive)], check=True, capture_output=True)
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.thread.start()
        cls.url = 'http://127.0.0.1:%d' % cls.server.server_port
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix='setup-home-', dir=self.base))
        self.env = {**os.environ, 'HOME': str(self.home), 'TMPDIR': str(self.home)}
    def serve(self, data=None, tag='v2.2.7', bad_hash=False):
        data = self.archive.read_bytes() if data is None else data
        checksum = ('0' * 64 if bad_hash else hashlib.sha256(data).hexdigest()) + '  ipad-dashboard.tar.gz\n'
        Handler.routes = {'/latest': json.dumps({'tag_name': tag, 'assets': [{'name': 'ipad-dashboard.tar.gz', 'browser_download_url': self.url + '/asset'}, {'name': 'ipad-dashboard.tar.gz.sha256', 'browser_download_url': self.url + '/hash'}]}).encode(), '/asset': data, '/hash': checksum.encode()}
    def run_setup(self, *args):
        return subprocess.run(['bash', str(ROOT / 'scripts/setup.sh'), '--version', 'v2.2.7', '--release-api', self.url + '/latest', *args], capture_output=True, text=True, env=self.env, timeout=30)
    def test_refuses_mismatched_tag_and_archive_hash(self):
        for tag, bad in [('v2.2.0', False), ('v2.2.7', True)]:
            self.serve(tag=tag, bad_hash=bad)
            result = self.run_setup()
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse((self.home / 'ipad-dashboard').exists())
    def test_rejects_traversal_and_links(self):
        for name, kind in [('ipad-dashboard/../escaped', 'file'), ('ipad-dashboard/src/evil', 'symlink'), ('ipad-dashboard/src/hard', 'hardlink')]:
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode='w:gz') as tf:
                info = tarfile.TarInfo(name)
                if kind == 'file': info.size = 3; tf.addfile(info, io.BytesIO(b'bad'))
                else:
                    info.type = tarfile.SYMTYPE if kind == 'symlink' else tarfile.LNKTYPE
                    info.linkname = '../../outside'; tf.addfile(info)
            self.serve(buf.getvalue())
            result = self.run_setup()
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse((self.home / 'ipad-dashboard').exists())
            self.assertFalse((self.home / 'escaped').exists())
    def test_rejects_missing_psn_files_with_consistent_manifest(self):
        with tarfile.open(self.archive, 'r:gz') as src:
            original = {m.name: src.extractfile(m).read() for m in src}
        for missing in ('src/psn_api_psnawp.py', 'scripts/setup_psn.sh'):
            with self.subTest(missing=missing):
                files = dict(original)
                files.pop('ipad-dashboard/' + missing)
                manifest_name = 'ipad-dashboard/release-manifest.json'
                manifest = json.loads(files[manifest_name]); manifest['files'].pop(missing)
                files[manifest_name] = json.dumps(manifest).encode()
                buf = io.BytesIO()
                with tarfile.open(fileobj=buf, mode='w:gz') as dst:
                    for name, data in files.items():
                        info = tarfile.TarInfo(name); info.size = len(data); dst.addfile(info, io.BytesIO(data))
                self.serve(buf.getvalue())
                result = self.run_setup()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Invalid release layout', result.stderr)
                self.assertFalse((self.home / 'ipad-dashboard').exists())

    def test_rejects_missing_template_even_with_consistent_manifest(self):
        buf = io.BytesIO()
        with tarfile.open(self.archive, 'r:gz') as src:
            files = {m.name: src.extractfile(m).read() for m in src}
        files.pop('ipad-dashboard/config.example.json')
        manifest_name = 'ipad-dashboard/release-manifest.json'
        manifest = json.loads(files[manifest_name])
        manifest['files'].pop('config.example.json')
        files[manifest_name] = json.dumps(manifest).encode()
        with tarfile.open(fileobj=buf, mode='w:gz') as dst:
            for name, data in files.items():
                info = tarfile.TarInfo(name); info.size = len(data)
                dst.addfile(info, io.BytesIO(data))
        self.serve(buf.getvalue())
        result = self.run_setup()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Invalid release layout', result.stderr)
        self.assertFalse((self.home / 'ipad-dashboard').exists())

    def test_rejects_manifest_checksum_tampering(self):
        buf = io.BytesIO()
        with tarfile.open(self.archive, 'r:gz') as src, tarfile.open(fileobj=buf, mode='w:gz') as dst:
            for member in src:
                data = src.extractfile(member).read()
                if member.name.endswith('/VERSION'): data = b'9.9.9\n'
                member.size = len(data); dst.addfile(member, io.BytesIO(data))
        self.serve(buf.getvalue())
        result = self.run_setup()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Checksum mismatch', result.stderr)
        self.assertFalse((self.home / 'ipad-dashboard').exists())
    def test_existing_install_and_symlink_refused(self):
        self.serve()
        install = self.home / 'ipad-dashboard'; install.mkdir()
        photo = install / 'photo.jpg'; photo.write_bytes(b'keep')
        result = self.run_setup()
        self.assertNotEqual(result.returncode, 0); self.assertEqual(photo.read_bytes(), b'keep')
        alias = self.home / 'alias'; alias.symlink_to(install, target_is_directory=True)
        result = self.run_setup('--install-dir', str(alias))
        self.assertNotEqual(result.returncode, 0); self.assertEqual(photo.read_bytes(), b'keep')
    def test_prepared_updater_interactive_migration(self):
        self.serve()
        install = self.home / 'existing'; (install / 'src/photos').mkdir(parents=True)
        (install / 'src/backend.py').write_bytes(b'old application')
        (install / 'src/photos/private.jpg').write_bytes(b'photo')
        (install / 'config.json').write_bytes(b'config')
        (install / 'update.sh').write_bytes(b'old updater')
        result = self.run_setup('--prepare-updater')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        updater = Path(next(line.split(': ', 1)[1] for line in result.stdout.splitlines() if line.startswith('Prepared separate updater:')))
        self.assertTrue(updater.is_file())
        bins = self.home / 'bin'; bins.mkdir()
        systemctl = bins / 'systemctl'; systemctl.write_text('#!/bin/sh\nexit 1\n'); systemctl.chmod(0o755)
        env = {**self.env, 'PATH': str(bins) + ':' + os.environ['PATH']}
        master, slave = pty.openpty()
        proc = subprocess.Popen(['bash', str(updater), '--install-dir', str(install), '--release-api', self.url + '/latest'], stdin=slave, stdout=slave, stderr=slave, env=env)
        os.close(slave); os.write(master, b'y\ny\n'); proc.wait(timeout=30)
        transcript = b''
        try:
            while True: transcript += os.read(master, 65536)
        except OSError: pass
        os.close(master)
        self.assertEqual(proc.returncode, 0, transcript.decode(errors='replace'))
        self.assertEqual((install / 'src/photos/private.jpg').read_bytes(), b'photo')
        self.assertEqual((install / 'config.json').read_bytes(), b'config')
        self.assertEqual((install / 'update.sh').read_bytes(), b'old updater')
        self.assertEqual((install / 'VERSION').read_text().strip(), '2.2.7')
        self.assertEqual(len(list(self.home.glob('ipad-dashboard-update-*/backup/src/backend.py'))), 1)