#!/usr/bin/env python3
"""Release-builder contract; retained local fixtures, no external services."""
import ast
import functools
import hashlib
import http.server
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import threading
import unittest
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('RELEASE_TEST_SCRATCH', tempfile.gettempdir()))
SCRATCH.mkdir(parents=True, exist_ok=True)
RUN = Path(tempfile.mkdtemp(prefix='release-packaging-tests-', dir=SCRATCH))
BUILDER = ROOT / 'release_package.py'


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


class PackagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        print('Retained release test fixtures:', RUN, flush=True)
        cls.snapshot = RUN / 'source'
        cls.snapshot.mkdir()
        # A single committed tree snapshot avoids racing edits by other workers.
        # The test module may be present as an uncommitted new file.
        test_dir = cls.snapshot / 'tests'
        test_dir.mkdir()
        archive = subprocess.run(['git', 'archive', os.environ.get('RELEASE_TEST_TREE', 'HEAD'), 'VERSION', 'update.sh', 'README.md', 'requirements.txt', 'config.example.json', 'src', 'scripts'], cwd=ROOT, check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
            tf.extractall(cls.snapshot, filter='data')
        shutil.copy2(ROOT / 'tests/test_updater.py', test_dir / 'test_updater.py')
        cls.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Routes)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = 'http://127.0.0.1:%d' % cls.http.server_port

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()

    def setUp(self):
        self.case = Path(tempfile.mkdtemp(prefix='case-', dir=RUN))

    def build(self, tag='v2.2.2', name='release.tar.gz'):
        output = self.case / name
        proc = subprocess.run(['python3', str(BUILDER), '--source', str(self.snapshot), '--tag', tag, '--output', str(output)], text=True, capture_output=True)
        return proc, output

    def test_builder_rejects_missing_template(self):
        source = self.case / 'missing-template'
        shutil.copytree(self.snapshot, source)
        (source / 'config.example.json').rename(source / 'config.example.saved')
        output = self.case / 'missing.tar.gz'
        result = subprocess.run(['python3', str(BUILDER), '--source', str(source), '--tag', 'v2.2.2', '--output', str(output)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing required release file: config.example.json', result.stderr)
        self.assertFalse(output.exists())

    def test_invalid_release_tags_fail_closed(self):
        for tag in ('v01.2.3', 'v1.2.3-', 'v1.2.3-..', 'v1.2.3+foo..bar', 'v1.2.3-01'):
            with self.subTest(tag=tag):
                proc, output = self.build(tag=tag, name='invalid-' + tag + '.tar.gz')
                self.assertNotEqual(proc.returncode, 0)
                self.assertFalse(output.exists())
                self.assertIn('Invalid release tag', proc.stderr)

    def test_builder_busts_css_cache_from_version_file(self):
        source = self.case / 'next-source'
        shutil.copytree(self.snapshot, source)
        (source / 'VERSION').write_text('9.8.7\n')
        output = self.case / 'next.tar.gz'
        proc = subprocess.run(['python3', str(BUILDER), '--source', str(source), '--tag', 'v9.8.7', '--output', str(output)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with tarfile.open(output) as tf:
            html = tf.extractfile('ipad-dashboard/src/index.html').read()
        self.assertIn(b'dashboard-layout.css?v=9.8.7', html)

    def test_backend_requires_valid_installed_version(self):
        install = self.case / 'backend-install'
        (install / 'src').mkdir(parents=True)
        shutil.copy2(self.snapshot / 'src/backend.py', install / 'src/backend.py')
        version = install / 'VERSION'
        version.write_text('7.8.9\n')
        spec = importlib.util.spec_from_file_location('version_backend', install / 'src/backend.py')
        backend = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(backend)
        self.assertEqual(backend.get_version(), '7.8.9')
        version.write_text('7.8.9\nextra')
        with self.assertRaises(ValueError):
            backend.get_version()

    def test_allowlist_matches_updater(self):
        spec = importlib.util.spec_from_file_location('release_package', BUILDER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        updater = (self.snapshot / 'update.sh').read_text().split("<<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]
        tree = ast.parse(updater)
        assignments = {node.targets[0].id: ast.literal_eval(node.value)
                       for node in tree.body if isinstance(node, ast.Assign)
                       and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                       and node.targets[0].id in ('ALLOWED', 'REQUIRED')}
        self.assertEqual(set(module.ALLOWED), assignments['ALLOWED'])
        self.assertTrue(assignments['REQUIRED'] <= module.REQUIRED)

    def test_package_contract_reproducible_and_rejects_invalid_tag(self):
        proc, output = self.build()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        with tarfile.open(output, 'r:gz') as tf:
            members = tf.getmembers()
            self.assertTrue(all(m.name.startswith('ipad-dashboard/') and m.isfile() for m in members))
            content = {m.name[len('ipad-dashboard/'):]: tf.extractfile(m).read() for m in members}
            manifest = json.loads(content.pop('release-manifest.json'))
            self.assertEqual(manifest['version'], 'v2.2.2')
            self.assertEqual(content['VERSION'], b'2.2.2\n')
            self.assertTrue({'src/manifest.json', 'src/icons/icon-180.png', 'src/icons/icon-192.png', 'src/icons/icon-512.png'} <= set(content))
            self.assertEqual(manifest['files'], {k: hashlib.sha256(v).hexdigest() for k, v in content.items()})
            self.assertTrue({'update.sh', 'src/index.html', 'src/backend.py', 'scripts/start.sh', 'src/dashboard-layout.css', 'requirements.txt'} <= set(content))
            self.assertEqual(content['config.example.json'], (self.snapshot / 'config.example.json').read_bytes())
            self.assertFalse(any('photos/' in n or ('config' in n.lower() and n != 'config.example.json') for n in content))
            self.assertTrue(all(m.mode & 0o111 for m in members if m.name.endswith('.sh')))
        proc2, output2 = self.build(name='second.tar.gz')
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        self.assertEqual(output.read_bytes(), output2.read_bytes())
        proc3, _ = self.build(tag='v2.2.2/evil', name='invalid.tar.gz')
        self.assertNotEqual(proc3.returncode, 0)
        proc4, _ = self.build(tag='v9.9.9', name='mismatch.tar.gz')
        self.assertNotEqual(proc4.returncode, 0)
        before = output.read_bytes()
        proc5, _ = self.build()
        self.assertNotEqual(proc5.returncode, 0)
        self.assertEqual(output.read_bytes(), before)

    def test_unsafe_sources_are_rejected_and_private_files_are_excluded(self):
        source = self.case / 'source'
        shutil.copytree(self.snapshot, source)
        (source / 'src/photos').mkdir(exist_ok=True)
        (source / 'src/photos/private.jpg').write_bytes(b'PRIVATE_MARKER')
        (source / 'config.json').write_bytes(b'PRIVATE_MARKER')
        (source / 'src/ps5_config.json').write_bytes(b'PRIVATE_MARKER')
        (source / '.env').write_bytes(b'PRIVATE_MARKER')
        output = self.case / 'clean.tar.gz'
        command = ['python3', str(BUILDER), '--source', str(source), '--tag', 'v2.2.2', '--output', str(output)]
        proc = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with tarfile.open(output, 'r:gz') as tf:
            self.assertTrue(all(b'PRIVATE_MARKER' not in tf.extractfile(m).read() for m in tf if m.isfile()))
        # Replacing an allowlisted source with a link must fail before output creation.
        original = source / 'src/index.html'
        original.rename(source / 'src/index.saved')
        original.symlink_to('index.saved')
        command[-1] = str(self.case / 'unsafe.tar.gz')
        proc = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse((self.case / 'unsafe.tar.gz').exists())

    def test_real_updater_installs_built_release_and_preserves_user_data(self):
        proc, output = self.build()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        install = self.case / 'install'
        install.mkdir()
        with tarfile.open(output, 'r:gz') as tf:
            files = {m.name[len('ipad-dashboard/'):]: tf.extractfile(m).read() for m in tf if m.isfile() and not m.name.endswith('/release-manifest.json')}
        # Managed legacy installation before VERSION was introduced.
        old = dict(files)
        old.pop('VERSION')
        old['src/index.html'] += b'\n<!-- legacy -->\n'
        for name, data in old.items():
            dest = install / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            dest.chmod(0o755 if name.endswith('.sh') else 0o644)
        (install / '.ipad-dashboard-update-state.json').write_text(json.dumps({'format': 1, 'version': 'v2.1.0', 'files': {k: hashlib.sha256(v).hexdigest() for k, v in old.items()}}))
        private = {'src/photos/private.jpg': b'private photo', 'config.json': b'private config', 'src/ps5_config.json': b'private ps5', 'custom.txt': b'custom'}
        for name, data in private.items():
            path = install / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        fakebin = self.case / 'bin'
        fakebin.mkdir()
        fake = fakebin / 'systemctl'
        fake.write_text('#!/bin/sh\nexit 1\n')
        fake.chmod(0o755)
        Routes.routes = {'/latest': json.dumps({'tag_name': 'v2.2.2', 'assets': [{'name': 'ipad-dashboard.tar.gz', 'browser_download_url': self.url + '/asset'}]}).encode(), '/asset': output.read_bytes()}
        updated = subprocess.run(['bash', str(self.snapshot / 'update.sh'), '--install-dir', str(install), '--release-api', self.url + '/latest', '--yes'], capture_output=True, text=True, timeout=30, env={**os.environ, 'PATH': str(fakebin) + ':' + os.environ['PATH']})
        self.assertEqual(updated.returncode, 0, updated.stdout + updated.stderr)
        for name, data in private.items():
            self.assertEqual((install / name).read_bytes(), data)
        self.assertEqual(json.loads((install / '.ipad-dashboard-update-state.json').read_text())['version'], 'v2.2.2')
        self.assertTrue(all(os.access(install / n, os.X_OK) for n in files if n.endswith('.sh')))
        self.assertTrue(list(self.case.glob('ipad-dashboard-update-*/backup/src/index.html')))
        spec = importlib.util.spec_from_file_location('installed_backend', install / 'src/backend.py')
        backend = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(backend)
        handler = functools.partial(backend.DashboardHandler, directory=str(install / 'src'))
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = 'http://127.0.0.1:%d' % server.server_port
            with urllib.request.urlopen(base + '/api/version') as response:
                self.assertEqual(json.load(response)['version'], '2.2.2')
            with urllib.request.urlopen(base + '/dashboard-layout.css?v=2.2.2') as response:
                self.assertEqual(response.read(), files['src/dashboard-layout.css'])
            with urllib.request.urlopen(base + '/icons/icon.svg') as response:
                self.assertEqual(response.read(), files['src/icons/icon.svg'])
            for name in ('manifest.json', 'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png'):
                with urllib.request.urlopen(base + '/' + name) as response:
                    self.assertEqual(response.read(), files['src/' + name])
            self.assertIn(b'dashboard-layout.css?v=2.2.2', (install / 'src/index.html').read_bytes())
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main(verbosity=2)
