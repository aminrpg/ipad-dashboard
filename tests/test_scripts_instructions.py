import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class InstructionsTests(unittest.TestCase):
    def test_setup_prints_existing_dashboard_entrypoint(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-setup-instructions-', dir=SCRATCH))
        bins = base / 'bin'
        bins.mkdir()
        for name, body in {'wget': 'exit 0', 'tar': 'exit 0', 'chmod': 'exit 0', 'hostname': 'echo 127.0.0.1'}.items():
            p = bins / name
            p.write_text('#!/bin/bash\n' + body + '\n')
            p.chmod(0o755)
        env = {**os.environ, 'HOME': str(base), 'TMPDIR': str(base), 'PATH': str(bins) + ':' + os.environ['PATH']}
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup.sh')], text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('/index_v2.html', result.stdout)
        self.assertIn('http://127.0.0.1:8888/', result.stdout)
        self.assertTrue((ROOT / 'src/index.html').exists())

if __name__ == '__main__':
    unittest.main()
