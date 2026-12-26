"""Exercise deployment from an actual release with isolated fake SSH/SCP."""
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = os.environ.get('TMPDIR', '/opt/data/cache/scratch')


class DeployReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp(prefix='deploy-release-test-', dir=SCRATCH))
        archive = cls.base / 'release.tar.gz'
        version = (ROOT / 'VERSION').read_text().strip()
        result = subprocess.run(['python3', str(ROOT / 'release_package.py'), '--source', str(ROOT),
                                 '--tag', 'v' + version, '--output', str(archive)],
                                text=True, capture_output=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        with tarfile.open(archive) as tf:
            names = tf.getnames()
            assert 'ipad-dashboard/config.json' not in names
            assert not any('/photos/' in name for name in names)
            tf.extractall(cls.base / 'release', filter='data')
        cls.project = cls.base / 'release/ipad-dashboard'

    def setUp(self):
        self.case = Path(tempfile.mkdtemp(prefix='case-', dir=self.base))
        self.remote = self.case / 'remote'
        self.remote.mkdir()
        bins = self.case / 'bin'
        bins.mkdir()
        ssh = bins / 'ssh'
        ssh.write_text('''#!/bin/sh
printf 'ssh\\n' >> "$CALL_LOG"
[ "${FAIL_SSH:-0}" = 0 ] || exit 42
HOME="$REMOTE_HOME"; export HOME
cd "$HOME" || exit 1
exec sh -c "$2"
''')
        ssh.chmod(0o755)
        scp = bins / 'scp'
        scp.write_text('''#!/usr/bin/env python3
import json, os, pathlib, shutil, sys
args = sys.argv[1:]
with open(os.environ['CALL_LOG'], 'a') as f: f.write('scp ' + json.dumps(args) + '\\n')
if os.environ.get('FAIL_SCP') == '1': sys.exit(42)
if args[0] == '-r': args = args[1:]
dest = pathlib.Path(os.environ['REMOTE_HOME']) / args[-1].split(':~/', 1)[1]
for item in args[:-1]:
    path = pathlib.Path(item)
    if path.is_dir(): shutil.copytree(path, dest / path.name)
    else: shutil.copy2(path, dest / path.name)
''')
        scp.chmod(0o755)
        self.log = self.case / 'calls'
        self.env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'],
                    'REMOTE_HOME': str(self.remote), 'CALL_LOG': str(self.log)}

    def deploy(self, project=None, host='\n', **env):
        return subprocess.run(['bash', str((project or self.project) / 'scripts/deploy.sh')],
                              input=host, text=True, capture_output=True, env={**self.env, **env})

    def test_built_release_deploys_required_files_without_active_configuration(self):
        result = self.deploy()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        install = self.remote / 'ipad-dashboard'
        with tarfile.open(self.base / 'release.tar.gz') as tf:
            release_names = {n.removeprefix('ipad-dashboard/') for n in tf.getnames()}
        self.assertEqual({str(p.relative_to(install)) for p in install.rglob('*') if p.is_file()},
                         release_names - {'release-manifest.json'})
        for name in ('VERSION', 'config.example.json', 'requirements.txt', 'README.md',
                     'update.sh', 'src/backend.py', 'src/manifest.json', 'src/dashboard-layout.css',
                     'src/icons/icon.svg', 'src/icons/icon-180.png', 'src/icons/icon-192.png',
                     'src/icons/icon-512.png', 'scripts/start.sh'):
            self.assertEqual((install / name).read_bytes(), (self.project / name).read_bytes(), name)
        self.assertFalse((install / 'config.json').exists())
        self.assertFalse((install / 'src/photos').exists())
        version = subprocess.run(['python3', '-c', 'import backend; print(backend.VERSION)'],
                                 cwd=install / 'src', env={**self.env, 'PYTHONDONTWRITEBYTECODE': '1'},
                                 text=True, capture_output=True)
        self.assertEqual(version.returncode, 0, version.stdout + version.stderr)
        self.assertEqual(version.stdout.strip(), (self.project / 'VERSION').read_text().strip())

    def test_existing_installation_is_untouched_and_not_copied(self):
        install = self.remote / 'ipad-dashboard'
        (install / 'src/photos').mkdir(parents=True)
        (install / 'src/photos/private.jpg').write_bytes(b'private photo')
        (install / 'config.json').write_bytes(b'personal settings')
        (install / 'unrelated').write_bytes(b'unrelated')
        before = {str(p.relative_to(install)): p.read_bytes() for p in install.rglob('*') if p.is_file()}
        result = self.deploy()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, {str(p.relative_to(install)): p.read_bytes() for p in install.rglob('*') if p.is_file()})
        self.assertNotIn('scp ', self.log.read_text())

    def test_dangling_destination_symlink_is_refused(self):
        (self.remote / 'ipad-dashboard').symlink_to('missing')
        result = self.deploy()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.remote / 'ipad-dashboard').is_symlink())
        self.assertFalse((self.remote / 'missing').exists())
        self.assertNotIn('scp ', self.log.read_text())

    def test_source_tree_does_not_copy_private_files(self):
        project = self.case / 'source'
        shutil.copytree(self.project, project)
        (project / 'config.json').write_text('private config')
        (project / 'src/photos').mkdir()
        (project / 'src/photos/private.jpg').write_bytes(b'private photo')
        (project / 'src/ps5_config.json').write_text('private credentials')
        (project / 'scripts/private').write_text('private script')
        result = self.deploy(project)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        install = self.remote / 'ipad-dashboard'
        self.assertFalse((install / 'config.json').exists())
        self.assertFalse((install / 'src/photos').exists())
        self.assertFalse((install / 'src/ps5_config.json').exists())
        self.assertFalse((install / 'scripts/private').exists())

    def test_missing_required_file_fails_before_remote_changes(self):
        project = self.case / 'incomplete'
        shutil.copytree(self.project, project)
        (project / 'config.example.json').rename(project / 'template.saved')
        result = self.deploy(project)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing release file: config.example.json', result.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.remote / 'ipad-dashboard').exists())

    def test_symlinked_source_file_fails_before_remote_changes(self):
        project = self.case / 'symlinked'
        shutil.copytree(self.project, project)
        (project / 'src/backend.py').rename(project / 'src/backend.saved')
        (project / 'src/backend.py').symlink_to('backend.saved')
        result = self.deploy(project)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Symlinked source file: src/backend.py', result.stderr)
        self.assertFalse(self.log.exists())

    def test_invalid_host_does_not_invoke_transport(self):
        result = self.deploy(host='host; touch bad\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_ssh_or_scp_failure_is_not_reported_as_success(self):
        for var in ('FAIL_SSH', 'FAIL_SCP'):
            with self.subTest(var=var):
                # Each subcase gets a different isolated fake remote.
                remote = self.case / var
                remote.mkdir()
                result = self.deploy(REMOTE_HOME=str(remote), **{var: '1'})
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Files copied successfully', result.stdout)
