import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))


def fixture():
    return Path(tempfile.mkdtemp(prefix='dashboard-scripts-test-', dir=SCRATCH))


def stub(directory, name, body):
    path = directory / name
    path.write_text('#!/bin/bash\n' + body + '\n')
    path.chmod(0o755)


class ScriptsSafetyTests(unittest.TestCase):
    def test_setup_preserves_existing_install_even_when_confirmed(self):
        base = fixture()
        home = base / 'home'
        home.mkdir()
        install = home / 'ipad-dashboard'
        install.mkdir()
        marker = install / 'personal-data'
        marker.write_text('preserve me')
        (install / 'src/photos').mkdir(parents=True)
        photo = install / 'src/photos/private.jpg'
        photo.write_bytes(b'photo')
        config = install / 'config.json'
        config.write_bytes(b'config')
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh'), '--version', 'v2.2.1',
                                 '--release-api', 'http://127.0.0.1:1/latest'], input='y\n', text=True,
                                capture_output=True, env={**os.environ, 'HOME': str(home), 'TMPDIR': str(base)}, timeout=30)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Installation path already exists', result.stderr)
        self.assertTrue(marker.exists(), result.stdout + result.stderr)
        self.assertEqual(marker.read_text(), 'preserve me')
        self.assertEqual(photo.read_bytes(), b'photo')
        self.assertEqual(config.read_bytes(), b'config')
        self.assertFalse(list(base.glob('ipad-dashboard-setup-*')), 'refusal must precede staging and download')

if __name__ == '__main__':
    unittest.main()
