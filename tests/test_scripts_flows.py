import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))

def fake(directory, name, body):
    p = directory / name
    p.write_text('#!/bin/bash\n' + body + '\n')
    p.chmod(0o755)

class FlowTests(unittest.TestCase):
    def test_service_install_runs_expected_commands_and_writes_backend_unit(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-service-success-', dir=SCRATCH))
        project = base / 'project'
        scripts = project / 'scripts'
        scripts.mkdir(parents=True)
        (project / 'src').mkdir()
        (project / 'src/backend.py').write_text('')
        service = base / 'unit'
        script = scripts / 'install_service.sh'
        source = (ROOT / 'scripts/install_service.sh').read_text()
        source = source.replace('/etc/systemd/system/ipad-dashboard.service', str(service)).replace('[ "$EUID" -ne 0 ]', '[ 0 -ne 0 ]')
        script.write_text(source)
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'systemctl', 'printf "%s\\n" "$*" >> "$CALL_LOG"')
        fake(bins, 'sleep', 'exit 0')
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(script)], text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f'ExecStart=/usr/bin/python3 {project}/src/backend.py', service.read_text())
        self.assertEqual((base / 'calls').read_text().splitlines(), ['daemon-reload', 'enable ipad-dashboard.service', 'start ipad-dashboard.service', 'status ipad-dashboard.service --no-pager'])

    def test_service_install_stops_on_systemctl_failure(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-service-failure-', dir=SCRATCH))
        (base / 'scripts').mkdir()
        (base / 'src').mkdir()
        (base / 'src/backend.py').write_text('')
        script = base / 'scripts/install_service.sh'
        script.write_text((ROOT / 'scripts/install_service.sh').read_text().replace('/etc/systemd/system/ipad-dashboard.service', str(base / 'unit')).replace('[ "$EUID" -ne 0 ]', '[ 0 -ne 0 ]'))
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'systemctl', 'exit 42')
        fake(bins, 'sleep', 'exit 0')
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH']}
        result = subprocess.run(['bash', str(script)], text=True, capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Installation complete!', result.stdout)

    def test_deploy_does_not_report_success_when_ssh_fails(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-deploy-failure-', dir=SCRATCH))
        fake(base, 'ssh', 'exit 42')
        fake(base, 'scp', 'exit 0')
        env = {**os.environ, 'PATH': str(base) + ':' + os.environ['PATH']}
        result = subprocess.run(['bash', str(ROOT / 'scripts/deploy.sh')], input='\n', text=True, capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Files copied successfully', result.stdout)

    def test_stop_without_managed_process_reports_systemd_guidance(self):
        base = Path(tempfile.mkdtemp(prefix='dashboard-stop-test-', dir=SCRATCH))
        (base / 'scripts').mkdir()
        (base / 'src').mkdir()
        import shutil
        shutil.copy2(ROOT / 'scripts/stop.sh', base / 'scripts/stop.sh')
        result = subprocess.run(['bash', str(base / 'scripts/stop.sh')], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('No project-managed manual server found', result.stdout)
        self.assertIn('systemctl stop ipad-dashboard.service', result.stdout)

if __name__ == '__main__':
    unittest.main()
