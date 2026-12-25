#!/usr/bin/env python3
"""
Enhanced backend server with PSN API integration
"""

import http.server
import socketserver
import json
import subprocess
import os
import glob
from urllib.parse import urlparse, parse_qs
from datetime import datetime

PORT = 8888

# Try to import PSN API if available
try:
    from psn_api import PSNAPI
    PSN_AVAILABLE = True
except ImportError:
    PSN_AVAILABLE = False
    print("⚠️  PSN API not available. Install with: pip3 install requests")

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    
    # Initialize PSN API once per server instance
    psn_client = None
    if PSN_AVAILABLE and os.path.exists('psn_config.json'):
        try:
            psn_client = PSNAPI()
            print("✅ PSN API initialized")
        except Exception as e:
            print(f"⚠️  PSN API init failed: {e}")
    
    def end_headers(self):
        # Enable CORS
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        # Prevent caching for API endpoints
        if self.path.startswith('/api/'):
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
        elif path == '/api/psn-status':
            self.handle_psn_status()
        elif path == '/api/services':
            self.handle_services()
        elif path == '/api/photos':
            self.handle_photos()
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
                'temperature': temp,
                'uptime': uptime
            }
            
            self.send_json(response)
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_ps5_status(self):
        """Check PS5 network presence (simple ping-based)"""
        try:
            # Simple network presence check
            # This can be enhanced with IP from ps5_config.json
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
                        'message': 'PS5 found on network',
                        'note': 'Use /api/psn-status for game info'
                    }
                else:
                    response = {
                        'status': 'offline',
                        'message': 'PS5 not responding'
                    }
            else:
                response = {
                    'status': 'unknown',
                    'message': 'PS5 IP not configured. Run ps5_scanner.py'
                }
            
            self.send_json(response)
        except Exception as e:
            self.send_json({'status': 'error', 'message': str(e)}, 500)
    
    def handle_psn_status(self):
        """Get PS5 currently playing game via PSN API"""
        if not PSN_AVAILABLE:
            self.send_json({
                'status': 'not_available',
                'message': 'PSN API not installed. Run: pip3 install requests'
            })
            return
        
        if not self.psn_client:
            self.send_json({
                'status': 'not_configured',
                'message': 'PSN API not configured. See PSN_API_GUIDE.md'
            })
            return
        
        try:
            result = self.psn_client.get_currently_playing()
            self.send_json(result)
        except Exception as e:
            self.send_json({
                'status': 'error',
                'message': str(e)
            }, 500)
    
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
                # Docker not available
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
    
    def send_json(self, data, status=200):
        """Send JSON response"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")


if __name__ == '__main__':
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    print("=" * 70)
    print("  📱 iPad Dashboard Server")
    print("=" * 70)
    print(f"  Port: {PORT}")
    print(f"  PSN API: {'✅ Available' if PSN_AVAILABLE else '❌ Not installed'}")
    print("=" * 70)
    print()
    print(f"🌐 Access from iPad: http://<raspberry-pi-ip>:{PORT}/")
    print(f"   Example: http://192.168.1.15:{PORT}/")
    print()
    print("📋 Available endpoints:")
    print(f"   / - Main dashboard")
    print(f"   /api/pi-status - Raspberry Pi stats")
    print(f"   /api/ps5-status - PS5 network presence")
    print(f"   /api/psn-status - PS5 currently playing (needs PSN API)")
    print(f"   /api/services - Docker services status")
    print(f"   /api/photos - Photo list")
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
