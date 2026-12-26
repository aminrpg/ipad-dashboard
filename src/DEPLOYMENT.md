# Deployment Guide - iPad Dashboard

> **Historical v2.1 guide — not a current deployment recipe.** See [the current README](../README.md) for verified fresh installation, configuration, safe existing-installation bootstrap, backups and manual restart. Except for the configuration note below, the material in this file is historical and not verified for the current checkout.

## Quick Start

### 1. Server Setup

```bash
cd ~/ipad-dashboard/src
python3 backend.py
```

The server will start on port 8888 and display:
- Local network IP address
- Available API endpoints
- QR code URL for easy mobile access

### 2. iPad Access

**Option A: Direct URL**
```
http://[server-ip]:8888/
```

**Option B: QR Code**
```
http://[server-ip]:8888/qr
```
Scan with iPad camera to connect instantly.

### 3. Add Photos (Optional)

Place images in `src/photos/` directory:
```bash
cp ~/Pictures/*.jpg src/photos/
```

Supported formats: JPG, JPEG, PNG, GIF

## Production Deployment

### Using systemd (Recommended)

Create service file:
```bash
sudo nano /etc/systemd/system/ipad-dashboard.service
```

```ini
[Unit]
Description=iPad Dashboard Server
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/ipad-dashboard/src
ExecStart=/usr/bin/python3 /home/pi/ipad-dashboard/src/backend.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable ipad-dashboard
sudo systemctl start ipad-dashboard
sudo systemctl status ipad-dashboard
```

### Using Docker

Create `Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY src/ /app/

EXPOSE 8888

CMD ["python3", "backend.py"]
```

Build and run:
```bash
docker build -t ipad-dashboard .
docker run -d -p 8888:8888 --name dashboard ipad-dashboard
```

### Nginx Reverse Proxy (Optional)

```nginx
server {
    listen 80;
    server_name dashboard.local;

    location / {
        proxy_pass http://localhost:8888;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

## Configuration

The active backend uses optional root `config.json`, not `src/config.json`. Missing or invalid files fall back to defaults. For all fields, validation, city geocoding, theme and language precedence, and an exclusive-create copy command that cannot overwrite an existing configuration, see [Configuration and limitations](../README.md#configuration-and-limitations). The default backend does not support PSNAWP gameplay detection, regardless of `ps5.use_psnawp`. Do not put secrets in the served `src/` directory.

## PS5 Setup

Create `ps5_config.json`:
```json
{
    "ps5_ip": "192.168.1.100"
}
```

The dashboard will ping this IP to check PS5 status.

## Troubleshooting

### Dashboard not loading
1. Check server is running: `curl http://localhost:8888/api/version`
2. Verify firewall allows port 8888
3. iPad must be on same network
4. Use HTTP (not HTTPS)

### Weather not updating
1. Check internet connection
2. Verify weather API access: `curl http://localhost:8888/api/weather`
3. Check logs for API errors

### Photos not showing
1. Ensure photos exist: `ls -la src/photos/`
2. Check API: `curl http://localhost:8888/api/photos`
3. Verify image formats (JPG, PNG, GIF)

### Theme not persisting
1. Check iPad allows localStorage
2. Clear browser cache and reload
3. Disable Private Browsing mode

## Performance Tips

1. **Reduce update intervals** for battery life:
   - Weather: 300000ms (5 min) → 600000ms (10 min)
   - Pi/PS5: 30000ms (30s) → 60000ms (1 min)

2. **Optimize photos**:
   - Recommended: 1024x768px or less
   - Format: JPEG with 80% quality
   - Keep under 500KB each

3. **Network optimization**:
   - Use wired ethernet for server
   - Place iPad close to WiFi router
   - Use 5GHz WiFi if available

## Security Considerations

⚠️ **Important**: This dashboard is designed for private local networks.

**Do NOT expose to internet without:**
1. Authentication layer (HTTP Basic Auth, OAuth)
2. HTTPS/TLS encryption
3. API rate limiting
4. Input sanitization for all endpoints
5. CSP (Content Security Policy) headers

**Current security profile:**
- No authentication
- HTTP only (unencrypted)
- innerHTML usage (XSS risk with untrusted data)
- Assumes trusted local network

For home network use, this is acceptable. For anything beyond that, add proper security layers.

## iPad Specific Notes

**iOS 12.5.8 Compatibility:**
- ✅ ES5 JavaScript only
- ✅ No CSS Grid
- ✅ Limited flexbox
- ✅ No backdrop-filter
- ✅ No fetch() (using XMLHttpRequest polyfill via browser)

**Add to Home Screen:**
1. Open dashboard in Safari
2. Tap Share button
3. Select "Add to Home Screen"
4. Dashboard will launch fullscreen

**Prevent Sleep:**
- Settings → Display & Brightness → Auto-Lock → Never
- Or use Guided Access for kiosk mode

## Monitoring

Check server logs:
```bash
journalctl -u ipad-dashboard -f
```

API health check:
```bash
curl http://localhost:8888/api/version
curl http://localhost:8888/api/weather
curl http://localhost:8888/api/pi-status
curl http://localhost:8888/api/ps5-status
```

## Updates

The historical single-file replacement instructions are not suitable for current releases. Follow [the README's update and migration procedure](../README.md#updating-and-release-safety); back up and verify the whole installation first, use the separately verified new updater, and restart the server manually after a successful update.

## Support

**Files:**
- `index.html` - Main dashboard (969 lines, 33KB)
- `backend.py` - Python server (381 lines)
- `weather_api_v2.py` - Weather API integration
- `README_v2.md` - Feature documentation
- `DEPLOYMENT.md` - This file

**Version:** 2.1.0
**Tested on:** iPad Mini 2, iOS 12.5.8
**Server:** Python 3.7+
