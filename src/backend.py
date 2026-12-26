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
import re
from urllib.parse import urlparse, parse_qs
from datetime import datetime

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

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    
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
        if path == '/api/pi-status':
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
            # Serve index.html as default
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            with open('index.html', 'rb') as f:
                self.wfile.write(f.read())
            return
        else:
            # Serve static files
            super().do_GET()
    
    def handle_pi_status(self):
        """Get Raspberry Pi system stats"""
        try:
            # CPU usage
            cpu_cmd = "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1"
            cpu = subprocess.check_output(cpu_cmd, shell=True, text=True).strip()
            
            # Memory usage
            mem_cmd = "free | grep Mem | awk '{printf \"%.1f\", $3/$2 * 100}'"
            mem = subprocess.check_output(mem_cmd, shell=True, text=True).strip()
            
            # Disk usage
            disk_cmd = "df -h / | tail -1 | awk '{print $5}'"
            disk = subprocess.check_output(disk_cmd, shell=True, text=True).strip()
            
            # Disk space info (used/total)
            disk_space_cmd = "df -h / | tail -1 | awk '{print $3 \"/\" $2}'"
            disk_space = subprocess.check_output(disk_space_cmd, shell=True, text=True).strip()
            
            # Temperature (if available)
            try:
                temp_cmd = "cat /sys/class/thermal/thermal_zone0/temp"
                temp_raw = subprocess.check_output(temp_cmd, shell=True, text=True).strip()
                temp = f"{int(temp_raw)/1000:.1f}°C"
            except:
                temp = "N/A"
            
            # Uptime
            uptime_cmd = "uptime -p"
            uptime = subprocess.check_output(uptime_cmd, shell=True, text=True).strip()
            
            response = {
                'status': 'online',
                'cpu': f"{cpu}%",
                'memory': f"{mem}%",
                'disk': disk,
                'disk_space': disk_space,
                'temperature': temp,
                'uptime': uptime
            }
            
            self.send_json(response)
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_ps5_status(self):
        """Check PS5 network presence"""
        try:
            ps5_ip = None
            
            # Try to load saved PS5 IP
            if os.path.exists('ps5_config.json'):
                with open('ps5_config.json', 'r') as f:
                    config = json.load(f)
                    ps5_ip = config.get('ps5_ip')
            
            if ps5_ip:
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
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_weather(self):
        """Get weather data with AQI and sun position"""
        try:
            # Import weather API v2
            import sys
            sys.path.insert(0, os.path.dirname(__file__))
            from weather_api_v2 import get_weather_data, get_location_from_ip
            
            # Load config
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
            config = {}
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
            except:
                config = {'city': 'Tehran', 'weather': {'auto_location': True}}
            
            # Get location
            if config.get('weather', {}).get('auto_location', True):
                location = get_location_from_ip()
                if location:
                    lat, lon, city = location['lat'], location['lon'], location['city']
                else:
                    # Fallback to Tehran
                    lat, lon, city = 35.6892, 51.3890, config.get('city', 'Tehran')
            else:
                # Use configured city (Tehran default)
                lat, lon, city = 35.6892, 51.3890, config.get('city', 'Tehran')
            
            # Get weather data
            weather = get_weather_data(lat, lon, city)
            self.send_json(weather)
            
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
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
