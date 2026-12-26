import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class DeployReleaseTests(unittest.TestCase):
    def test_deploy_includes_version_and_full_pwa_source(self):
        base = Path(tempfile.mkdtemp(prefix='deploy-release-test-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        bins = base / 'bin'; bins.mkdir()
        for name, body in {'ssh': 'exit 0', 'scp': 'printf "%s\\n" "$@" >> "$CALL_LOG"'}.items():
            path = bins / name; path.write_text('#!/bin/sh\n' + body + '\n'); path.chmod(0o755)
        log = base / 'calls'
        result = subprocess.run(['bash', str(ROOT / 'scripts/deploy.sh')], input='\n', text=True, capture_output=True, env={**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(log)})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = log.read_text().splitlines()
        self.assertIn(str(ROOT / 'VERSION'), args)
        self.assertIn(str(ROOT / 'src'), args)
        for name in ('index.html', 'dashboard-layout.css', 'manifest.json', 'icons/icon.svg', 'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png'):
            self.assertTrue((ROOT / 'src' / name).is_file())

    def test_mock_transport_copies_runtime_and_refuses_existing_remote(self):
        base = Path(tempfile.mkdtemp(prefix='deploy-transport-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        remote = base / 'remote'; remote.mkdir()
        bins = base / 'bin'; bins.mkdir()
        ssh = bins / 'ssh'
        ssh.write_text('#!/bin/sh\nHOME="$REMOTE_HOME"; export HOME; exec sh -c "$2"\n'); ssh.chmod(0o755)
        scp = bins / 'scp'
        scp.write_text('''#!/usr/bin/env python3
import os, pathlib, shutil, sys
args = sys.argv[1:]
recursive = args[0] == '-r'
if recursive: args = args[1:]
dest = pathlib.Path(os.environ['REMOTE_HOME']) / args[-1].split(':~/', 1)[1]
for src in args[:-1]:
    path = pathlib.Path(src)
    if path.is_dir(): shutil.copytree(path, dest / path.name)
    else: shutil.copy2(path, dest / path.name)
'''); scp.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'REMOTE_HOME': str(remote)}
        cmd = ['bash', str(ROOT / 'scripts/deploy.sh')]
        result = subprocess.run(cmd, input='\n', text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        install = remote / 'ipad-dashboard'
        for name in ('VERSION', 'config.json', 'src/backend.py', 'src/manifest.json', 'src/dashboard-layout.css', 'src/icons/icon.svg', 'src/icons/icon-180.png', 'src/icons/icon-192.png', 'src/icons/icon-512.png'):
            self.assertEqual((install / name).read_bytes(), (ROOT / name).read_bytes())
        version = subprocess.run(['python3', '-c', 'import backend; print(backend.VERSION)'], cwd=install / 'src', env={**env, 'PYTHONDONTWRITEBYTECODE': '1'}, text=True, capture_output=True)
        self.assertEqual(version.returncode, 0, version.stdout + version.stderr)
        self.assertEqual(version.stdout.strip(), (ROOT / 'VERSION').read_text().strip())
        photo = install / 'src/photos/private.jpg'; photo.write_bytes(b'private')
        config = install / 'config.json'; config.write_bytes(b'personal settings')
        result = subprocess.run(cmd, input='\n', text=True, capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(photo.read_bytes(), b'private')
        self.assertEqual(config.read_bytes(), b'personal settings')
