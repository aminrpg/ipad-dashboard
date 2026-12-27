#!/usr/bin/env python3
"""End-to-end updater tests. All fixtures are retained; no cleanup/deletion."""
import hashlib
import http.server
import io
import json
import os
import pty
import stat
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('UPDATER_TEST_SCRATCH', '/opt/data/cache/scratch'))
SCRATCH.mkdir(parents=True, exist_ok=True)
RUN = Path(tempfile.mkdtemp(prefix='updater-tests-', dir=SCRATCH))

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

class UpdaterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = 'http://127.0.0.1:%d' % cls.http.server_port
        print('Retained test fixtures:', RUN, flush=True)
    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix='case-', dir=RUN))
        self.install = self.home / 'install'
        self.install.mkdir()
        self.bin = self.home / 'bin'
        self.bin.mkdir()
        systemctl = self.bin / 'systemctl'
        systemctl.write_text('#!/bin/sh\nexit 1\n')
        systemctl.chmod(0o755)
        self.env = {**os.environ, 'PATH': str(self.bin) + ':' + os.environ['PATH']}
    def release(self, version='v2.2.0', files=None, extra=None, asset_name='ipad-dashboard.tar.gz', include_template=True, omit_psn=None):
        files = dict(files or {'src/index.html': b'new dashboard', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n'})
        if include_template:
            files.setdefault('config.example.json', b'{}\n')
        files.setdefault('VERSION', (version[1:] + '\n').encode())
        files.setdefault('src/psn_api_psnawp.py', b'# psn fixture\n')
        files.setdefault('scripts/setup_psn.sh', b'#!/bin/sh\n')
        if omit_psn is not None:
            files.pop(omit_psn)
        manifest = {'version': version, 'files': {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}}
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode='w:gz') as tf:
            for name, data in {'release-manifest.json': json.dumps(manifest).encode(), **files}.items():
                info = tarfile.TarInfo('ipad-dashboard/' + name); info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
            if extra:
                info, data = extra
                tf.addfile(info, io.BytesIO(data) if data is not None else None)
        Handler.routes = {'/latest': json.dumps({'tag_name': 'v2.2.0', 'assets': [{'name': asset_name, 'browser_download_url': self.url + '/asset'}]}).encode(), '/asset': stream.getvalue()}
    def run_update(self, *args, env=None):
        return subprocess.run(['bash', str(ROOT / 'update.sh'), '--install-dir', str(self.install), '--release-api', self.url + '/latest', '--yes', *args], text=True, capture_output=True, timeout=20, env=env or self.env)
    def test_rejects_release_without_either_psn_file_before_writes(self):
        marker = self.install / 'user-data'; marker.write_bytes(b'keep')
        for name in ('src/psn_api_psnawp.py', 'scripts/setup_psn.sh'):
            with self.subTest(name=name):
                self.release(omit_psn=name)
                proc = self.run_update()
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn('Invalid release layout', proc.stderr)
                self.assertEqual(marker.read_bytes(), b'keep')
                self.assertEqual(list(self.install.iterdir()), [marker])

    def test_rejects_release_without_template_before_writes(self):
        self.release(include_template=False)
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('Invalid release layout', proc.stderr)
        self.assertEqual(list(self.install.iterdir()), [])

    def test_unmanaged_template_is_preserved_and_untracked(self):
        (self.install / 'config.example.json').write_bytes(b'custom example')
        self.release()
        proc = self.run_update()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual((self.install / 'config.example.json').read_bytes(), b'custom example')
        state = json.loads((self.install / '.ipad-dashboard-update-state.json').read_text())
        self.assertNotIn('config.example.json', state['files'])

    def test_managed_template_update_retains_backup(self):
        self.release()
        first = self.run_update()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.release(files={'src/index.html': b'new dashboard', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n', 'config.example.json': b'{"new": true}\n'})
        second = self.run_update()
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertEqual((self.install / 'config.example.json').read_bytes(), b'{"new": true}\n')
        backups = list(self.home.glob('ipad-dashboard-update-*/backup/config.example.json'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b'{}\n')

    def test_managed_template_conflict_is_not_overwritten(self):
        self.release()
        first = self.run_update()
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.install / 'config.example.json').write_bytes(b'local changes')
        self.release(files={'src/index.html': b'changed', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n', 'config.example.json': b'{"changed": true}\n'})
        result = self.run_update()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.install / 'config.example.json').read_bytes(), b'local changes')
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'new dashboard')

    def test_fresh_install_preserves_user_data(self):
        (self.install / 'src/photos').mkdir(parents=True)
        (self.install / 'src/photos/secret.jpg').write_bytes(b'private photo')
        (self.install / 'src/ps5_config.json').write_text('private ps5')
        (self.install / 'config.json').write_text('private config')
        (self.install / 'unknown.txt').write_text('private')
        self.release()
        proc = self.run_update()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'new dashboard')
        self.assertEqual((self.install / 'src/photos/secret.jpg').read_bytes(), b'private photo')
        self.assertEqual((self.install / 'src/ps5_config.json').read_text(), 'private ps5')
        self.assertEqual((self.install / 'config.json').read_text(), 'private config')
        self.assertEqual((self.install / 'unknown.txt').read_text(), 'private')
        self.assertTrue(os.access(self.install / 'update.sh', os.X_OK))

    def test_self_update_when_running_installed_executable(self):
        self.release()
        first = self.run_update(); self.assertEqual(first.returncode, 0, first.stderr)
        installed = self.install / 'update.sh'
        shutil.copy2(ROOT / 'update.sh', installed)
        state_path = self.install / '.ipad-dashboard-update-state.json'
        state = json.loads(state_path.read_text())
        state['files']['update.sh'] = hashlib.sha256(installed.read_bytes()).hexdigest()
        state_path.write_text(json.dumps(state))
        files = {'src/index.html': b'new dashboard', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\necho new version\n'}
        self.release(files=files)
        proc = subprocess.run([str(installed), '--release-api', self.url + '/latest', '--yes'], text=True, capture_output=True, timeout=20, env=self.env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(installed.read_bytes(), files['update.sh'])
        self.assertTrue(os.access(installed, os.X_OK))

    def test_nonexecuting_updated_scripts_are_made_executable(self):
        self.release()
        first = self.run_update(); self.assertEqual(first.returncode, 0, first.stderr)
        start = self.install / 'scripts/start.sh'
        start.chmod(0o644)
        second = self.run_update()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertTrue(os.access(start, os.X_OK))

    def test_no_preserved_updater_is_made_executable_or_tracked(self):
        self.release()
        updater = self.install / 'update.sh'
        updater.write_bytes(b'#!/bin/bash\n')
        updater.chmod(0o644)
        proc = self.run_update()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(os.access(updater, os.X_OK))
        state = json.loads((self.install / '.ipad-dashboard-update-state.json').read_text())
        self.assertNotIn('update.sh', state['files'])

    def test_first_update_with_modified_updater_keeps_updater(self):
        updater = self.install / 'update.sh'
        updater.write_text('local old updater')
        updater.chmod(0o755)
        self.release()
        proc = self.run_update()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(updater.read_text(), 'local old updater')
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'new dashboard')
        self.assertIn('updater', proc.stdout.lower())

    def test_first_migration_interactive_approval_with_verified_backups(self):
        for name, data in {'src/index.html': b'v2.1 html', 'src/backend.py': b'v2.1 backend', 'scripts/start.sh': b'v2.1 start', 'update.sh': b'unsafe legacy updater', 'src/photos/private.jpg': b'photo', 'config.json': b'private config', 'src/ps5_config.json': b'private ps5', 'unknown.txt': b'untouched'}.items():
            path = self.install / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        old = {}
        supports_xattr = hasattr(os, 'setxattr')
        if supports_xattr:
            try: os.setxattr(self.install / 'src/index.html', 'user.dashboard-test', b'private metadata')
            except OSError: supports_xattr = False
        for name in ('src/index.html', 'src/backend.py', 'scripts/start.sh'):
            path = self.install / name
            path.chmod(0o640)
            os.utime(path, ns=(1_600_000_000_000_000_000, 1_600_000_000_000_000_000))
            st = path.stat()
            old[name] = (path.read_bytes(), stat.S_IMODE(st.st_mode), st.st_mtime_ns)
        self.release()
        rejected = self.run_update()
        self.assertNotEqual(rejected.returncode, 0)
        for name, (data, _, _) in old.items(): self.assertEqual((self.install / name).read_bytes(), data)
        master, slave = pty.openpty()
        proc = subprocess.Popen(['bash', str(ROOT / 'update.sh'), '--install-dir', str(self.install), '--release-api', self.url + '/latest', '--yes'], stdin=slave, stdout=slave, stderr=slave, env=self.env, text=False)
        os.close(slave)
        os.write(master, b'y\n')
        proc.wait(timeout=20)
        output = b''
        try:
            while True:
                part = os.read(master, 65536)
                if not part: break
                output += part
        except OSError: pass
        os.close(master)
        self.assertEqual(proc.returncode, 0, output.decode(errors='replace'))
        for name in old: self.assertIn(name, output.decode(errors='replace'))
        for name, (data, mode, mtime) in old.items():
            backups = list(self.home.glob('ipad-dashboard-update-*/backup/' + name))
            self.assertEqual(len(backups), 1, name)
            saved = backups[0]; st = saved.stat()
            self.assertEqual(saved.read_bytes(), data)
            self.assertEqual(stat.S_IMODE(st.st_mode), mode)
            self.assertEqual(st.st_mtime_ns, mtime)
            if name == 'src/index.html' and supports_xattr:
                self.assertEqual(os.getxattr(saved, 'user.dashboard-test'), b'private metadata')
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'new dashboard')
        self.assertEqual((self.install / 'src/backend.py').read_bytes(), b'new backend')
        for name, data in {'update.sh': b'unsafe legacy updater', 'src/photos/private.jpg': b'photo', 'config.json': b'private config', 'src/ps5_config.json': b'private ps5', 'unknown.txt': b'untouched'}.items():
            self.assertEqual((self.install / name).read_bytes(), data)

    def test_existing_unmanaged_root_docs_are_preserved_on_migration(self):
        (self.install / 'src').mkdir()
        (self.install / 'src/index.html').write_bytes(b'old')
        (self.install / 'README.md').write_bytes(b'user notes')
        (self.install / 'requirements.txt').write_bytes(b'user requirements')
        files = {'src/index.html': b'new', 'src/backend.py': b'backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n', 'README.md': b'release doc', 'requirements.txt': b'release dependency'}
        self.release(files=files)
        master, slave = pty.openpty()
        proc = subprocess.Popen(['bash', str(ROOT / 'update.sh'), '--install-dir', str(self.install), '--release-api', self.url + '/latest', '--yes'], stdin=slave, stdout=slave, stderr=slave, env=self.env)
        os.close(slave); os.write(master, b'y\n'); proc.wait(timeout=20)
        output = b''
        try:
            while True: output += os.read(master, 65536)
        except OSError: pass
        os.close(master)
        self.assertEqual(proc.returncode, 0, output.decode(errors='replace'))
        self.assertEqual((self.install / 'README.md').read_bytes(), b'user notes')
        self.assertEqual((self.install / 'requirements.txt').read_bytes(), b'user requirements')
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'new')

    def test_declined_migration_and_piped_approval_make_no_changes(self):
        (self.install / 'src').mkdir()
        path = self.install / 'src/index.html'; path.write_bytes(b'old')
        self.release()
        command = ['bash', str(ROOT / 'update.sh'), '--install-dir', str(self.install), '--release-api', self.url + '/latest', '--yes']
        piped = subprocess.run(command, input='y\n', text=True, capture_output=True, timeout=20, env=self.env)
        self.assertNotEqual(piped.returncode, 0)
        master, slave = pty.openpty()
        proc = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave, env=self.env)
        os.close(slave); os.write(master, b'no\n'); proc.wait(timeout=20)
        os.close(master)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(path.read_bytes(), b'old')
        self.assertFalse((self.install / 'src/backend.py').exists())
        self.assertFalse((self.install / '.ipad-dashboard-update-state.json').exists())

    def test_modified_tracked_ui_offers_replacement_with_backup(self):
        self.release()
        first = self.run_update()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        index = self.install / 'src/index.html'
        index.write_bytes(b'locally customized dashboard')
        files = {'src/index.html': b'updated dashboard', 'src/backend.py': b'new backend',
                 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n'}
        self.release(version='v2.2.4', files=files)
        Handler.routes['/latest'] = json.dumps({'tag_name': 'v2.2.4', 'assets': [
            {'name': 'ipad-dashboard.tar.gz', 'browser_download_url': self.url + '/asset'}]}).encode()
        rejected = self.run_update()
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(index.read_bytes(), b'locally customized dashboard')
        master, slave = pty.openpty()
        proc = subprocess.Popen(['bash', str(ROOT / 'update.sh'), '--install-dir', str(self.install),
                                 '--release-api', self.url + '/latest', '--yes'],
                                stdin=slave, stdout=slave, stderr=slave, env=self.env)
        os.close(slave)
        os.write(master, b'y\n')
        proc.wait(timeout=20)
        output = b''
        try:
            while True:
                output += os.read(master, 65536)
        except OSError:
            pass
        os.close(master)
        self.assertEqual(proc.returncode, 0, output.decode(errors='replace'))
        self.assertIn('src/index.html', output.decode(errors='replace'))
        self.assertEqual(index.read_bytes(), b'updated dashboard')
        backups = list(self.home.glob('ipad-dashboard-update-*/backup/src/index.html'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b'locally customized dashboard')
        state = json.loads((self.install / '.ipad-dashboard-update-state.json').read_text())
        self.assertEqual(state['files']['src/index.html'], hashlib.sha256(b'updated dashboard').hexdigest())

    def test_unmanaged_ui_with_existing_state_is_backed_up_and_tracked(self):
        self.release()
        first = self.run_update()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        index = self.install / 'src/index.html'
        index.write_bytes(b'unmanaged old dashboard')
        state_path = self.install / '.ipad-dashboard-update-state.json'
        state = json.loads(state_path.read_text())
        del state['files']['src/index.html']
        state_path.write_text(json.dumps(state))
        self.release(files={'src/index.html': b'new dashboard release', 'src/backend.py': b'new backend',
                            'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n'})
        master, slave = pty.openpty()
        proc = subprocess.Popen(['bash', str(ROOT / 'update.sh'), '--install-dir', str(self.install),
                                 '--release-api', self.url + '/latest', '--yes'],
                                stdin=slave, stdout=slave, stderr=slave, env=self.env)
        os.close(slave)
        os.write(master, b'y\n')
        proc.wait(timeout=20)
        output = b''
        try:
            while True:
                output += os.read(master, 65536)
        except OSError:
            pass
        os.close(master)
        self.assertEqual(proc.returncode, 0, output.decode(errors='replace'))
        self.assertIn('src/index.html', output.decode(errors='replace'))
        self.assertEqual(index.read_bytes(), b'new dashboard release')
        backups = list(self.home.glob('ipad-dashboard-update-*/backup/src/index.html'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b'unmanaged old dashboard')
        state = json.loads(state_path.read_text())
        self.assertEqual(state['files']['src/index.html'], hashlib.sha256(b'new dashboard release').hexdigest())

    def test_unmanaged_conflict_never_overwritten(self):
        (self.install / 'src').mkdir()
        (self.install / 'src/index.html').write_text('my custom dashboard')
        self.release()
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('require interactive approval', proc.stderr)
        self.assertEqual((self.install / 'src/index.html').read_text(), 'my custom dashboard')
        self.assertFalse((self.install / 'src/backend.py').exists())

    def test_invalid_checksum_is_rejected_before_writes(self):
        self.release()
        archive = Handler.routes['/asset']
        source = io.BytesIO(archive); dest = io.BytesIO()
        with tarfile.open(fileobj=source, mode='r:gz') as old, tarfile.open(fileobj=dest, mode='w:gz') as new:
            for member in old:
                data = old.extractfile(member).read()
                if member.name.endswith('/src/index.html'):
                    data = b'tampered'; member.size = len(data)
                new.addfile(member, io.BytesIO(data))
        Handler.routes['/asset'] = dest.getvalue()
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('Checksum mismatch', proc.stderr)
        self.assertEqual(list(self.install.iterdir()), [])

    def test_unmanaged_version_conflict_requires_migration_approval(self):
        (self.install / 'VERSION').write_text('2.1.0\n')
        self.release()
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('VERSION', proc.stdout)
        self.assertEqual((self.install / 'VERSION').read_text(), '2.1.0\n')
        self.assertFalse((self.install / '.ipad-dashboard-update-state.json').exists())

    def test_modified_managed_version_aborts_before_install(self):
        self.release()
        first = self.run_update()
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.install / 'VERSION').write_text('9.9.9\n')
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual((self.install / 'VERSION').read_text(), '9.9.9\n')

    def test_release_version_file_mismatch_rejected(self):
        self.release(files={'VERSION': b'2.1.0\n', 'src/index.html': b'x', 'src/backend.py': b'x', 'scripts/start.sh': b'x', 'update.sh': b'x'})
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('VERSION and release tag mismatch', proc.stderr)
        self.assertEqual(list(self.install.iterdir()), [])

    def test_reject_version_mismatch_before_writes(self):
        self.release(version='v9.9.9')
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('version mismatch', proc.stderr)
        self.assertEqual(list(self.install.iterdir()), [])

    def test_reject_archive_traversal_and_symlinks(self):
        for name, typ, data in [('../../outside', tarfile.REGTYPE, b'bad'), ('ipad-dashboard/evil', tarfile.SYMTYPE, None)]:
            with self.subTest(name=name):
                info = tarfile.TarInfo(name); info.type = typ
                if data is not None: info.size = len(data)
                else: info.linkname = '../../outside'
                self.release(extra=(info, data))
                proc = self.run_update()
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertEqual(list(self.install.iterdir()), [])
                self.assertFalse((self.home / 'outside').exists())

    def test_reject_extra_data_files_in_release(self):
        info = tarfile.TarInfo('ipad-dashboard/src/photos/private.jpg')
        info.size = 1
        self.release(extra=(info, b'x'))
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('Unapproved release file', proc.stderr)
        self.assertEqual(list(self.install.iterdir()), [])

    def test_reject_wrong_asset_and_http_failure(self):
        self.release(asset_name='wrong.tar.gz')
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('exactly one', proc.stderr)
        Handler.routes = {}
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(list(self.install.iterdir()), [])

    def test_destination_symlink_rejected(self):
        outside = self.home / 'external'; outside.mkdir()
        (self.install / 'src').symlink_to(outside, target_is_directory=True)
        self.release()
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('Symlink', proc.stderr)
        self.assertEqual(list(outside.iterdir()), [])

    def test_hardlinked_destination_is_rejected_without_modifying_other_file(self):
        self.release()
        first = self.run_update(); self.assertEqual(first.returncode, 0, first.stderr)
        outside = self.home / 'outside.txt'
        os.link(self.install / 'src/index.html', outside)
        files = {'src/index.html': b'changed', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n'}
        self.release(files=files)
        proc = self.run_update()
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(outside.read_bytes(), b'new dashboard')

    def test_previous_version_is_not_lost_when_release_drops_managed_file(self):
        files = {'src/index.html': b'new dashboard', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n', 'requirements.txt': b'old dependency'}
        self.release(files=files)
        first = self.run_update(); self.assertEqual(first.returncode, 0, first.stderr)
        files.pop('requirements.txt')
        self.release(files=files)
        second = self.run_update(); self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual((self.install / 'requirements.txt').read_bytes(), b'old dependency')
        files['requirements.txt'] = b'new dependency'
        self.release(files=files)
        third = self.run_update(); self.assertEqual(third.returncode, 0, third.stderr)
        self.assertEqual((self.install / 'requirements.txt').read_bytes(), b'new dependency')

    def test_managed_second_update_keeps_backups(self):
        self.release()
        first = self.run_update(); self.assertEqual(first.returncode, 0, first.stderr)
        files = {'src/index.html': b'newer dashboard', 'src/backend.py': b'new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n'}
        self.release(files=files)
        second = self.run_update(); self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'newer dashboard')
        backups = list(self.home.glob('ipad-dashboard-update-*/backup/src/index.html'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b'new dashboard')
        state = json.loads((self.install / '.ipad-dashboard-update-state.json').read_text())
        self.assertEqual(state['version'], 'v2.2.0')

    def test_systemd_detection_never_restarts_service(self):
        bin_dir = self.home / 'active-bin'; bin_dir.mkdir()
        command = bin_dir / 'systemctl'
        command.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "' + str(self.home / 'calls') + '"\nexit 0\n')
        command.chmod(0o755)
        self.release()
        proc = self.run_update(env={**os.environ, 'PATH': str(bin_dir) + ':' + os.environ['PATH']})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Active systemd service detected', proc.stdout)
        self.assertEqual((self.home / 'calls').read_text().splitlines(), ['is-active --quiet ipad-dashboard.service'])

if __name__ == '__main__':
    unittest.main(verbosity=2)
