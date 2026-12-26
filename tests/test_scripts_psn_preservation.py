import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class PSNPreservationTests(unittest.TestCase):
    def test_existing_config_prevents_client_invocation(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-psn-preserve-', dir=SCRATCH))
        config = base / 'psn_config.json'
        config.write_text('private existing configuration')
        bins = base / 'bin'
        bins.mkdir()
        fake = bins / 'python3'
        fake.write_text('#!/bin/bash\nif [ "$1" = -c ]; then exit 0; fi\nprintf invoked > "$CALL_LOG"\nexit 0\n')
        fake.chmod(0o755)
        pip = bins / 'pip3'
        pip.write_text('#!/bin/bash\nexit 97\n')
        pip.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup_psn.sh')], input='fake-token\n', cwd=base, env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((base / 'calls').exists())
        self.assertEqual(config.read_text(), 'private existing configuration')

if __name__ == '__main__':
    unittest.main()
