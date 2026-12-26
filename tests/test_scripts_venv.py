import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class DependenciesVenvTests(unittest.TestCase):
    def test_failed_venv_creation_is_not_reported_as_success(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-deps-venv-test-', dir=SCRATCH))
        bins = base / 'bin'
        bins.mkdir()
        for name, body in {'sudo': 'exit 0', 'pip': 'exit 1', 'pip3': 'exit 1', 'python3': 'exit 77'}.items():
            p = bins / name
            p.write_text('#!/bin/bash\n' + body + '\n')
            p.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'HOME': str(base)}
        result = subprocess.run(['bash', str(ROOT / 'scripts/install_dependencies.sh')], text=True, capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('Installation complete!', result.stdout)

if __name__ == '__main__':
    unittest.main()
