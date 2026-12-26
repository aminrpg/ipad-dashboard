"""Offline tests for the release workflow's version and event gate."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / '.github/workflows/release_validate.py'


class ReleaseWorkflowBrowserTests(unittest.TestCase):
    def test_browser_dependencies_and_all_browser_suites_run_before_build(self):
        workflow = (ROOT / '.github/workflows/auto-release.yml').read_text()
        required = (
            'uses: actions/setup-python@v5',
            "python-version: '3.12'",
            'python3 -m pip install playwright==1.66.1',
            'python3 -m playwright install --with-deps chromium',
            "python3 -m unittest discover -s tests -p 'test_*.py' -v",
            'python3 tests/dashboard_browser.py',
            'python3 tests/test_configuration_ui_browser.py',
            '- name: Build artifact from tested commit',
        )
        positions = [workflow.find(command) for command in required]
        for command, position in zip(required, positions):
            self.assertGreaterEqual(position, 0, command)
        self.assertEqual(positions, sorted(positions))
        self.assertIn('DASHBOARD_SCREENSHOTS: ${{ runner.temp }}', workflow)


class ReleaseValidationTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp(prefix='workflow-validation-', dir=os.environ.get('TMPDIR')))
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.commit_version('1.2.3\n')
        self.base = self.git('rev-parse', 'HEAD').strip()

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, text=True)

    def commit_version(self, version):
        (self.repo / 'VERSION').write_text(version)
        self.git('add', 'VERSION')
        self.git('commit', '-qm', 'test', '--allow-empty')
        return self.git('rev-parse', 'HEAD').strip()

    def run_gate(self, event, base=None, sha=None):
        env = {**os.environ, 'GITHUB_EVENT_NAME': event, 'GITHUB_SHA': sha or self.git('rev-parse', 'HEAD').strip(),
               'BASE_SHA': self.base if base is None else base, 'GITHUB_OUTPUT': str(self.repo / 'out')}
        return subprocess.run(['python3', str(CHECK)], cwd=self.repo, env=env, text=True, capture_output=True)

    def test_push_requires_strict_increase(self):
        self.commit_version('1.2.3\n')
        self.assertNotEqual(self.run_gate('push').returncode, 0)
        self.commit_version('1.2.4\n')
        self.assertEqual(self.run_gate('push').returncode, 0)

    def test_malformed_version_and_event_are_rejected(self):
        for value in ('1.2.4\nevil=yes\n', '1.2.4-rc1\n', '01.2.4\n', ' 1.2.4\n'):
            self.commit_version(value)
            self.assertNotEqual(self.run_gate('workflow_dispatch').returncode, 0, value)
        self.commit_version('1.2.4\n')
        self.assertNotEqual(self.run_gate('schedule').returncode, 0)

    def test_rejects_checkout_mismatch_and_unrelated_base(self):
        self.commit_version('1.2.4\n')
        self.assertNotEqual(self.run_gate('push', sha=self.base).returncode, 0)
        self.assertNotEqual(self.run_gate('push', base='0' * 40).returncode, 0)

    def test_dispatch_accepts_valid_committed_version_for_recovery(self):
        result = self.run_gate('workflow_dispatch')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('tag=v1.2.3\n', (self.repo / 'out').read_text())

    def test_version_must_match_committed_tree(self):
        (self.repo / 'VERSION').write_text('1.2.4\n')
        self.assertNotEqual(self.run_gate('workflow_dispatch').returncode, 0)


if __name__ == '__main__':
    unittest.main()
