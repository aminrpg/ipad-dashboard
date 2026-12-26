import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class DeploymentTests(unittest.TestCase):
    def test_deploy_copies_real_project_and_fails_on_copy_error(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-deploy-test-', dir=SCRATCH))
        bin_dir = base / 'bin'
        bin_dir.mkdir()
        log = base / 'calls'
        for name, body in {
            'ssh': 'printf "ssh %s\\n" "$*" >> "$CALL_LOG"',
            'scp': '''printf "scp %s\\n" "$*" >> "$CALL_LOG"
for arg in "$@"; do
  case "$arg" in /*) [ -e "$arg" ] || exit 22;; esac
done''',
        }.items():
            p = bin_dir / name
            p.write_text('#!/bin/bash\n' + body + '\n')
            p.chmod(0o755)
        env = {**os.environ, 'PATH': str(bin_dir) + ':' + os.environ['PATH'], 'CALL_LOG': str(log)}
        result = subprocess.run(['bash', str(ROOT / 'scripts/deploy.sh')], input='\n', text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr + log.read_text())
        calls = log.read_text()
        self.assertIn(str(ROOT / 'src'), calls)
        self.assertIn(str(ROOT / 'scripts'), calls)
        self.assertIn('~/ipad-dashboard', calls)

if __name__ == '__main__':
    unittest.main()
