#!/usr/bin/env python3
"""Deterministic browser configuration regression. Set CHROMIUM_PATH as needed."""
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WEATHER = {'status':'success','location':{'city':'Tehran'},'current':{'temperature':24,'icon':'☀️','description':'آسمان صاف','weather_code':0,'feels_like':23,'humidity':42,'wind_speed':3.4,'pressure':1012},'sun':{'sunrise':'2026-12-26T06:30','sunset':'2026-12-26T17:30','uv_index':3.0},'air_quality':{'aqi':72,'pm25':12.3,'pm10':20.1}}
PI = {'status':'online','cpu':'25.0%','memory':'42.0%','temperature':'47.0°C','disk':'30%','uptime':'up 2 days'}
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300"><rect width="400" height="300" fill="blue"/></svg>'
class Server(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw): super().__init__(*args,directory=str(ROOT/'src'),**kw)
    def log_message(self,*args): pass

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),Server)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    state={'config':None,'weather':WEATHER,'pi':PI,'photos':['/photos/a.svg','/photos/b.svg'],'ps5':{'status':'online','game':'Not playing'}}
    calls=[]; errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox'])
        def make_page(config, viewport, storage=None, blocked=False):
            state['config']=config
            ctx=browser.new_context(viewport=viewport,color_scheme='dark')
            page=ctx.new_page(); page.on('pageerror',lambda e:errors.append(str(e)))
            if blocked: page.add_init_script("Object.defineProperty(window,'localStorage',{get:function(){throw new Error('blocked');}})")
            elif storage: page.add_init_script('localStorage.setItem("dashboard-lang",'+json.dumps(storage[0])+'); localStorage.setItem("theme",'+json.dumps(storage[1])+');')
            def route(r):
                path=r.request.url.split('?')[0]; calls.append(path)
                if 'cdn.jsdelivr.net' in path: r.abort(); return
                if '/photos/' in path: r.fulfill(status=200,content_type='image/svg+xml',body=SVG); return
                if path.endswith('/api/config'):
                    if state['config'] is None: r.fulfill(status=404,body='missing'); return
                    data=state['config']
                elif path.endswith('/api/weather'): data=state['weather']
                elif path.endswith('/api/pi-status'): data=state['pi']
                elif path.endswith('/api/ps5-status'): data=state['ps5']
                elif path.endswith('/api/photos'): data={'photos':state['photos']}
                elif path.endswith('/api/server-ip'): data={'ip':'127.0.0.1'}
                elif path.endswith('/api/version'): data={'version':'2.2.1'}
                else: r.continue_(); return
                r.fulfill(status=200,content_type='application/json',body=json.dumps(data))
            page.route('**/*',route);page.goto('http://127.0.0.1:%d/'%server.server_port)
            page.wait_for_selector('.photo-slide.active img');page.wait_for_function("document.querySelector('#tempWidget').textContent.indexOf('24°')>=0")
            return ctx,page
        def clipping(page):
            return page.evaluate('''() => { const problems=[]; for (const sel of ['#statsWidget','#piSlide','#tempWidget','#aqiWidget','#sunWidget']) {const p=document.querySelector(sel); if(getComputedStyle(p).display==='none')continue; const a=p.getBoundingClientRect(); for(const e of p.querySelectorAll('.stats-grid-item,.stats-item-value,.stats-item-label,.pi-info-card,.pi-metric-card,.pi-card-value,.pi-metric-value,.sun-widget-times,.sun-widget-uv')) {const b=e.getBoundingClientRect(); if(b.left<a.left-1||b.right>a.right+1||b.top<a.top-1||b.bottom>a.bottom+1)problems.push([sel,e.className,b.toJSON(),a.toJSON()]);}} return problems; }''')
        for viewport in ({'width':1024,'height':768},{'width':768,'height':1024}):
            ctx,p=make_page(None,viewport)
            assert p.locator('html').get_attribute('lang')=='fa'
            assert '24°C' in p.locator('#tempWidget').inner_text()
            assert '42.0%' in p.locator('#piContent').inner_text()
            assert not clipping(p), clipping(p)
            assert p.evaluate('document.documentElement.scrollHeight<=innerHeight && document.documentElement.scrollWidth<=innerWidth')
            assert p.locator('.photo-slide.active img').evaluate('(e)=>e.complete && e.naturalWidth>0')
            p.locator('#photoPlayBtn').click();p.locator('.photo-controls button').last.click(); assert p.locator('#photoCounter').inner_text()=='2/2'
            p.locator('#langToggle').click();assert p.locator('html').get_attribute('lang')=='en'; assert 'Clear sky' in p.locator('#tempWidget').inner_text();assert 'Feels like' in p.locator('#statsWidget').inner_text(); assert 'Moderate' in p.locator('#aqiWidget').inner_text();assert 'Uptime' in p.locator('#piContent').inner_text()
            assert not clipping(p),clipping(p)
            ctx.close()
        calls.clear()
        config={'language':'en','theme':'light','weather':{'units':'imperial'},'display':{'show_aqi':False,'show_sun_position':False,'show_detailed_weather':False,'update_interval':1,'photo_interval':1},'raspberry_pi':{'enabled':True,'monitor_cpu':False,'monitor_memory':True,'monitor_temperature':False},'ps5':{'enabled':False,'use_psnawp':True}}
        ctx,p=make_page(config,{'width':1024,'height':768},blocked=True)
        assert p.locator('html').get_attribute('lang')=='en'; assert p.locator('html').get_attribute('data-theme')=='light'
        assert '24°F' in p.locator('#tempWidget').inner_text()
        for s in ('#aqiWidget','#sunWidget','#statsWidget'): assert not p.locator(s).is_visible()
        assert '25.0%' not in p.locator('#piContent').inner_text() and '47.0' not in p.locator('#piContent').inner_text() and '42.0%' in p.locator('#piContent').inner_text()
        assert p.locator('#piSlide').bounding_box()['width'] > 700
        p.wait_for_timeout(2400); assert p.locator('#photoCounter').inner_text() in ('1/2','2/2'); assert len([x for x in calls if x.endswith('/api/weather')])>=2
        assert not any(x.endswith('/api/ps5-status') for x in calls)
        p.locator('#langToggle').click();p.locator('#themeToggle').click();assert p.locator('html').get_attribute('lang')=='fa';p.wait_for_timeout(1500);assert p.locator('html').get_attribute('lang')=='fa' and p.locator('html').get_attribute('data-theme')=='dark'
        ctx.close()
        ctx,p=make_page(config,{'width':768,'height':1024},storage=('fa','dark')); assert p.locator('html').get_attribute('lang')=='fa';assert p.locator('html').get_attribute('data-theme')=='dark';ctx.close()
        state['weather']=dict(WEATHER,location={'city':'<img src=x onerror="window.pwned=1">'})
        state['photos']=['/photos/a.svg" onerror="window.pwned=2']
        ctx,p=make_page(None,{'width':1024,'height':768});assert p.evaluate('window.pwned || 0')==0;assert p.locator('#tempWidget img').count()==0;ctx.close()
        assert not errors,errors
        browser.close()
    server.shutdown(); print('PASS configuration browser regression (landscape, portrait, config, storage, XSS, intervals)')
if __name__=='__main__': main()
