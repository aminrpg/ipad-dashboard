#!/usr/bin/env python3
"""Deterministic browser regression: pip install playwright; set CHROMIUM_PATH if needed."""
import json
import os
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('DASHBOARD_SCREENSHOTS', '/opt/data/cache/scratch/dashboard-screenshots'))
WEATHER = {'status':'success','location':{'city':'Tehran'},'current':{'temperature':24,'icon':'☀️','description':'صاف','feels_like':23,'humidity':42,'wind_speed':3.4,'pressure':1012},'sun':{'sunrise':'2026-12-26T06:30','sunset':'2026-12-26T17:30','uv_index':3.0},'air_quality':{'aqi':72,'pm25':12.3,'pm10':20.1,'level':{'level':'متوسط','color':'#ffff00'}}}
PI = {'status':'online','cpu':'25.0%','memory':'42.0%','temperature':'47.0°C','uptime':'up 2 days'}
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="600"><rect width="900" height="600" fill="#32597a"/><circle cx="680" cy="130" r="65" fill="#f6d879"/><path d="M0 500L270 180L480 410L620 260L900 530V600H0Z" fill="#29462f"/></svg>'

class Server(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'src'), **kwargs)
    def log_message(self, *args):
        pass

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state = {'photos':['/photos/one.svg','/photos/two.svg'], 'ps5':{'status':'offline'}, 'weather':WEATHER, 'pi':PI, 'photo_error':False, 'ps5_error':False}
    errors = []
    with sync_playwright() as p:
        executable = os.environ.get('CHROMIUM_PATH')
        browser = p.chromium.launch(headless=True, executable_path=executable, args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':1024,'height':768})
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        def api(route):
            path = route.request.url.split('?')[0]
            if path.endswith('/api/weather'): payload = state['weather']
            elif path.endswith('/api/pi-status'): payload = state['pi']
            elif path.endswith('/api/ps5-status'):
                if state['ps5_error']:
                    route.fulfill(status=500, body='error'); return
                payload = state['ps5']
            elif path.endswith('/api/photos'):
                if state['photo_error']:
                    route.fulfill(status=500, body='error'); return
                payload = {'photos':state['photos']}
            elif '/photos/' in path:
                route.fulfill(status=200, content_type='image/svg+xml', body=SVG); return
            elif 'cdn.jsdelivr.net' in path:
                route.abort(); return
            else:
                route.continue_(); return
            route.fulfill(status=200, content_type='application/json', body=json.dumps(payload))
        page.route('**/*', api)
        page.goto('http://127.0.0.1:%d/' % server.server_port)
        page.wait_for_selector('#carouselImg')
        assert page.locator('#photoContainer img').count() == 1
        assert page.evaluate("REFRESH_INTERVALS.photos") == 5000
        page.wait_for_function("document.querySelector('#carouselImg').complete && document.querySelector('#carouselImg').naturalWidth > 0")
        page.evaluate("window.initialPhoto = document.getElementById('carouselImg')")
        page.wait_for_function("document.querySelector('#carouselImg').getAttribute('src').indexOf('two.svg') >= 0", timeout=7000)
        page.wait_for_function("document.querySelector('#carouselImg').complete && document.querySelector('#carouselImg').naturalWidth > 0")
        assert page.evaluate("window.initialPhoto === document.getElementById('carouselImg')")
        assert page.locator('#carouselImg').is_visible()
        assert page.evaluate("""() => {
          let e = document.getElementById('carouselImg');
          for (; e && e !== document.body; e = e.parentElement) {
            let s = getComputedStyle(e);
            if (s.position === 'absolute' || s.visibility !== 'visible' || s.display === 'none' || s.opacity !== '1') return false;
          }
          return true;
        }""")
        page.evaluate('goToPhoto(0)')
        page.wait_for_timeout(1200)
        def box(selector):
            element = page.locator(selector)
            assert element.is_visible(), selector + ' hidden'
            return element.bounding_box()
        def layout():
            clock, temp, aqi, stats = [box(s) for s in ('.clock-widget','#tempWidget','#aqiWidget','#statsWidget')]
            photo, pi, sun = [box(s) for s in ('#photosSlide','#piSlide','#sunWidget')]
            assert clock['y'] + clock['height'] <= temp['y'] + 1
            assert temp['y'] + temp['height'] <= aqi['y'] + 1
            assert aqi['y'] + aqi['height'] <= stats['y'] + 1
            assert stats['x'] + stats['width'] <= photo['x'] + 1
            assert photo['height'] > 250 and photo['width'] > 400
            assert photo['y'] + photo['height'] <= pi['y'] + 1
            assert abs(pi['y'] - sun['y']) < 2
            assert pi['x'] + pi['width'] <= sun['x'] + 1 or sun['x'] + sun['width'] <= pi['x'] + 1
            for b in (clock,temp,aqi,stats,photo,pi,sun):
                assert b['x'] >= 0 and b['y'] >= 0 and b['x']+b['width'] <= 1025 and b['y']+b['height'] <= 769, b
            assert page.evaluate('document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth')
            print('landscape boxes:', json.dumps(dict(clock=clock,temp=temp,aqi=aqi,stats=stats,photo=photo,pi=pi,sun=sun)))
        layout()
        assert '25.0%' in page.locator('#piContent').inner_text()
        assert '42.0%' in page.locator('#piContent').inner_text()
        assert '47.0' in page.locator('#piContent').inner_text()
        assert 'up 2 days' in page.locator('#piContent').inner_text()
        assert '24°' in page.locator('#tempWidget').inner_text()
        assert '72' in page.locator('#aqiWidget').inner_text()
        assert '1012' in page.locator('#statsWidget').inner_text()
        page.evaluate('w => { let n=Date.now(); w.sun.sunrise=new Date(n-7200000).toISOString(); w.sun.sunset=new Date(n+7200000).toISOString(); renderWeatherWidgets(w); }', WEATHER)
        assert float(page.locator('.sun-mini-indicator').evaluate("e => parseFloat(e.style.bottom)")) > 20
        assert page.locator('#carouselImg').evaluate('(e) => e.complete && e.naturalWidth > 0')
        assert '/photos/photos/' not in page.locator('#carouselImg').get_attribute('src')
        state['photos'] = ['one.svg','two.svg']; page.evaluate('loadPhotos()')
        page.wait_for_function("document.querySelector('#carouselImg').complete && document.querySelector('#carouselImg').naturalWidth > 0")
        assert '/photos/one.svg' in page.locator('#carouselImg').get_attribute('src')
        assert page.evaluate('Array.from(document.querySelectorAll("#statsWidget .stats-grid-item, #piSlide .pi-info-card, #piSlide .pi-metric-card")).every(e => {let r=e.getBoundingClientRect(), p=e.closest("#statsWidget, #piSlide").getBoundingClientRect(); return r.left>=p.left-1 && r.right<=p.right+1 && r.top>=p.top-1 && r.bottom<=p.bottom+1;})')
        initial_theme = page.locator('html').get_attribute('data-theme')
        assert initial_theme in ('dark', 'light')
        page.screenshot(path=str(OUT / ('landscape-' + initial_theme + '.png')))
        before = page.locator('#digitalTime').inner_text(); page.wait_for_timeout(1200)
        assert before != page.locator('#digitalTime').inner_text()
        toggled_theme = 'light' if initial_theme == 'dark' else 'dark'
        page.locator('#themeToggle').click(); assert page.locator('html').get_attribute('data-theme') == toggled_theme
        page.screenshot(path=str(OUT / ('landscape-' + toggled_theme + '.png')))
        page.reload(); page.wait_for_selector('#carouselImg'); assert page.locator('html').get_attribute('data-theme') == toggled_theme
        page.locator('#themeToggle').click(); assert page.locator('html').get_attribute('data-theme') == initial_theme
        page.locator('#photoPlayBtn').click(); assert page.locator('#photoPlayBtn').inner_text() == '▶'
        page.locator('.photo-controls button').last.click(); assert page.locator('#photoCounter').inner_text() == '2/2'
        state['ps5'] = {'status':'playing','game':'Fixture Game'}
        page.evaluate('fetchPS5Status()'); page.wait_for_function("document.querySelector('#ps5Slide') && document.querySelector('#ps5Slide').classList.contains('active')")
        page.wait_for_timeout(700)
        assert 'Fixture Game' in page.locator('#ps5Content').inner_text()
        page.evaluate('nextSlide()'); assert page.locator('#ps5Slide').get_attribute('class').find('active') >= 0
        assert page.locator('#ps5Slide').is_visible()
        assert not page.locator('#photosSlide').is_visible()
        assert not page.locator('#carouselImg').is_visible()
        state['ps5'] = {'status':'online'}
        page.evaluate('fetchPS5Status()'); page.wait_for_function("document.querySelector('#photosSlide') && document.querySelector('#photosSlide').classList.contains('active')")
        assert page.locator('#carouselImg').is_visible()
        assert not page.locator('#ps5Slide').is_visible()
        page.evaluate('nextSlide()')
        assert page.locator('#ps5Slide').is_visible()
        assert not page.locator('#photosSlide').is_visible()
        assert not page.locator('#carouselImg').is_visible()
        page.evaluate('nextSlide()')
        assert page.locator('#carouselImg').is_visible()
        state['ps5'] = {'status':'playing','game':'Fixture Game'}
        page.evaluate('fetchPS5Status()'); page.wait_for_function("document.querySelector('#ps5Slide') && document.querySelector('#ps5Slide').classList.contains('active')")
        page.screenshot(path=str(OUT / 'landscape-playing.png'))
        state['ps5'] = {'status':'offline'}
        page.evaluate('fetchPS5Status()'); page.wait_for_function("document.querySelector('#photosSlide') && document.querySelector('#photosSlide').classList.contains('active')")
        state['ps5'] = {'status':'playing','game':'Fixture Game'}
        page.evaluate('fetchPS5Status()'); page.wait_for_function("document.querySelector('#ps5Slide') && document.querySelector('#ps5Slide').classList.contains('active')")
        state['ps5_error'] = True; page.evaluate('fetchPS5Status()')
        page.wait_for_function("document.querySelector('#photosSlide') && document.querySelector('#photosSlide').classList.contains('active')")
        state['ps5_error'] = False
        state['pi'] = {'status':'offline'}; page.evaluate('fetchPiStatus()')
        page.wait_for_function("document.querySelector('#piContent').textContent.indexOf('آفلاین') >= 0")
        state['pi'] = PI; page.evaluate('fetchPiStatus()'); page.wait_for_function("document.querySelector('#piContent').textContent.indexOf('42.0%') >= 0")
        state['photos'] = []; page.evaluate('loadPhotos()'); page.wait_for_function("document.querySelector('#photoContainer').textContent.indexOf('هیچ عکسی') >= 0")
        page.screenshot(path=str(OUT / 'landscape-empty.png'))
        state['photo_error'] = True; page.evaluate('loadPhotos()'); page.wait_for_function("document.querySelector('#photoContainer').textContent.indexOf('خطا') >= 0")
        state['weather'] = dict(WEATHER); state['weather'].pop('air_quality')
        page.evaluate('fetchWeather()'); page.wait_for_timeout(300)
        assert '24°' in page.locator('#tempWidget').inner_text() and '1012' in page.locator('#statsWidget').inner_text()
        assert not errors, errors
        page.set_viewport_size({'width':768,'height':1024}); page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / 'portrait.png'))
        print('portrait document:', page.evaluate('({w:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,vw:innerWidth,vh:innerHeight})'))
        def clipping():
            return page.evaluate('''() => {
              const problems = [];
              for (const selector of ['#statsWidget', '#piSlide', '#tempWidget', '#aqiWidget', '#sunWidget']) {
                const container = document.querySelector(selector), cr = container.getBoundingClientRect();
                for (const item of container.querySelectorAll('.stats-grid-item, .stats-item-value, .stats-item-label, .pi-info-card, .pi-metric-card, .pi-card-value, .pi-metric-value, .sun-widget-times, .sun-widget-uv')) {
                  const r = item.getBoundingClientRect();
                  if (r.left < cr.left - 1 || r.right > cr.right + 1 || r.top < cr.top - 1 || r.bottom > cr.bottom + 1) problems.push({selector, item:item.className, rect:r.toJSON(), container:cr.toJSON()});
                }
              }
              return problems;
            }''')
        assert not clipping(), clipping()
        print('PASS browser regression; screenshots:', OUT)
        browser.close()
    server.shutdown()

if __name__ == '__main__': main()
