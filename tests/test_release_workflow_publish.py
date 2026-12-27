"""Exercise release publication with a fake API; no network calls."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / '.github/workflows/release_publish.py'


class FakeAPI:
    def __init__(self):
        self.calls = []
        self.tag = None
        self.release = None
        self.assets = []
        self.bad_digest = False
        self.main_sha = 'a' * 40

    def request(self, method, path, payload=None, content_type=None):
        self.calls.append((method, path))
        if method == 'GET' and path == '/git/ref/heads/main':
            return {'object': {'type': 'commit', 'sha': self.main_sha}}
        if method == 'GET' and path.startswith('/git/ref/tags/'):
            return self.tag
        if method == 'GET' and path.startswith('/releases/tags/'):
            return self.release
        if method == 'POST' and path == '/git/refs':
            self.tag = {'object': {'type': 'commit', 'sha': payload['sha']}}
            return self.tag
        if method == 'POST' and path == '/releases':
            self.release = {'id': 123, 'draft': True, 'tag_name': payload['tag_name']}
            return self.release
        if method == 'POST' and path.startswith('https://uploads.github.com/'):
            name = path.split('name=')[1]
            asset = {'name': name, 'state': 'uploaded', 'size': len(payload),
                     'digest': 'sha256:' + hashlib.sha256(payload).hexdigest()}
            if self.bad_digest:
                asset['digest'] = 'sha256:' + '0' * 64
            self.assets.append(asset)
            return asset
        if method == 'GET' and path == '/releases/123':
            return {**self.release, 'assets': self.assets}
        if method == 'PATCH' and path == '/releases/123':
            self.release = {**self.release, 'draft': payload['draft'], 'assets': self.assets}
            return self.release
        raise AssertionError((method, path))


class PublishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('publisher', MODULE)
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def setUp(self):
        self.api = FakeAPI()
        self.directory = Path(tempfile.mkdtemp(prefix='workflow-publish-'))
        (self.directory / 'ipad-dashboard.tar.gz').write_bytes(b'archive')
        digest = hashlib.sha256(b'archive').hexdigest()
        (self.directory / 'ipad-dashboard.tar.gz.sha256').write_text(digest + '  ipad-dashboard.tar.gz\n')
        for name, data in [('bootstrap.sh', b'bootstrap'), ('update.sh', b'updater')]:
            (self.directory / name).write_bytes(data)
            (self.directory / (name + '.sha256')).write_text(hashlib.sha256(data).hexdigest() + '  ' + name + '\n')

    def publish(self):
        return self.module.publish(self.api, 'owner/repo', 'v1.2.3', 'a' * 40, self.directory)

    def test_success_creates_only_new_release_and_verifies_assets(self):
        self.publish()
        self.assertFalse(self.api.release['draft'])
        self.assertEqual(len(self.api.assets), 6)
        self.assertTrue(all(method != 'DELETE' for method, _ in self.api.calls))

    def test_existing_release_or_tag_aborts_without_writes(self):
        for existing in ('tag', 'release'):
            with self.subTest(existing=existing):
                self.api = FakeAPI()
                setattr(self.api, existing, {'already': 'exists'})
                with self.assertRaises(ValueError):
                    self.publish()
                self.assertTrue(all(method == 'GET' for method, _ in self.api.calls))

    def test_stale_commit_never_writes(self):
        self.api.main_sha = 'b' * 40
        with self.assertRaises(ValueError):
            self.publish()
        self.assertTrue(all(method == 'GET' for method, _ in self.api.calls))

    def test_corrupt_uploaded_asset_never_publishes(self):
        self.api.bad_digest = True
        with self.assertRaises(ValueError):
            self.publish()
        self.assertTrue(self.api.release['draft'])
        self.assertFalse(any(method == 'PATCH' for method, _ in self.api.calls))


if __name__ == '__main__':
    unittest.main()
