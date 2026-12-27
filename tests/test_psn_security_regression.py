import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import psn_api_psnawp as psn
import backend

class PSNSecurityRegression(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix='psn-security-', dir='/opt/data/cache/scratch'))

    def test_symlinked_ancestor_rejected_for_setup_and_read(self):
        real = self.base / 'real'; real.mkdir(mode=0o700)
        link = self.base / 'link'; link.symlink_to(real, target_is_directory=True)
        nested = real / 'private'; nested.mkdir(mode=0o700)
        target = link / 'private' / 'psn.json'
        self.assertFalse(psn.configure('synthetic-token', target, validator=lambda _: {'status':'offline'}))
        self.assertFalse(target.exists())
        (nested / 'psn.json').write_text('{"npsso_token":"synthetic-token"}')
        (nested / 'psn.json').chmod(0o600)
        with patch.object(psn, 'credential_path', return_value=str(target)), patch.object(backend.subprocess, 'run') as worker:
            self.assertEqual(backend.query_psn(), {'status':'unknown'})
            worker.assert_not_called()

    def test_unsafe_parent_permissions_rejected_for_setup_and_read(self):
        private = self.base / 'private'; private.mkdir(mode=0o700)
        self.base.chmod(0o777)
        target = private / 'psn.json'
        self.assertFalse(psn.configure('synthetic-token', target, validator=lambda _: {'status':'offline'}))
        self.assertFalse(target.exists())
        target.write_text('{"npsso_token":"synthetic-token"}'); target.chmod(0o600)
        with patch.object(psn, 'credential_path', return_value=str(target)), patch.object(backend.subprocess, 'run') as worker:
            self.assertEqual(backend.query_psn(), {'status':'unknown'})
            worker.assert_not_called()

    def test_failed_publication_retains_complete_private_stage_and_retry(self):
        target = self.base / 'psn.json'
        valid = lambda _: {'status':'offline'}
        import contextlib, io
        output = io.StringIO()
        with contextlib.redirect_stderr(output), patch.object(psn.os, 'link', side_effect=OSError('synthetic-token')):
            self.assertFalse(psn.configure('synthetic-token', target, validator=valid))
        self.assertNotIn('synthetic-token', output.getvalue())
        self.assertFalse(target.exists())
        stages = list(self.base.glob('.psn.json.stage-*'))
        self.assertEqual(len(stages), 1)
        self.assertIn(str(stages[0]), output.getvalue())
        self.assertEqual(stages[0].stat().st_mode & 0o777, 0o600)
        self.assertIn('synthetic-token', stages[0].read_text())
        self.assertTrue(psn.configure('synthetic-token', target, validator=valid))
        original = target.read_bytes()
        self.assertFalse(psn.configure('other-token', target, validator=valid))
        self.assertEqual(target.read_bytes(), original)
        self.assertTrue(stages[0].exists())

    def test_builder_requires_each_psn_file(self):
        spec = importlib.util.spec_from_file_location('builder', ROOT / 'release_package.py')
        builder = importlib.util.module_from_spec(spec); spec.loader.exec_module(builder)
        for missing in ('src/psn_api_psnawp.py', 'scripts/setup_psn.sh'):
            with self.subTest(missing=missing):
                source = self.base / missing.replace('/', '-')
                source.mkdir()
                for name in builder.ALLOWED:
                    original = ROOT / name
                    if name != missing and original.is_file():
                        dst = source / name; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(original, dst)
                output = source / 'result.tar.gz'
                with self.assertRaisesRegex(ValueError, 'Missing required release file'):
                    builder.build(source, 'v2.2.7', output)
                self.assertFalse(output.exists())
