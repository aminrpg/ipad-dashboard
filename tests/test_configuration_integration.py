"""Real backend + browser configuration integration, with external APIs simulated offline.

Run: CHROMIUM_PATH=/path/to/chrome python tests/test_configuration_integration.py
Scratch fixtures are retained; no project/user config or photos are changed.
"""
import base64
import http.client
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import backend


class RealBackendBrowser(unittest.TestCase):
    def test_configuration_through_real_backend(self):
        work = Path(tempfile.mkdtemp(prefix='dashboard-config-integration-', dir=os.environ.get('TMPDIR', '/opt/data/cache/scratch')))
        src = work / 'src'
        src.mkdir()
        for name in ('index.html', 'dashboard-layout.css'):
            shutil.copy2(ROOT / 'src' / name, src / name)
        (src / 'photos').mkdir()
        image = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/aZkAAAAASUVORK5CYII=')
        (src / 'photos' / 'one.png').write_bytes(image)
        (src / 'photos' / 'two.png').write_bytes(image)
        config_path = work / 'config.json'
        (src / 'ps5_config.json').write_text('{"ps5_ip":"192.0.2.1"}')
        seen = []
        def external(url, timeout):
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)
            seen.append((parsed.netloc, params))
            if parsed.netloc == 'geocoding-api.open-meteo.com':
                data = {'results': [{'name': 'Paris', 'country': 'France', 'latitude': 48.85, 'longitude': 2.35}]}
            elif parsed.netloc == 'ip-api.com':
                data = {'status': 'success', 'lat': 41, 'lon': 29, 'city': 'Istanbul'}
            elif parsed.netloc == 'api.open-meteo.com':
                imperial = params.get('temperature_unit') == ['fahrenheit']
                data = {'current': {'weather_code': 0, 'temperature_2m': 77 if imperial else 25,
                                    'apparent_temperature': 80 if imperial else 26.7,
                                    'relative_humidity_2m': 50, 'pressure_msl': 1012,
                                    'wind_speed_10m': 10 if imperial else 16.1, 'wind_direction_10m': 5},
                        'daily': {'sunrise': ['2026-12-26T06:30'], 'sunset': ['2026-12-26T17:30'],
                                  'uv_index_max': [3], 'precipitation_probability_max': [0]}}
            elif parsed.netloc == 'air-quality-api.open-meteo.com':
                data = {'current': {'us_aqi': 72, 'pm2_5': 12.3, 'pm10': 20.1}}
            else:
                raise AssertionError('Unexpected external request: ' + url)
            return io.BytesIO(json.dumps(data).encode())
        class Ping:
            returncode = 0
        original_run = backend.subprocess.run
        def run(args, *a, **kw):
            if isinstance(args, list) and args and args[0] == 'ping':
                return Ping()
            return original_run(args, *a, **kw)
        class Handler(backend.DashboardHandler):
            def log_message(self, *args): pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        previous_cwd = os.getcwd()
        os.chdir(src)
        try:
            with patch.object(backend, 'CONFIG_PATH', str(config_path)), patch.object(backend, '__file__', str(src / 'backend.py')), patch('urllib.request.urlopen', side_effect=external), patch.object(backend.subprocess, 'run', side_effect=run):
                thread.start()
                url = 'http://127.0.0.1:%d' % server.server_port
                def get(path):
                    c = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    c.request('GET', path)
                    r = c.getresponse()
                    result = json.loads(r.read())
                    c.close()
                    return result
                def write(data):
                    config_path.write_text(json.dumps(data), encoding='utf-8')
                # Missing config is a real 200 with safe defaults, not a fake 404.
                self.assertEqual(get('/api/config'), backend.DEFAULTS)
                config_path.write_text('{invalid', encoding='utf-8')
                self.assertEqual(get('/api/config'), backend.DEFAULTS)
                write({'city': [], 'theme': 'invalid', 'language': False, 'display': {'photo_interval': -1}})
                self.assertEqual(get('/api/config'), backend.DEFAULTS)
                cfg = {'city':'Paris', 'country':'France', 'language':'en', 'theme':'auto',
                       'weather': {'api':'open-meteo', 'units':'imperial', 'auto_location':False},
                       'display': {'show_aqi':False, 'show_sun_position':False, 'show_detailed_weather':False,
                                   'photo_interval':1, 'update_interval':1},
                       'raspberry_pi': {'enabled':True, 'monitor_cpu':False, 'monitor_memory':True, 'monitor_temperature':False},
                       'ps5': {'enabled':False, 'use_psnawp':True}}
                write(cfg)
                self.assertEqual(get('/api/config'), cfg)
                self.assertEqual(get('/api/ps5-status'), {'status':'disabled'})
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
                    # Missing and malformed on-disk configurations use actual server defaults.
                    for contents in (None, '{broken'):
                        if contents is None:
                            config_path.rename(work / 'saved-config.json')
                        else:
                            config_path.write_text(contents, encoding='utf-8')
                        ctx = browser.new_context(viewport={'width':1024,'height':768}, color_scheme='dark')
                        page = ctx.new_page()
                        page.goto(url + '/')
                        page.wait_for_function("document.querySelector('#tempWidget').textContent.indexOf('25°C') >= 0")
                        self.assertEqual(page.locator('html').get_attribute('lang'), 'fa')
                        self.assertEqual(page.locator('html').get_attribute('data-theme'), 'dark')
                        self.assertTrue(page.locator('#aqiWidget').is_visible())
                        ctx.close()
                    write(cfg)
                    for viewport in ({'width':1024,'height':768}, {'width':768,'height':1024}):
                        ctx = browser.new_context(viewport=viewport, color_scheme='light')
                        page = ctx.new_page()
                        errors = []
                        page.on('pageerror', lambda e: errors.append(str(e)))
                        page.goto(url + '/')
                        page.wait_for_function("document.querySelector('#tempWidget').textContent.indexOf('77°F') >= 0")
                        page.wait_for_selector('.photo-slide.active img')
                        self.assertEqual(page.locator('html').get_attribute('lang'), 'en')
                        self.assertEqual(page.locator('html').get_attribute('data-theme'), 'light')
                        self.assertIn('Paris', page.locator('#tempWidget').inner_text())
                        self.assertIn('Clear sky', page.locator('#tempWidget').inner_text())
                        self.assertEqual(page.locator('html').get_attribute('dir'), 'ltr')
                        for selector in ('#aqiWidget', '#sunWidget', '#statsWidget'):
                            self.assertFalse(page.locator(selector).is_visible(), selector)
                        page.wait_for_function("document.querySelector('#piContent').textContent.indexOf('RAM') >= 0")
                        self.assertNotIn('CPU', page.locator('#piContent').inner_text())
                        self.assertNotIn('Temperature', page.locator('#piContent').inner_text())
                        page.wait_for_function("document.querySelector('#photoCounter').textContent === '2/2'", timeout=4000)
                        self.assertTrue(page.evaluate('document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth'))
                        self.assertFalse(errors, errors)
                        ctx.close()
                    # User choice persists over the configured theme and language.
                    ctx = browser.new_context(viewport={'width':1024,'height':768}, color_scheme='dark')
                    page = ctx.new_page()
                    page.goto(url + '/')
                    page.wait_for_function("document.querySelector('#tempWidget').textContent.indexOf('77°F') >= 0")
                    self.assertEqual(page.locator('html').get_attribute('data-theme'), 'dark')
                    page.locator('#themeToggle').click()
                    page.locator('#langToggle').click()
                    page.reload()
                    page.wait_for_function("document.querySelector('#tempWidget').textContent.indexOf('77°F') >= 0")
                    self.assertEqual(page.locator('html').get_attribute('data-theme'), 'light')
                    self.assertEqual(page.locator('html').get_attribute('lang'), 'fa')
                    # Enable details so imperial wind and feels-like reach the rendered UI.
                    cfg['display']['show_detailed_weather'] = True
                    write(cfg)
                    page.wait_for_function("document.querySelector('#statsWidget').textContent.indexOf('10.0') >= 0", timeout=6000)
                    self.assertIn('mph', page.locator('#statsWidget').inner_text())
                    self.assertIn('80°F', page.locator('#statsWidget').inner_text())
                    # Change config on disk: next actual polling cycle updates UI and unit values.
                    cfg['weather'] = {'api':'open-meteo','units':'metric','auto_location':True}
                    cfg['display'].update(show_aqi=True, show_sun_position=True, show_detailed_weather=True)
                    cfg['raspberry_pi']['enabled'] = False
                    cfg['ps5']['enabled'] = True
                    write(cfg)
                    page.wait_for_function("document.querySelector('#tempWidget').textContent.indexOf('25°C') >= 0", timeout=6000)
                    self.assertIn('Istanbul', page.locator('#tempWidget').inner_text())
                    self.assertEqual(get('/api/pi-status'), {'status':'disabled'})
                    self.assertEqual(get('/api/ps5-status')['status'], 'online')
                    self.assertFalse(page.locator('#piSlide').is_visible())
                    for selector in ('#aqiWidget', '#sunWidget', '#statsWidget'):
                        self.assertTrue(page.locator(selector).is_visible(), selector)
                    self.assertIn('16.1', page.locator('#statsWidget').inner_text())
                    page.wait_for_function("document.querySelector('#ps5Content').textContent.indexOf('آنلاین') >= 0")
                    self.assertNotIn('playing', get('/api/ps5-status')['status'])
                    self.assertFalse(errors, errors)
                    ctx.close()
                    browser.close()
                self.assertTrue(any(host == 'api.open-meteo.com' and p.get('temperature_unit') == ['fahrenheit'] and p.get('wind_speed_unit') == ['mph'] for host, p in seen))
                self.assertTrue(any(host == 'ip-api.com' for host, p in seen))
                print('Retained integration fixtures:', work)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
            os.chdir(previous_cwd)


if __name__ == '__main__':
    unittest.main(verbosity=2)
