# iPad Dashboard v2.1.0 - Quick Start Guide

> **Historical v2.1 guide — not current instructions.** Use [README.md](README.md) for the local v2.2 checkout. The `latest` release is not established as v2.2, and the update and PS5 instructions below are unsafe or inaccurate for the current source. Do not run the legacy updater or `killall python3`; the default backend cannot detect gameplay.

## 🚀 5-Minute Setup

### Step 1: دانلود

```bash
wget https://github.com/aminrpg/ipad-dashboard/releases/latest/download/ipad-dashboard.tar.gz
```

### Step 2: استخراج

```bash
# ایجاد پوشه و استخراج فایل‌ها
mkdir ipad-dashboard
tar xzf ipad-dashboard.tar.gz -C ipad-dashboard
cd ipad-dashboard
```

یا اگر می‌خواهید در پوشه فعلی استخراج شود:

```bash
tar xzf ipad-dashboard.tar.gz
cd ipad-dashboard  # اگر پوشه ساخته شد
```

**نکته:** فایل tar بدون پوشه wrapper است، پس بهتر است در یک پوشه جدید استخراج شود.

### Step 3: اجرای سرور

You'll see:
```
======================================================================
  📱 iPad Dashboard Server
======================================================================
  Port: 8888
======================================================================

🌐 Access from iPad:
   http://192.168.1.100:8888/

⚠️  Important:
   - Use HTTP (not HTTPS)
   - If iPad redirects to HTTPS, type http:// explicitly
```

### Step 2: Open on iPad
1. Open Safari on your iPad
2. Type: `http://[server-ip]:8888/`
3. The dashboard loads instantly!

### Step 3: Enjoy!
- Clock updates every second
- Weather refreshes every 5 minutes
- System stats update every 30 seconds
- Toggle theme with the button (top-right)

---

## 📱 Add to Home Screen (Recommended)

For the best experience:

1. Open dashboard in Safari
2. Tap the **Share** button (box with arrow)
3. Scroll and tap **"Add to Home Screen"**
4. Name it "Dashboard" and tap **Add**
5. Launch from home screen - it runs fullscreen!

---

## 🎨 What You'll See

### Dark Mode (Default)
- Near-black background (#08090a)
- Large gradient clock in center
- Glassmorphic weather card with:
  - Temperature and conditions
  - Yellow AQI badge (air quality)
  - Animated sun position arc
  - 6 detailed weather stats
- Raspberry Pi system status
- PS5 connection status
- Photo slideshow (if photos added)

### Light Mode
- Tap the 🌙 button (top-right)
- Smooth 0.4s transition to light theme
- Same layout, inverted colors
- Button changes to ☀️

---

## 🖼️ Adding Photos (Optional)

```bash
# Copy your favorite photos
cp ~/Pictures/*.jpg src/photos/

# They'll automatically appear in the slideshow
# Fades between photos every 5 seconds
```

Supported formats: JPG, JPEG, PNG, GIF

---

## 🎮 PS5 Setup (Optional)

Create `src/ps5_config.json`:
```json
{
    "ps5_ip": "192.168.1.100"
}
```

The dashboard will show:
- 🟢 Online (green) when PS5 responds to ping
- 🔴 Offline (red) when PS5 is off/sleeping

---

## ⚙️ Configuration

Edit `config.json`:
```json
{
    "theme": "auto",
    "language": "fa",
    "city": "Tehran",
    "weather": {
        "auto_location": true
    }
}
```

Changes take effect on next refresh.

---

## 🔧 Troubleshooting

### Dashboard won't load
✅ Check server is running: `ps aux | grep backend.py`
✅ Verify port: `curl http://localhost:8888/api/version`
✅ Check firewall: `sudo ufw allow 8888`
✅ iPad on same WiFi network?

### Weather shows error
✅ Internet connection working?
✅ Test API: `curl http://localhost:8888/api/weather`
✅ Check server logs for errors

### Theme won't save
✅ Disable Private Browsing on iPad
✅ Safari → Settings → Clear History and Website Data
✅ Reload dashboard

### Photos not showing
✅ Check directory: `ls -la src/photos/`
✅ Test API: `curl http://localhost:8888/api/photos`
✅ Verify image formats (JPG, PNG, GIF only)

---

## 📊 Expected Performance

| Metric | Value |
|--------|-------|
| Load time | < 1 second |
| File size | 33KB |
| Memory usage | < 10MB |
| Battery impact | Minimal |
| Network/hour | ~20KB |

---

## 🎯 Keyboard Shortcuts (Desktop Testing)

| Key | Action |
|-----|--------|
| F5 | Refresh dashboard |
| Cmd+R | Refresh (Mac) |
| Cmd+Shift+R | Hard refresh (clear cache) |

---

## 📱 iPad-Specific Tips

### Prevent Sleep (Kiosk Mode)
Settings → Display & Brightness → Auto-Lock → **Never**

### Full Screen Mode
Add to Home Screen (see above) for automatic fullscreen

### Guided Access (Lock to Dashboard)
1. Settings → Accessibility → Guided Access → **On**
2. Open dashboard
3. Triple-click home button
4. Start Guided Access
5. iPad locked to dashboard only!

---

## 🌐 Accessing from Multiple Devices

The server can handle multiple connections:

- **iPad**: http://192.168.1.100:8888/
- **Phone**: Same URL, responsive layout
- **Desktop**: Full desktop view
- **Laptop**: Perfect for testing

Each device maintains its own theme preference via LocalStorage.

---

## 🔄 Updating

To update the dashboard:
```bash
# Backup your config
cp src/config.json src/config.json.backup

# Update index.html with new version
# (copy new file)

# Restart server
killall python3
python3 src/backend.py

# Hard refresh on iPad
# Safari: Hold refresh button → "Request Desktop Site"
```

---

## 📚 Documentation Index

| File | Purpose |
|------|---------|
| **QUICK_START.md** | This file - 5-minute setup |
| **README_v2.md** | Feature overview |
| **DEPLOYMENT.md** | Production deployment |
| **FEATURES.md** | Detailed feature docs |
| **TEST_REPORT.md** | Test results |
| **SUMMARY.md** | Project summary |

---

## 💡 Tips & Tricks

### Battery Life
- Dashboard pauses updates when Safari tab is hidden
- Uses minimal CPU (<1% idle)
- Network usage ~20KB/hour

### Performance
- Animations run at 60fps
- No lag or stutter on iPad Mini 2
- Instant theme switching

### Customization
- Change accent color in CSS variables (`:root`)
- Adjust update intervals in JavaScript
- Add more weather stats if needed
- Customize Persian text labels

---

## 🆘 Getting Help

1. Check **TEST_REPORT.md** for known issues
2. Review **DEPLOYMENT.md** troubleshooting section
3. Verify server logs: `journalctl -u ipad-dashboard`
4. Test APIs individually with curl

---

## ✅ Success Checklist

- [ ] Server running on port 8888
- [ ] iPad connected to same WiFi
- [ ] Dashboard loads in Safari
- [ ] Clock updates every second
- [ ] Weather data displays
- [ ] AQI badge shows color
- [ ] Sun position arc visible
- [ ] Theme toggle works
- [ ] Persian date displays
- [ ] Added to home screen (optional)
- [ ] Photos added (optional)
- [ ] PS5 configured (optional)

---

**Version**: 2.1.0  
**Setup Time**: ~5 minutes  
**Difficulty**: Beginner-friendly  
**Status**: Production ready ✅

**Enjoy your beautiful new iPad dashboard!** 🎉
