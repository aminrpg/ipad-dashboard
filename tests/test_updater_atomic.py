#!/usr/bin/env python3
"""Exercise real updater with filesystem write faults and retained fixtures."""
import http.server
import os
from pathlib import Path
import threading
import unittest

import tests.test_updater as support


class AtomicUpdaterTests(unittest.TestCase):
    setUp = support.UpdaterTests.setUp
    release = support.UpdaterTests.release
    run_update = support.UpdaterTests.run_update

    @classmethod
    def setUpClass(cls):
        cls.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), support.Handler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = 'http://127.0.0.1:%d' % cls.http.server_port
        print('Retained fault fixtures:', support.RUN, flush=True)

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown(); cls.http.server_close(); cls.thread.join()

    def fault_environment(self, target, operation='write'):
        fault = self.home / 'fault'; fault.mkdir()
        (fault / 'sitecustomize.py').write_text('''
import os, ctypes
_original = os.write
_fired = False
_original_cdll = ctypes.CDLL
class Wrapped:
    def __init__(self, function):
        self.function = function
    def __call__(self, parent, src, parent2, dst, flags):
        global _fired
        name = os.fsdecode(dst)
        if not _fired and os.environ['FAULT_OPERATION'].startswith('exchange-') and name == os.environ['RACE_BASENAME']:
            _fired = True
            target = os.environ['RACE_TARGET']
            os.rename(target, target + '.race-saved')
            if os.environ['FAULT_OPERATION'] == 'exchange-symlink': os.symlink(os.environ['RACE_EXTERNAL'], target)
            else: os.link(os.environ['RACE_EXTERNAL'], target)
        return self.function(parent, src, parent2, dst, flags)
def library(*args, **kwargs):
    lib = _original_cdll(*args, **kwargs)
    lib.renameat2 = Wrapped(lib.renameat2)
    return lib
ctypes.CDLL = library
def write(fd, data):
    global _fired
    try: path = os.readlink('/proc/self/fd/%d' % fd)
    except OSError: path = ''
    if not _fired and not os.environ['FAULT_OPERATION'].startswith('exchange-') and os.environ['FAULT_TARGET'] in path:
        _fired = True
        if os.environ['FAULT_OPERATION'] == 'write':
            _original(fd, data[:max(1, len(data)//2)])
            raise OSError('injected partial write failure')
        target = os.environ['RACE_TARGET']
        os.rename(target, target + '.race-saved')
        if os.environ['FAULT_OPERATION'] == 'symlink':
            os.symlink(os.environ['RACE_EXTERNAL'], target)
        else:
            os.link(os.environ['RACE_EXTERNAL'], target)
    return _original(fd, data)
os.write = write
''')
        return {**self.env, 'PYTHONPATH': str(fault), 'FAULT_TARGET': '.ipad-dashboard-stage-' + target + '-', 'FAULT_OPERATION': operation}

    def prepare_upgrade(self):
        self.release(); first = self.run_update()
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.install / 'src/photos').mkdir()
        (self.install / 'src/photos/.private.jpg').write_bytes(b'private')
        (self.install / 'config.json').write_bytes(b'config')
        old_state = (self.install / '.ipad-dashboard-update-state.json').read_bytes()
        self.release(files={'src/index.html': b'complete new dashboard', 'src/backend.py': b'complete new backend', 'scripts/start.sh': b'#!/bin/bash\n', 'update.sh': b'#!/bin/bash\n'})
        return old_state

    def assert_private_and_backup(self, proc):
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('partial', proc.stderr.lower())
        self.assertIn('backup', proc.stderr.lower())
        self.assertIn('restart', proc.stderr.lower())
        self.assertEqual((self.install / 'src/photos/.private.jpg').read_bytes(), b'private')
        self.assertEqual((self.install / 'config.json').read_bytes(), b'config')
        backups = list(self.home.glob('ipad-dashboard-update-*/backup/src/index.html'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), b'new dashboard')
        self.assertTrue(list(self.home.glob('ipad-dashboard-update-*/backup/.ipad-dashboard-update-state.json')))

    def test_partial_destination_write_keeps_old_file(self):
        old_state = self.prepare_upgrade()
        proc = self.run_update(env=self.fault_environment('index.html'))
        self.assert_private_and_backup(proc)
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'new dashboard')
        self.assertEqual((self.install / '.ipad-dashboard-update-state.json').read_bytes(), old_state)
        self.assertIn((self.install / 'src/backend.py').read_bytes(), (b'new backend', b'complete new backend'))

    def test_partial_state_write_keeps_valid_old_state(self):
        old_state = self.prepare_upgrade()
        proc = self.run_update(env=self.fault_environment('.ipad-dashboard-update-state.json'))
        self.assert_private_and_backup(proc)
        self.assertEqual((self.install / '.ipad-dashboard-update-state.json').read_bytes(), old_state)
        self.assertEqual((self.install / 'src/index.html').read_bytes(), b'complete new dashboard')
        self.assertEqual((self.install / 'src/backend.py').read_bytes(), b'complete new backend')

    def test_raced_links_do_not_modify_external_data(self):
        for operation in ('symlink', 'hardlink', 'exchange-symlink', 'exchange-hardlink'):
            with self.subTest(operation=operation):
                if operation != 'symlink':
                    self.setUp()
                self.prepare_upgrade()
                target = self.install / 'src/index.html'
                external = self.home / 'external'; external.write_bytes(b'private external')
                env = self.fault_environment('index.html', operation)
                env.update(RACE_TARGET=str(target), RACE_EXTERNAL=str(external), RACE_BASENAME=target.name)
                proc = self.run_update(env=env)
                self.assert_private_and_backup(proc)
                self.assertEqual(external.read_bytes(), b'private external')
                self.assertEqual((self.install / 'src/index.html.race-saved').read_bytes(), b'new dashboard')
                if operation.endswith('symlink'):
                    self.assertTrue(target.is_symlink())
                    self.assertEqual(os.readlink(target), str(external))
                else:
                    self.assertEqual(target.stat().st_ino, external.stat().st_ino)

if __name__ == '__main__':
    unittest.main(verbosity=2)
