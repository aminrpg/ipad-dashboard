import io
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import HTTPServer
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import backend


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.temp.name, 'config.json')
        self.config_patch = patch.object(backend, 'CONFIG_PATH', self.config_path, create=True)
        self.config_patch.start()
        self.httpd = HTTPServer(('127.0.0.1', 0), backend.DashboardHandler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:%s' % self.httpd.server_port

    def tearDown(self):
        self.httpd.shutdown()
        self.thread.join()
        self.httpd.server_close()
        self.config_patch.stop()
        self.temp.cleanup()

    def set_config(self, value):
        with open(self.config_path, 'w') as f:
            json.dump(value, f)

    def get(self, path):
        with urllib.request.urlopen(self.url + path) as response:
            return json.load(response)

    def test_config_endpoint_whitelists_and_normalizes(self):
        self.set_config({
            'city': 'Paris', 'country': 'France', 'language': 'en', 'theme': 'dark',
            'secret': 'dont-expose', 'display': {'show_aqi': False, 'token': 'secret'},
            'weather': {'units': 'imperial', 'auto_location': False, 'api_key': 'secret'},
            'ps5': {'enabled': False, 'use_psnawp': True, 'npsso': 'secret'}
        })
        data = self.get('/api/config')
        self.assertEqual(data['city'], 'Paris')
        self.assertIs(data['display']['show_aqi'], False)
        self.assertEqual(data['weather']['units'], 'imperial')
        self.assertIs(data['ps5']['enabled'], False)
        self.assertNotIn('secret', json.dumps(data))
        self.assertEqual(set(data), {'city', 'country', 'language', 'theme', 'weather', 'display', 'raspberry_pi', 'ps5'})

    def test_missing_malformed_and_invalid_config_uses_safe_defaults(self):
        defaults = self.get('/api/config')
        with open(self.config_path, 'w') as f:
            f.write('{broken')
        self.assertEqual(self.get('/api/config'), defaults)
        with open(self.config_path) as f:
            self.assertEqual(f.read(), '{broken')
        self.set_config({'weather': [], 'display': {'update_interval': True, 'photo_interval': -1},
                         'raspberry_pi': {'enabled': 'false'}, 'theme': [], 'city': []})
        self.assertEqual(self.get('/api/config'), defaults)

    def test_configured_city_is_resolved_and_used_for_weather(self):
        self.set_config({'city': 'Paris', 'country': 'France',
                         'weather': {'auto_location': False, 'units': 'imperial'}})
        with patch('weather_api_v2.geocode_city', create=True, return_value={'lat': 48.85, 'lon': 2.35, 'city': 'Paris'}) as geocode, \
             patch('weather_api_v2.get_weather_data', return_value={'status': 'success'}) as weather:
            self.assertEqual(self.get('/api/weather')['status'], 'success')
        geocode.assert_called_once_with('Paris', 'France')
        weather.assert_called_once_with(48.85, 2.35, 'Paris', units='imperial')

    def test_disabled_hardware_never_probes(self):
        self.set_config({'raspberry_pi': {'enabled': False}, 'ps5': {'enabled': False}})
        with patch('backend.subprocess.check_output') as output, patch('backend.subprocess.run') as run:
            self.assertEqual(self.get('/api/pi-status')['status'], 'disabled')
            self.assertEqual(self.get('/api/ps5-status')['status'], 'disabled')
            output.assert_not_called()
            run.assert_not_called()

    def test_individual_pi_metrics_are_not_collected_when_disabled(self):
        self.set_config({'raspberry_pi': {'monitor_cpu': False, 'monitor_memory': False,
                                          'monitor_temperature': False}})
        def command(cmd, **kwargs):
            self.assertNotIn('top ', cmd)
            self.assertNotIn('free ', cmd)
            self.assertNotIn('thermal', cmd)
            return 'ok'
        with patch('backend.subprocess.check_output', side_effect=command):
            data = self.get('/api/pi-status')
        self.assertEqual(data['status'], 'online')
        self.assertNotIn('cpu', data)
        self.assertNotIn('memory', data)
        self.assertNotIn('temperature', data)

    def test_geocoding_uses_open_meteo_and_country_and_encodes_city(self):
        import weather_api_v2
        data = {'results': [
            {'name': 'Paris', 'country': 'United States', 'latitude': 33.6, 'longitude': -95.5},
            {'name': 'Paris', 'country': 'France', 'country_code': 'FR', 'latitude': 48.85, 'longitude': 2.35}]}
        with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(data).encode())) as opening:
            result = weather_api_v2.geocode_city('Paris', 'France')
        self.assertEqual(result, {'lat': 48.85, 'lon': 2.35, 'city': 'Paris'})
        self.assertTrue(opening.call_args[0][0].startswith('https://geocoding-api.open-meteo.com/v1/search?'))
        with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(data).encode())):
            self.assertIsNone(weather_api_v2.geocode_city('Paris', 'Germany'))

    def test_auto_location_falls_back_to_configured_city_or_error(self):
        self.set_config({'city': 'Paris', 'country': 'France'})
        with patch('weather_api_v2.get_location_from_ip', return_value=None), \
             patch('weather_api_v2.geocode_city', return_value=None) as geocode, \
             patch('weather_api_v2.get_weather_data') as weather:
            data = self.get('/api/weather')
            self.assertEqual(data['status'], 'error')
            geocode.assert_called_once_with('Paris', 'France')
            weather.assert_not_called()

    def test_ip_location_takes_precedence_when_valid(self):
        self.set_config({'city': 'Paris', 'country': 'France'})
        with patch('weather_api_v2.get_location_from_ip', return_value={'lat': 41, 'lon': 29, 'city': 'Istanbul'}), \
             patch('weather_api_v2.geocode_city') as geocode, \
             patch('weather_api_v2.get_weather_data', return_value={'status': 'success'}) as weather:
            self.get('/api/weather')
            geocode.assert_not_called()
            weather.assert_called_once_with(41, 29, 'Istanbul', units='metric')

    def test_invalid_ps5_address_is_not_passed_to_ping(self):
        self.set_config({})
        with patch('backend.os.path.exists', return_value=True), \
             patch('builtins.open', unittest.mock.mock_open(read_data='{"ps5_ip":"-f"}')), \
             patch('backend.load_config', return_value={'ps5': {'enabled': True}}), \
             patch('backend.subprocess.run') as run:
            data = self.get('/api/ps5-status')
        self.assertNotEqual(data['status'], 'online')
        run.assert_not_called()

    def test_geocoder_rejects_partial_name_and_network_failure(self):
        import weather_api_v2
        data = {'results': [{'name': 'Parisville', 'country': 'France', 'latitude': 48, 'longitude': 2}]}
        with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(data).encode())):
            self.assertIsNone(weather_api_v2.geocode_city('Paris', 'France'))
        with patch('urllib.request.urlopen', side_effect=OSError('offline')):
            self.assertIsNone(weather_api_v2.geocode_city('Paris', 'France'))

    def test_untrusted_city_strings_are_not_exposed_as_html(self):
        self.set_config({'city': '<img src=x onerror=alert(1)>', 'country': 'France'})
        data = self.get('/api/config')
        self.assertEqual(data['city'], 'Tehran')

    def test_imperial_weather_passes_units_to_open_meteo(self):
        import weather_api_v2
        payload = {'current': {'weather_code': 0, 'temperature_2m': 77, 'apparent_temperature': 80,
                               'relative_humidity_2m': 50, 'pressure_msl': 1000,
                               'wind_speed_10m': 10, 'wind_direction_10m': 5},
                   'daily': {'sunrise': ['2026-01-01T06:00'], 'sunset': ['2026-01-01T18:00'],
                             'uv_index_max': [2], 'precipitation_probability_max': [0]}}
        urls = []
        def fake_open(url, timeout):
            urls.append(url)
            return io.BytesIO(json.dumps(payload if len(urls) == 1 else {}).encode())
        with patch('urllib.request.urlopen', side_effect=fake_open):
            data = weather_api_v2.get_weather_data(1, 2, 'Test', units='imperial')
        self.assertEqual(data['current']['temperature'], 77)
        self.assertIn('temperature_unit=fahrenheit', urls[0])
        self.assertIn('wind_speed_unit=mph', urls[0])
        self.assertIn('precipitation_unit=inch', urls[0])
        self.assertEqual(data['units'], 'imperial')
