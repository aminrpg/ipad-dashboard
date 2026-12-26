import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

class ServiceTests(unittest.TestCase):
    def test_install_refuses_to_overwrite_existing_service(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-service-test-', dir=SCRATCH))
        project = base / 'project'
        scripts = project / 'scripts'
        scripts.mkdir(parents=True)
        (project / 'src').mkdir()
        (project / 'src/backend.py').write_text('')
        service = base / 'ipad-dashboard.service'
        service.write_text('existing unit')
        script = scripts / 'install_service.sh'
        source = (ROOT / 'scripts/install_service.sh').read_text()
        source = source.replace('/etc/systemd/system/ipad-dashboard.service', str(service)).replace('[ "$EUID" -ne 0 ]', '[ 0 -ne 0 ]')
        script.write_text(source)
        bins = base / 'bin'
        bins.mkdir()
        for cmd in ('systemctl', 'sleep'):
            p = bins / cmd
            p.write_text('#!/bin/bash\nexit 0\n')
            p.chmod(0o755)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH']}
        result = subprocess.run(['bash', str(script)], text=True, capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(service.read_text(), 'existing unit')

if __name__ == '__main__':
    unittest.main()
