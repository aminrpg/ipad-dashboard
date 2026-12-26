import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class PSNSetupTests(unittest.TestCase):
    def test_token_test_failure_returns_nonzero_from_any_directory(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-psn-test-', dir=SCRATCH))
        bins = base / 'bin'
        bins.mkdir()
        p = bins / 'python3'
        p.write_text('''#!/bin/bash
if [ "$1" = "-c" ]; then exit 0; fi
printf '%s\\n' "$1" > "$CALL_LOG"
exit 7
''')
        p.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup_psn.sh')], input='fake-token\n', text=True, capture_output=True, cwd=base, env=env)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((base / 'calls').read_text().strip(), str(ROOT / 'src/psn_api.py'))

if __name__ == '__main__':
    unittest.main()
