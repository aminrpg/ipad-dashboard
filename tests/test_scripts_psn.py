import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class PSNSetupTests(unittest.TestCase):
    def test_noninteractive_setup_fails_without_leaking_or_writing(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-psn-test-', dir=SCRATCH))
        env = {**os.environ, 'HOME': str(base)}
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup_psn.sh')], input='fake-token\n', text=True, capture_output=True, cwd=base, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('fake-token', result.stdout + result.stderr)
        self.assertFalse((base / '.config/ipad-dashboard/psn.json').exists())
        self.assertFalse((base / 'psn_config.json').exists())

if __name__ == '__main__':
    unittest.main()
