import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class DependenciesTests(unittest.TestCase):
    def test_apt_update_failure_is_reported(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-deps-test-', dir=SCRATCH))
        bin_dir = base / 'bin'
        bin_dir.mkdir()
        sudo = bin_dir / 'sudo'
        sudo.write_text('#!/bin/bash\ncase "$*" in *update*) exit 41;; *) exit 0;; esac\n')
        sudo.chmod(0o755)
        for name in ('pip', 'pip3'):
            pip = bin_dir / name
            pip.write_text('#!/bin/bash\nexit 43\n')
            pip.chmod(0o755)
        env = {**os.environ, 'PATH': str(bin_dir) + ':' + os.environ['PATH'], 'HOME': str(base)}
        result = subprocess.run(['bash', str(ROOT / 'scripts/install_dependencies.sh')], text=True, capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('Installation complete!', result.stdout)

if __name__ == '__main__':
    unittest.main()
