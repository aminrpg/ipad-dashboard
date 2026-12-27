import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('TMPDIR', '/opt/data/cache/scratch'))


def fixture(prefix):
    return Path(tempfile.mkdtemp(prefix=prefix, dir=SCRATCH))


def fake(directory, name, body):
    p = directory / name
    p.write_text('#!/bin/bash\n' + body + '\n')
    p.chmod(0o755)


class RiskControlTests(unittest.TestCase):
    def test_stop_only_signals_managed_backend_in_own_project(self):
        base = fixture('dashboard-stop-controlled-')
        projects = [base / 'one', base / 'other']
        for project in projects:
            (project / 'scripts').mkdir(parents=True)
            (project / 'src').mkdir()
            for name in ('start.sh', 'stop.sh'):
                shutil.copy2(ROOT / 'scripts' / name, project / 'scripts' / name)
            (project / 'src/backend.py').write_text('import time\nwhile True: time.sleep(0.1)\n')
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'hostname', 'echo 127.0.0.1')
        os.symlink(sys.executable, bins / 'python3')
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH']}
        env.pop('IPAD_DASHBOARD_PROJECT', None)
        one = subprocess.Popen(['bash', str(projects[0] / 'scripts/start.sh')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        other = subprocess.Popen(['bash', str(projects[1] / 'scripts/start.sh')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        unrelated = subprocess.Popen([str(bins / 'python3'), 'backend.py'], cwd=projects[0] / 'src', env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.5)
            self.assertIsNone(one.poll())
            self.assertIsNone(other.poll())
            self.assertIsNone(unrelated.poll())
            result = subprocess.run(['bash', str(projects[0] / 'scripts/stop.sh')], env=env, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            one.wait(timeout=3)
            self.assertIsNone(other.poll(), 'different project was stopped')
            self.assertIsNone(unrelated.poll(), 'unmanaged backend was stopped')
        finally:
            for p in (one, other, unrelated):
                if p.poll() is None:
                    p.terminate()
                p.wait(timeout=3)

    def test_disable_requires_explicit_opt_in_and_retains_unit(self):
        base = fixture('dashboard-disable-control-')
        service = base / 'ipad-dashboard.service'
        service.write_text('unit remains unchanged')
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'systemctl', 'printf "systemctl %s\\n" "$*" >> "$CALL_LOG"; exit 0')
        fake(bins, 'rm', 'printf "DANGER rm %s\\n" "$*" >> "$CALL_LOG"; exit 99')
        script = base / 'uninstall.sh'
        source = (ROOT / 'scripts/uninstall_service.sh').read_text().replace('/etc/systemd/system/ipad-dashboard.service', str(service)).replace('[ "$EUID" -ne 0 ]', '[ 0 -ne 0 ]')
        source = source.replace('/etc/systemd/system/ipad-dashboard.service.d', str(base / 'ipad-dashboard.service.d'))
        script.write_text(source)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(script)], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(not (base / 'calls').exists() or not (base / 'calls').read_text(), 'no-opt-in invoked a command')
        self.assertEqual(service.read_text(), 'unit remains unchanged')
        result = subprocess.run(['bash', str(script), '--disable'], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(service.read_text(), 'unit remains unchanged')
        self.assertIn('remov', result.stdout.lower())
        self.assertEqual((base / 'calls').read_text().splitlines(), ['systemctl daemon-reload', 'systemctl stop ipad-dashboard.service'])
        dropin = base / 'ipad-dashboard.service.d/90-ipad-dashboard-disabled.conf'
        self.assertIn('ConditionPathExists=!/', dropin.read_text())
        second = subprocess.run(['bash', str(script), '--disable'], env=env, capture_output=True, text=True)
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual((base / 'calls').read_text().splitlines(), ['systemctl daemon-reload', 'systemctl stop ipad-dashboard.service'])
        self.assertIn('ConditionPathExists=!/', dropin.read_text())

    def test_disable_failure_propagates_and_preserves_files(self):
        base = fixture('dashboard-disable-failure-')
        service = base / 'ipad-dashboard.service'
        service.write_text('existing unit')
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'systemctl', 'printf "%s\\n" "$*" >> "$CALL_LOG"; exit 42')
        fake(bins, 'rm', 'exit 98')
        script = base / 'uninstall.sh'
        source = (ROOT / 'scripts/uninstall_service.sh').read_text().replace('/etc/systemd/system/ipad-dashboard.service', str(service)).replace('[ "$EUID" -ne 0 ]', '[ 0 -ne 0 ]')
        script.write_text(source)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(script), '--disable'], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(service.read_text(), 'existing unit')
        self.assertEqual((base / 'calls').read_text().splitlines(), ['daemon-reload'])
        self.assertTrue((base / 'ipad-dashboard.service.d/90-ipad-dashboard-disabled.conf').exists())

    def test_qr_uses_service_interpreter_and_never_pip(self):
        base = fixture('dashboard-qr-control-')
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'python-service', 'printf "python %s\\n" "$*" >> "$CALL_LOG"; [ -f "$INSTALLED" ]')
        fake(bins, 'sudo', 'printf "sudo %s\\n" "$*" >> "$CALL_LOG"; case "$*" in *install*) touch "$INSTALLED";; esac')
        fake(bins, 'apt-get', 'exit 81')
        fake(bins, 'pip3', 'printf "DANGER pip\\n" >> "$CALL_LOG"; exit 90')
        script = base / 'qrcode.sh'
        source = (ROOT / 'scripts/install_qrcode.sh').read_text().replace('/usr/bin/python3', str(bins / 'python-service')).replace('[ "$EUID" -eq 0 ]', '[ 1 -eq 0 ]')
        script.write_text(source)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls'), 'INSTALLED': str(base / 'installed')}
        result = subprocess.run(['bash', str(script)], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = (base / 'calls').read_text()
        self.assertIn('sudo apt-get install -y python3-qrcode python3-pil', calls)
        self.assertIn('qrcode.image.svg', calls)
        self.assertNotIn('DANGER', calls)

    def test_qr_apt_failure_returns_error_without_pip(self):
        base = fixture('dashboard-qr-failure-')
        bins = base / 'bin'
        bins.mkdir()
        fake(bins, 'python-service', 'exit 1')
        fake(bins, 'sudo', 'printf "%s\\n" "$*" >> "$CALL_LOG"; exit 42')
        fake(bins, 'apt-get', 'exit 90')
        fake(bins, 'pip3', 'exit 90')
        script = base / 'qrcode.sh'
        source = (ROOT / 'scripts/install_qrcode.sh').read_text().replace('/usr/bin/python3', str(bins / 'python-service')).replace('[ "$EUID" -eq 0 ]', '[ 1 -eq 0 ]')
        script.write_text(source)
        env = {**os.environ, 'PATH': str(bins) + ':' + os.environ['PATH'], 'CALL_LOG': str(base / 'calls')}
        result = subprocess.run(['bash', str(script)], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((base / 'calls').read_text().splitlines(), ['apt-get update'])
        self.assertIn('fallback', result.stderr)

    def test_psn_success_does_not_recommend_replacing_active_backend(self):
        base = fixture('dashboard-psn-success-')
        fake(base, 'python3', 'exit 0')
        fake(base, 'pip3', 'exit 80')
        env = {**os.environ, 'PATH': str(base) + ':' + os.environ['PATH']}
        result = subprocess.run(['bash', str(ROOT / 'scripts/setup_psn.sh')], input='fake-token\n', cwd=base, env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('cp backend_with_psn.py backend.py', result.stdout)
        self.assertNotIn('fake-token', result.stdout + result.stderr)

if __name__ == '__main__':
    unittest.main()
