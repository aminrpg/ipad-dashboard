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
        bin_dir = base / 'bin'
        bin_dir.mkdir()
        stub(bin_dir, 'wget', 'exit 99')
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh')], input='y\n', text=True,
                                capture_output=True, env={**os.environ, 'HOME': str(home), 'PATH': str(bin_dir) + ':' + os.environ['PATH']})
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(marker.exists(), result.stdout + result.stderr)
        self.assertEqual(marker.read_text(), 'preserve me')

if __name__ == '__main__':
    unittest.main()
