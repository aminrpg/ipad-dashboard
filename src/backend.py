#!/usr/bin/env python3
"""
iPad Dashboard Backend Server - Fixed version
Handles HTTPS connection attempts gracefully
"""

import http.server
import socketserver
import json
import subprocess
import os
import glob
import ipaddress
import re
import sys
import time
import threading
import stat
from urllib.parse import unquote
from urllib.parse import urlparse, parse_qs
from datetime import datetime

# Only these settings are public; user-supplied credentials are never returned.
DEFAULTS = {
    'city': 'Tehran', 'country': 'Iran', 'language': 'fa', 'theme': 'auto',
    'weather': {'api': 'open-meteo', 'units': 'metric', 'auto_location': True},
    'display': {'show_aqi': True, 'show_sun_position': True,
                'show_detailed_weather': True, 'photo_interval': 5, 'update_interval': 30},
    'raspberry_pi': {'enabled': True, 'monitor_cpu': True,
                     'monitor_memory': True, 'monitor_temperature': True},
    'ps5': {'enabled': True, 'use_psnawp': True}
}


def load_config(path):
    """Read and normalize public settings without modifying the user's file."""
    try:
        with open(path, encoding='utf-8') as f:
            raw = json.load(f)
    except (OSError, ValueError, UnicodeError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    result = {}
    for key in ('city', 'country'):
        value = raw.get(key)
        valid = (isinstance(value, str) and 0 < len(value.strip()) <= 100
                 and not any(c in value for c in '<>&\"\'')
                 and all(c.isprintable() for c in value))
        result[key] = value.strip() if valid else DEFAULTS[key]
    for key, allowed in (('language', ('fa', 'en')), ('theme', ('auto', 'dark', 'light'))):
        value = raw.get(key)
        result[key] = value if isinstance(value, str) and value in allowed else DEFAULTS[key]
    for section in ('weather', 'display', 'raspberry_pi', 'ps5'):
        source = raw.get(section)
        source = source if isinstance(source, dict) else {}
        result[section] = {}
        for key, default in DEFAULTS[section].items():
            value = source.get(key)
            if isinstance(default, bool):
                valid = isinstance(value, bool)
            elif isinstance(default, int):
                valid = isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 86400
            else:
                allowed = {'api': ('open-meteo',), 'units': ('metric', 'imperial')}[key]
                valid = isinstance(value, str) and value in allowed
            result[section][key] = value if valid else default
    return result

CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', 'config.json')
PORT = 8888

# Read version from VERSION file
def get_version():
    version_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'VERSION')
    with open(version_file, 'rb') as f:
        raw = f.read()
    if not re.fullmatch(rb'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?\n?', raw):
        raise ValueError('Invalid VERSION file')
    return raw.rstrip(b'\n').decode('ascii')

VERSION = get_version()


def query_psn():
    """Read only the private credential and use a bounded isolated worker."""
    if sys.version_info < (3, 11):
        return {'status': 'unknown'}
    from psn_api_psnawp import credential_path, open_private_parent
    path = credential_path()
    try:
        parent_fd = open_private_parent(path)
        try:
            fd = os.open(os.path.basename(path), os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)
        with os.fdopen(fd, 'r', encoding='utf-8') as f:
            info = os.fstat(f.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_size > 4096:
                return {'status': 'unknown'}
            value = json.load(f)
        token = value.get('npsso_token') if isinstance(value, dict) else None
        if not isinstance(token, str) or not token or len(token) > 1024:
            return {'status': 'unknown'}
        worker = os.path.join(os.path.dirname(__file__), 'psn_api_psnawp.py')
        p = subprocess.run([sys.executable, worker, '--worker'], input=token, text=True,
                           capture_output=True, timeout=30)
        if p.returncode or len(p.stdout) > 4096:
            return {'status': 'unknown'}
        data = json.loads(p.stdout)
        if isinstance(data, dict) and isinstance(data.get('game'), str) and token in data['game']:
            return {'status': 'unknown'}
        return data
    except Exception:
        return {'status': 'unknown'}


class PSNStatusCache:
    def __init__(self):
        self.lock = threading.Lock()
        self.value = {'status': 'unknown'}
        self.updated = 0
        self.busy = False

    def get(self):
        now = time.monotonic()
        with self.lock:
            if not self.busy and now - self.updated >= 60:
                self.busy = True
                threading.Thread(target=self.refresh, daemon=True).start()
            return dict(self.value) if now - self.updated < 180 else {'status': 'unknown'}

    def refresh(self):
        try:
            data = query_psn()
            state = data.get('status') if isinstance(data, dict) else None
            value = {'status': state} if state in ('online', 'offline', 'unknown') else {'status': 'unknown'}
            if state == 'playing' and isinstance(data.get('game'), str) and 0 < len(data['game']) <= 200:
                value = {'status': 'playing', 'game': data['game']}
        except Exception:
            value = {'status': 'unknown'}
        with self.lock:
            self.value = value
            self.updated = time.monotonic()
            self.busy = False


PSN_CACHE = PSNStatusCache()

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        """Serve only published assets, never directories or symlinks."""
        path = unquote(urlparse(self.path).path)
        public = {'/': 'index.html', '/index.html': 'index.html',
                  '/dashboard-layout.css': 'dashboard-layout.css', '/manifest.json': 'manifest.json',
                  '/icons/icon.svg': 'icons/icon.svg', '/icons/icon-180.png': 'icons/icon-180.png',
                  '/icons/icon-192.png': 'icons/icon-192.png', '/icons/icon-512.png': 'icons/icon-512.png'}
        relative = public.get(path)
        if relative is None and re.fullmatch(r'/photos/[^/\\]+\.(?:jpe?g|png|gif)', path, re.IGNORECASE):
            relative = path[1:]
        if relative is None or '\x00' in path:
            self.send_error(404)
            return None
        root = os.path.abspath(self.directory)
        parts = relative.split('/')
        # Open component-by-component with no-follow: even races cannot escape root.
        descriptors = []
        try:
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            descriptors.append(directory)
            for part in parts[:-1]:
                directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                descriptors.append(directory)
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            f = os.fdopen(fd, 'rb')
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                f.close()
                raise OSError('not a file')
            self.send_response(200)
            self.send_header('Content-type', self.guess_type(relative))
            self.send_header('Content-Length', str(info.st_size))
            self.send_header('Last-Modified', self.date_time_string(info.st_mtime))
            self.end_headers()
            return f
        except (OSError, ValueError):
            self.send_error(404)
            return None
        finally:
            for descriptor in descriptors:
                os.close(descriptor)

    def do_HEAD(self):
        super().do_HEAD()
    
    def end_headers(self):
        # Enable CORS
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        # Prevent caching for API endpoints
        # Check if path exists before using it
        if hasattr(self, 'path') and self.path.startswith('/api/'):
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()
    
    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # API endpoints
        if path == '/api/config':
            self.send_json(load_config(CONFIG_PATH))
        elif path == '/api/pi-status':
            self.handle_pi_status()
        elif path == '/api/ps5-status':
            self.handle_ps5_status()
        elif path == '/api/weather':
            self.handle_weather()
        elif path == '/api/services':
            self.handle_services()
        elif path == '/api/photos':
            self.handle_photos()
        elif path == '/api/version':
            self.handle_version()
        elif path == '/api/server-ip':
            self.handle_server_ip()
        elif path == '/qr':
            self.handle_qrcode()
        elif path == '/':
            super().do_GET()
        else:
            # Serve static files
            super().do_GET()
    
    def handle_pi_status(self):
        """Get Raspberry Pi system stats"""
        try:
            flags = load_config(CONFIG_PATH)['raspberry_pi']
            if not flags['enabled']:
                self.send_json({'status': 'disabled'})
                return
            response = {'status': 'online'}
            # Shell pipelines are fixed literals; no configuration is interpolated.
            if flags['monitor_cpu']:
                cpu_cmd = "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1"
                response['cpu'] = subprocess.check_output(cpu_cmd, shell=True, text=True).strip() + '%'
            if flags['monitor_memory']:
                mem_cmd = "free | grep Mem | awk '{printf \"%.1f\", $3/$2 * 100}'"
                response['memory'] = subprocess.check_output(mem_cmd, shell=True, text=True).strip() + '%'
            response['disk'] = subprocess.check_output("df -h / | tail -1 | awk '{print $5}'", shell=True, text=True).strip()
            response['disk_space'] = subprocess.check_output("df -h / | tail -1 | awk '{print $3 \"/\" $2}'", shell=True, text=True).strip()
            if flags['monitor_temperature']:
                try:
                    with open('/sys/class/thermal/thermal_zone0/temp') as f:
                        response['temperature'] = f"{int(f.read().strip())/1000:.1f}°C"
                except (OSError, ValueError):
                    response['temperature'] = 'N/A'
            response['uptime'] = subprocess.check_output('uptime -p', shell=True, text=True).strip()
            self.send_json(response)
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_ps5_status(self):
        """Prefer cached PSN gameplay, otherwise retain network-presence fallback."""
        flags = load_config(CONFIG_PATH)['ps5']
        if not flags['enabled']:
            self.send_json({'status': 'disabled'})
            return
        if flags.get('use_psnawp', False):
            status = PSN_CACHE.get()
            if status['status'] in ('playing', 'online', 'offline'):
                self.send_json(status)
                return
        try:
            ps5_ip = None
            
            # Try to load saved PS5 IP
            if os.path.exists('ps5_config.json'):
                with open('ps5_config.json', 'r') as f:
                    config = json.load(f)
                    ps5_ip = config.get('ps5_ip')
            
            if ps5_ip:
                try:
                    ipaddress.ip_address(ps5_ip)
                except ValueError:
                    self.send_json({'status': 'unknown', 'message': 'Invalid PS5 IP address'})
                    return
                # Quick ping
                result = subprocess.run(
                    ['ping', '-c', '1', '-W', '1', ps5_ip],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=2
                )
                
                if result.returncode == 0:
                    response = {
                        'status': 'online',
                        'ip': ps5_ip,
                        'message': 'PS5 found on network'
                    }
                else:
                    response = {
                        'status': 'offline',
                        'message': 'PS5 not responding'
                    }
            else:
                response = {
                    'status': 'unknown',
                    'message': 'PS5 IP not configured'
                }
            
            self.send_json(response)
        except Exception:
            self.send_json({'status': 'unknown', 'message': 'PS5 status unavailable'})
    
    def handle_weather(self):
        """Resolve the selected location before requesting weather."""
        try:
            from weather_api_v2 import get_weather_data, get_location_from_ip, geocode_city, valid_location
            config = load_config(CONFIG_PATH)
            location = get_location_from_ip() if config['weather']['auto_location'] else None
            if not isinstance(location, dict) or not valid_location(location.get('lat'), location.get('lon'), location.get('city')):
                location = geocode_city(config['city'], config['country'])
            if not location:
                self.send_json({'status': 'error', 'message': 'Unable to resolve configured weather location'})
                return
            weather = get_weather_data(location['lat'], location['lon'], location['city'],
                                       units=config['weather']['units'])
            self.send_json(weather)
        except Exception:
            self.send_json({'status': 'error', 'message': 'Unable to retrieve weather'}, 500)
    
    def handle_services(self):
        """Check Docker services status"""
        try:
            services = []
            
            # Check if docker is available
            result = subprocess.run(['which', 'docker'], stdout=subprocess.DEVNULL)
            if result.returncode == 0:
                # Get running containers
                docker_cmd = "docker ps --format '{{.Names}}:{{.Status}}'"
                output = subprocess.check_output(docker_cmd, shell=True, text=True)
                
                service_names = ['radarr', 'sonarr', 'bazarr', 'prowlarr', 
                                'qbittorrent', 'pihole', 'homepage', 'cleanuparr']
                
                running_containers = {}
                for line in output.strip().split('\n'):
                    if ':' in line:
                        name, status = line.split(':', 1)
                        running_containers[name.lower()] = 'Up' in status
                
                for service in service_names:
                    is_running = any(service in name for name in running_containers)
                    services.append({
                        'name': service.capitalize(),
                        'status': 'online' if is_running else 'offline'
                    })
            else:
                services = [{'name': 'Docker', 'status': 'offline'}]
            
            self.send_json({'services': services})
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_photos(self):
        """List photos in the photos directory"""
        try:
            photos_dir = os.path.join(os.path.dirname(__file__), 'photos')
            if not os.path.exists(photos_dir):
                os.makedirs(photos_dir)
            
            # Get all image files
            extensions = ['*.jpg', '*.jpeg', '*.png', '*.gif']
            photos = []
            for ext in extensions:
                photos.extend(glob.glob(os.path.join(photos_dir, ext)))
                photos.extend(glob.glob(os.path.join(photos_dir, ext.upper())))
            
            # Return relative paths
            photo_urls = [f"/photos/{os.path.basename(p)}" for p in photos]
            
            self.send_json({'photos': photo_urls, 'count': len(photo_urls)})
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_version(self):
        """Return server version"""
        self.send_json({'version': VERSION})
    
    def handle_server_ip(self):
        """Return server IP address"""
        import socket
        try:
            # Get local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            self.send_json({'ip': local_ip, 'port': PORT})
        except:
            self.send_json({'ip': 'localhost', 'port': PORT})
    
    def handle_qrcode(self):
        """Generate QR code for server URL"""
        import socket
        try:
            # Get local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            
            url = f"http://{local_ip}:{PORT}/"
            
            # Generate QR code SVG
            # Using a simple QR code generator without external dependencies
            # For production, consider using 'qrcode' library
            svg = self.generate_qr_svg(url)
            
            self.send_response(200)
            self.send_header('Content-Type', 'image/svg+xml')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(svg.encode('utf-8'))
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def generate_qr_svg(self, text):
        """Generate QR code SVG"""
        try:
            import qrcode
            import qrcode.image.svg
            from io import BytesIO
            
            # Create QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(text)
            qr.make(fit=True)
            
            # Generate SVG
            factory = qrcode.image.svg.SvgPathImage
            img = qr.make_image(fill_color="black", back_color="white", image_factory=factory)
            
            # Convert to string
            stream = BytesIO()
            img.save(stream)
            return stream.getvalue().decode('utf-8')
        except ImportError:
            # Fallback if qrcode not installed
            return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 500" width="400" height="500">
  <defs>
    <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#667eea;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#764ba2;stop-opacity:1" />
    </linearGradient>
  </defs>
  <rect width="400" height="500" fill="url(#grad)"/>
  <rect x="50" y="50" width="300" height="300" fill="white" rx="20"/>
  <text x="200" y="200" text-anchor="middle" font-size="60" fill="#667eea">📱</text>
  <text x="200" y="250" text-anchor="middle" font-size="18" fill="#667eea" font-weight="bold">iPad Dashboard</text>
  <text x="200" y="380" text-anchor="middle" font-size="14" fill="white">اسکن کن و وصل شو:</text>
  <text x="200" y="410" text-anchor="middle" font-size="16" font-weight="bold" fill="white">{text}</text>
  <text x="200" y="450" text-anchor="middle" font-size="12" fill="rgba(255,255,255,0.7)">برای نصب qrcode:</text>
  <text x="200" y="470" text-anchor="middle" font-size="11" fill="rgba(255,255,255,0.7)">pip3 install qrcode[pil]</text>
</svg>'''
    
    def send_json(self, data, status=200):
        """Send JSON response"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def log_message(self, format, *args):
        """Custom log format - suppress errors from bad requests"""
        # Only log successful requests and API calls
        if '200' in str(args) or '304' in str(args) or '/api/' in str(args):
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")
    
    def handle_one_request(self):
        """Handle one request, with better error handling"""
        try:
            super().handle_one_request()
        except (ConnectionResetError, BrokenPipeError):
            # Client disconnected - normal, don't log
            pass
        except Exception as e:
            # Log unexpected errors
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error: {e}")


if __name__ == '__main__':
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Get local IP
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except:
        local_ip = "localhost"
    
    print("=" * 70)
    print("  📱 iPad Dashboard Server")
    print("=" * 70)
    print(f"  Port: {PORT}")
    print("=" * 70)
    print()
    print(f"🌐 Access from iPad:")
    print(f"   http://{local_ip}:{PORT}/")
    print()
    print("⚠️  Important:")
    print("   - Use HTTP (not HTTPS)")
    print("   - If iPad redirects to HTTPS, type http:// explicitly")
    print()
    print("📋 Available endpoints:")
    print(f"   / - Main dashboard")
    print(f"   /qr - QR code for easy connection")
    print(f"   /api/pi-status - Raspberry Pi stats")
    print(f"   /api/ps5-status - PS5 network presence")
    print(f"   /api/services - Docker services status")
    print(f"   /api/photos - Photo list")
    print(f"   /api/version - Server version")
    print(f"   /api/server-ip - Server IP address")
    print()
    print("Press Ctrl+C to stop")
    print("=" * 70)
    print()
    
    with socketserver.TCPServer(("", PORT), DashboardHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\n🛑 Shutting down server...")
            httpd.shutdown()
