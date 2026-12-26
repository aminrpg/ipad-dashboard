import os
import subprocess
import tempfile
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
        archive.write_text('existing archive')
        bin_dir = base / 'bin'
        bin_dir.mkdir()
        for name, body in {'wget': 'exit 0', 'tar': 'exit 0', 'chmod': 'exit 0', 'hostname': 'echo 127.0.0.1'}.items():
            p = bin_dir / name
            p.write_text('#!/bin/bash\n' + body + '\n')
            p.chmod(0o755)
        env = {**os.environ, 'HOME': str(home), 'PATH': str(bin_dir) + ':' + os.environ['PATH']}
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh')], text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(archive.exists(), result.stdout + result.stderr)
        self.assertEqual(archive.read_text(), 'existing archive')

if __name__ == '__main__':
    unittest.main()
