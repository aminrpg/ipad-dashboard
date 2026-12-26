import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class LaunchTests(unittest.TestCase):
    def test_start_uses_backend_from_project_src(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-launch-test-', dir=SCRATCH))
        bins = base / 'bin'
        bins.mkdir()
        python = bins / 'python3'
        python.write_text('#!/bin/bash\nprintf "%s\\n%s\\n" "$PWD" "$1" > "$CALL_LOG"\n')
        python.chmod(0o755)
        host = bins / 'hostname'
        host.write_text('#!/bin/bash\necho 192.0.2.10\n')
        host.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(ROOT / 'scripts/start.sh')], cwd=base, text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((base / 'calls').read_text().splitlines(), [str(ROOT / 'src'), 'backend.py'])
        self.assertIn('192.0.2.10:8888', result.stdout)

    def test_start_missing_backend_fails_without_invoking_python(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-launch-missing-', dir=SCRATCH))
        (base / 'scripts').mkdir()
        (base / 'src').mkdir()
        shutil.copy2(ROOT / 'scripts/start.sh', base / 'scripts/start.sh')
        result = subprocess.run(['bash', str(base / 'scripts/start.sh')], cwd=base, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('backend.py not found', result.stdout)

if __name__ == '__main__':
    unittest.main()
