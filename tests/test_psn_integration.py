import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import psn_api_psnawp as psn

class PSNIntegrationTests(unittest.TestCase):
    def test_client_fetches_own_presence_and_returns_frontend_game_string(self):
        class Client:
            account_id = '123'
        class User:
            def get_presence(self):
                return {'basicPresence': {'primaryPlatformInfo': {'onlineStatus': 'online', 'platform': 'PS5'}, 'gameTitleInfoList': [{'titleName': 'Fixture Game'}]}}
        class API:
            def __init__(self, token):
                self.token = token
            def me(self): return Client()
            def user(self, **kw):
                assert kw == {'account_id': '123'}
                return User()
        result = psn.fetch_status('synthetic-token', api_factory=API)
        self.assertEqual(result, {'status': 'playing', 'game': 'Fixture Game'})

    def test_setup_verifies_before_create_and_preserves_existing(self):
        import tempfile
        from unittest.mock import patch
        base = Path(tempfile.mkdtemp(prefix='psn-setup-', dir='/opt/data/cache/scratch'))
        target = base / 'private' / 'psn.json'
        with patch.object(psn, 'fetch_status', side_effect=ValueError('secret provider error')):
            self.assertFalse(psn.configure('synthetic-token', target))
        self.assertFalse(target.exists())
        with patch.object(psn, 'fetch_status', return_value={'status': 'offline'}):
            self.assertTrue(psn.configure('synthetic-token', target))
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            original = target.read_bytes()
            self.assertFalse(psn.configure('different-token', target))
            self.assertEqual(target.read_bytes(), original)

    def test_cache_is_nonblocking_and_returns_sanitized_game(self):
        import time
        import backend
        from unittest.mock import patch
        backend.PSN_CACHE = backend.PSNStatusCache()
        def slow():
            time.sleep(.15)
            return {'status': 'playing', 'game': 'Fixture Game', 'token': 'secret'}
        with patch.object(backend, 'query_psn', side_effect=slow):
            start = time.monotonic()
            self.assertEqual(backend.PSN_CACHE.get(), {'status': 'unknown'})
            self.assertLess(time.monotonic() - start, .1)
            time.sleep(.25)
            self.assertEqual(backend.PSN_CACHE.get(), {'status': 'playing', 'game': 'Fixture Game'})

    def test_static_private_files_denied_for_get_and_head(self):
        import functools, http.server, threading, urllib.request, urllib.error
        import tempfile
        import backend
        base = Path(tempfile.mkdtemp(prefix='psn-http-', dir='/opt/data/cache/scratch'))
        (base / 'index.html').write_text('public')
        (base / 'secret.json').write_text('secret')
        (base / 'photos').mkdir()
        (base / 'photos' / 'ok.jpg').write_bytes(b'image')
        (base / 'photos' / 'escape.jpg').symlink_to(base / 'secret.json')
        handler = functools.partial(backend.DashboardHandler, directory=str(base))
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            url = 'http://127.0.0.1:%s' % server.server_port
            for path in ['/secret.json', '/photos/escape.jpg', '/photos/README.txt', '/photos/', '/backend.py']:
                for method in ('GET', 'HEAD'):
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        urllib.request.urlopen(urllib.request.Request(url + path, method=method))
                    self.assertEqual(caught.exception.code, 404)
                    caught.exception.close()
            for method in ('GET', 'HEAD'):
                with urllib.request.urlopen(urllib.request.Request(url + '/photos/ok.jpg', method=method)) as r:
                    self.assertEqual(r.status, 200)
        finally:
            server.shutdown(); server.server_close(); thread.join()

    def test_playing_status_precedes_lan(self):
        import backend
        from unittest.mock import patch
        class Stub:
            def send_json(self, value, status=200): self.value = value
        stub = Stub()
        config = {'ps5': {'enabled': True, 'use_psnawp': True}}
        with patch.object(backend, 'load_config', return_value=config), \
             patch.object(backend.PSN_CACHE, 'get', return_value={'status': 'playing', 'game': 'Fixture Game'}):
            backend.DashboardHandler.handle_ps5_status(stub)
        self.assertEqual(stub.value, {'status': 'playing', 'game': 'Fixture Game'})

    def test_setup_shell_uses_service_interpreter_and_never_passes_token(self):
        import subprocess
        from unittest.mock import patch
        shell = (ROOT / 'scripts' / 'setup_psn.sh').read_text()
        self.assertIn('/usr/bin/python3', shell)
        self.assertIn('psn_api_psnawp.py', shell)
        self.assertNotIn('NPSSO_TOKEN', shell)
        result = subprocess.run(['/usr/bin/python3', str(ROOT / 'src/psn_api_psnawp.py'), 'synthetic-secret'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('synthetic-secret', result.stdout + result.stderr)

    def test_isolated_dependencies_used_only_by_worker(self):
        import subprocess, tempfile, os
        base = Path(tempfile.mkdtemp(prefix='psn-isolated-', dir='/opt/data/cache/scratch'))
        package = base / '.local/share/ipad-dashboard/psn-deps/psnawp_api'
        package.mkdir(parents=True)
        (package / '__init__.py').write_text('''class PSNAWP:
 def __init__(self, token): pass
 def me(self): return type("Client", (), {"account_id": "42"})()
 def user(self, **kwargs): return type("User", (), {"get_presence": lambda self: {"basicPresence": {"primaryPlatformInfo": {"onlineStatus": "online", "platform": "PS5"}, "gameTitleInfoList": [{"titleName": "Isolated game"}]}}})()
''')
        p = subprocess.run(['/usr/bin/python3', str(ROOT / 'src/psn_api_psnawp.py'), '--worker'], input='synthetic-token', text=True, capture_output=True, env={**os.environ, 'HOME': str(base)})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('Isolated game', p.stdout)

    def test_presence_states_and_malformed_responses(self):
        class Client: account_id = '42'
        class API:
            payload = {}
            def __init__(self, token): pass
            def me(self): return Client()
            def user(self, **kwargs):
                return type('User', (), {'get_presence': lambda s: API.payload})()
        for state, expected in [('offline', 'offline'), ('hidden', 'unknown'), ('online', 'online')]:
            API.payload = {'basicPresence': {'primaryPlatformInfo': {'onlineStatus': state, 'platform': 'PS5'}}}
            self.assertEqual(psn.fetch_status('synthetic-token', API)['status'], expected)
        for other_platform in ('MOBILE_APP', 'PS4', None):
            for state in ('online', 'offline'):
                API.payload = {'basicPresence': {'primaryPlatformInfo': {'onlineStatus': state, 'platform': other_platform}}}
                self.assertEqual(psn.fetch_status('synthetic-token', API)['status'], 'unknown')
        for payload in ({}, {'basicPresence': {}}, {'basicPresence': {'primaryPlatformInfo': {'onlineStatus': 'online', 'platform': 'PS5'}, 'gameTitleInfoList': 'bad'}}):
            API.payload = payload
            with self.assertRaises(ValueError): psn.fetch_status('synthetic-token', API)

    def test_worker_timeout_and_missing_dependency_fall_back(self):
        import backend, subprocess
        from unittest.mock import patch
        import tempfile, json, os
        base = Path(tempfile.mkdtemp(prefix='psn-query-', dir='/opt/data/cache/scratch'))
        credential = base / 'psn.json'
        credential.write_text(json.dumps({'npsso_token': 'synthetic-secret'})); credential.chmod(0o600)
        with patch.object(psn, 'credential_path', return_value=str(credential)), patch.object(backend.subprocess, 'run', side_effect=subprocess.TimeoutExpired('worker', 30)) as run:
            self.assertEqual(backend.query_psn(), {'status': 'unknown'})
            self.assertEqual(run.call_args.kwargs['timeout'], 30)
            self.assertNotIn('synthetic-secret', str(run.call_args.args[0]))
        with patch.object(psn, 'credential_path', return_value=str(credential)), patch.object(backend.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, '', 'synthetic-secret')):
            self.assertEqual(backend.query_psn(), {'status': 'unknown'})

    def test_real_psnawp_client_with_synthetic_transport(self):
        try:
            from psnawp_api import PSNAWP
        except ImportError:
            self.skipTest('PSNAWP not installed in this interpreter')
        urls = []
        class Response:
            def __init__(self, data): self.data = data
            def json(self): return self.data
        def fake_get(**kwargs):
            urls.append(kwargs['url'])
            if 'basicPresences' in kwargs['url']:
                return Response({'basicPresence': {'primaryPlatformInfo': {'onlineStatus': 'online', 'platform': 'PS5'}, 'gameTitleInfoList': [{'titleName': 'Real client fixture'}]}})
            if '/profiles/' in kwargs['url']:
                return Response({'onlineId': 'fixture-id'})
            return Response({'accountId': '42', 'onlineId': 'fixture-id'})
        def factory(token):
            api = PSNAWP(token)
            api.authenticator.get = fake_get
            return api
        self.assertEqual(psn.fetch_status('synthetic-token', factory), {'status': 'playing', 'game': 'Real client fixture'})
        self.assertEqual(len(urls), 3)
        self.assertIn('/42/', urls[2])

    def test_credential_path_inside_served_root_is_rejected(self):
        import tempfile
        from unittest.mock import patch
        base = Path(tempfile.mkdtemp(prefix='psn-served-root-', dir='/opt/data/cache/scratch'))
        served = base / 'src'; served.mkdir(mode=0o700)
        target = served / 'psn.json'
        with patch.object(psn, '__file__', str(served / 'psn_api_psnawp.py')), patch.object(psn, 'fetch_status', return_value={'status': 'offline'}):
            self.assertFalse(psn.configure('synthetic-token', target))
        self.assertFalse(target.exists())

    def test_isolated_worker_with_real_psnawp_synthetic_transport(self):
        import tempfile, shutil, subprocess, os
        installed = os.environ.get('PSNAWP_INSTALLED_SITE')
        if not installed:
            self.skipTest('PSNAWP_INSTALLED_SITE not supplied')
        site = Path(installed)
        base = Path(tempfile.mkdtemp(prefix='psn-real-worker-', dir='/opt/data/cache/scratch'))
        dep = base / '.local/share/ipad-dashboard/psn-deps'; dep.mkdir(parents=True)
        for entry in site.iterdir():
            (dep / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
        source = ROOT / 'src/psn_api_psnawp.py'
        runner = base / 'probe.py'
        runner.write_text('''import os, sys
sys.path.insert(0, os.environ['MODULE_DIR'])
import psn_api_psnawp as psn
from psnawp_api.core.authenticator import Authenticator
from psnawp_api.core.request_builder import SQLiteBucket
original_init = SQLiteBucket.init_from_file
paths = []
def inspected(*args, **kwargs):
 paths.append(kwargs.get('db_path'))
 bucket = original_init(*args, **kwargs)
 assert bucket.conn.execute('pragma database_list').fetchone()[2] == ''
 return bucket
SQLiteBucket.init_from_file = inspected
class Response:
 def __init__(self, data): self.data = data
 def json(self): return self.data
def fake(self, **kwargs):
 if 'basicPresences' in kwargs['url']: return Response({'basicPresence': {'primaryPlatformInfo': {'onlineStatus': 'online', 'platform': 'PS5'}, 'gameTitleInfoList': [{'titleName': 'Worker fixture'}]}})
 return Response({'accountId':'42','onlineId':'fixture'})
Authenticator.get = fake
for i in range(8):
 assert psn.fetch_status('synthetic-token') == {'status':'playing','game':'Worker fixture'}
assert paths == [':memory:'] * 8
print('isolated real PSNAWP fixture passed')
''')
        env = {**os.environ, 'HOME': str(base), 'PYTHONPATH': str(dep), 'MODULE_DIR': str(source.parent)}
        result = subprocess.run([sys.executable, str(runner)], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('isolated real PSNAWP fixture passed', result.stdout)
        self.assertNotIn('synthetic-token', result.stdout + result.stderr)

    def test_http_remains_responsive_while_psn_worker_is_slow(self):
        import backend, tempfile, json, os, time, functools, http.server, threading, urllib.request
        from unittest.mock import patch
        base = Path(tempfile.mkdtemp(prefix='psn-http-worker-', dir='/opt/data/cache/scratch'))
        (base / 'index.html').write_text('public')
        cfg = base / 'config.json'; cfg.write_text(json.dumps({'ps5': {'enabled': True, 'use_psnawp': True}}))
        os.mkdir(base / 'photos')
        old = backend.CONFIG_PATH; cache = backend.PSN_CACHE
        backend.CONFIG_PATH = str(cfg); backend.PSN_CACHE = backend.PSNStatusCache()
        started = threading.Event(); release = threading.Event()
        def delayed():
            started.set(); release.wait(2)
            return {'status': 'playing', 'game': 'Fixture game'}
        server = http.server.HTTPServer(('127.0.0.1', 0), functools.partial(backend.DashboardHandler, directory=str(base)))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        url = 'http://127.0.0.1:%d' % server.server_port
        try:
            with patch.object(backend, 'query_psn', side_effect=delayed):
                with urllib.request.urlopen(url + '/api/ps5-status', timeout=1) as r: self.assertEqual(json.load(r)['status'], 'unknown')
                self.assertTrue(started.wait(1))
                with urllib.request.urlopen(url + '/api/version', timeout=1) as r: self.assertEqual(json.load(r)['version'], '2.2.7')
                release.set()
                for i in range(100):
                    if backend.PSN_CACHE.get()['status'] == 'playing': break
                    time.sleep(.01)
                with urllib.request.urlopen(url + '/api/ps5-status', timeout=1) as r: self.assertEqual(json.load(r), {'status':'playing','game':'Fixture game'})
        finally:
            release.set(); server.shutdown(); server.server_close(); thread.join(); backend.CONFIG_PATH = old; backend.PSN_CACHE = cache

    def test_dependency_dir_excludes_system_site_packages(self):
        import subprocess, tempfile, os
        base = Path(tempfile.mkdtemp(prefix='psn-dep-isolation-', dir='/opt/data/cache/scratch'))
        dep = base / '.local/share/ipad-dashboard/psn-deps'
        package = dep / 'psnawp_api'; package.mkdir(parents=True)
        (package / '__init__.py').write_text('''import sys
class PSNAWP:
 def __init__(self, token): pass
 def me(self): return type("Client", (), {"account_id": "42"})()
 def user(self, **kw): return type("User", (), {"get_presence": lambda self: {"basicPresence": {"primaryPlatformInfo": {"onlineStatus":"online", "platform":"PS5"}, "gameTitleInfoList": [{"titleName": "EXPOSED" if any("site-packages" in p or "dist-packages" in p for p in sys.path) else "isolated"}]}}})()
''')
        env = {**os.environ, 'HOME': str(base), 'PYTHONPATH': '/opt/data/cache/scratch/unwanted/site-packages'}
        p = subprocess.run(['/usr/bin/python3', str(ROOT / 'src/psn_api_psnawp.py'), '--worker'], input='synthetic-token', text=True, capture_output=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('isolated', p.stdout)

    def test_setup_refuses_masking_failure(self):
        from unittest.mock import patch
        import io, getpass, warnings
        def unmasked():
            warnings.warn('cannot hide input', getpass.GetPassWarning)
            return 'synthetic-secret'
        with patch.object(psn.sys, 'argv', ['psn_api_psnawp.py']), patch.object(psn.sys.stdin, 'isatty', return_value=True), patch.object(psn, 'credential_path', return_value='/nonexistent/psn.json'), patch('getpass.getpass', side_effect=lambda *a: unmasked()), patch.object(psn, 'configure', return_value=True), patch('sys.stderr', new=io.StringIO()):
            self.assertNotEqual(psn.main(), 0)
