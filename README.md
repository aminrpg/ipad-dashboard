# iPad Dashboard v2.1.0 - Modular Widget Edition

Beautiful modular dashboard for iPad Mini 2 (iOS 12.5.8) with analog clock, weather widgets, and auto-sliding carousel.

## 🎉 What's New in v2.1.0

### Analog Clock Widget
- 180×180px compact widget in top-left corner
- Circular clock face with hour/minute/second hands
- Digital time display (HH:MM:SS)
- Persian Jalali date support
- Smooth animations with glassmorphism

### Modular Weather Widgets
Split into 4 focused, compact widgets:

1. **Temperature Widget (200px)** - Large temp display (48px), weather icon, description, location
2. **AQI Widget (180px)** - Color-coded air quality badge, PM2.5/PM10 values
3. **Sun Widget (200px)** - Sunrise/sunset times, mini sun arc, UV index
4. **Stats Widget (220px)** - 2×2 grid: feels like, humidity, wind, pressure

### New Layout
```
┌────────────────────────────────────────────┐
│ [Clock Widget]  [Carousel: PS5/Pi/Photos] │
├────────┬────────┬────────┬────────────────┤
│  Temp  │  AQI   │  Sun   │     Stats      │
│ Widget │ Widget │ Widget │   (2×2 grid)   │
└────────┴────────┴────────┴────────────────┘
     1024×768 (iPad Mini 2)
```

## ✨ Features

✅ **Analog Clock Widget** - Compact, beautiful, with Persian date  
✅ **4 Weather Widgets** - Temperature, AQI, Sun, Stats  
✅ **Auto-sliding Carousel** - PS5, Raspberry Pi, Photos (10s rotation)  
✅ **PS5 Conditional Display** - Shows only when playing  
✅ **Dark/Light Themes** - Persistent theme toggle  
✅ **ES5 Compatible** - Works on iOS 12.5.8  
✅ **Responsive** - Optimized for iPad Mini 2 (1024×768)  
✅ **Real-time Updates** - Live weather, system stats, photos  

## 🚀 Quick Start

```bash
# Download latest release
wget https://github.com/aminrpg/ipad-dashboard/releases/download/v2.1.0/ipad-dashboard.tar.gz

# Extract
mkdir ipad-dashboard
tar xzf ipad-dashboard.tar.gz -C ipad-dashboard

# Start server
cd ipad-dashboard/scripts
./start.sh

# Open on iPad
# Safari → http://[PI-IP]:8888/
```

## 🔄 Carousel Logic

| PS5 Status | Carousel Slides    | First Slide | Indicators |
|------------|-------------------|-------------|-----------|
| offline    | Pi, Photos        | Pi 🍓       | ● ○       |
| online     | Pi, Photos        | Pi 🍓       | ● ○       |
| **playing**| **PS5, Pi, Photos**| **PS5 🎮** | **● ○ ○** |

**Dynamic behavior:**
- PS5 status checked every 30 seconds
- Carousel rebuilds automatically when status changes
- PS5 always appears first when in rotation

## 📂 Project Structure

```
ipad-dashboard/
├── src/
│   ├── index.html          # Main dashboard (ES5, 2500 lines)
│   ├── backend.py          # Flask API server
│   ├── weather_api_v2.py   # Weather data fetcher
│   ├── psn_api.py          # PS5 status checker
│   └── photos/             # Photo slideshow directory
├── scripts/
│   ├── start.sh            # Quick start script
│   ├── setup.sh            # Full installation
│   └── install_dependencies.sh
├── README.md               # This file
├── CHANGELOG.md            # Version history
└── QUICK-START.md          # 3-step guide
```

## 🛠️ API Requirements

Backend provides these endpoints:

```
GET /api/weather       # Weather data (current, sun, AQI)
GET /api/ps5-status    # PS5 status (playing/online/offline)
GET /api/pi-status     # Raspberry Pi system stats
GET /api/photos        # List of photo filenames
GET /photos/{file}     # Serve individual photos
```

## 🎮 PS5 Integration

Dashboard automatically detects PS5 activity:

```json
{
  "status": "playing",
  "game": "Spider-Man 2",
  "last_online": "Just now"
}
```

- `status === 'playing'` → PS5 widget appears first in carousel
- `status !== 'playing'` → PS5 widget hidden

## 📋 Changelog

### v2.1.0 (Latest - 2026-12-25)
- ✨ Added analog clock widget with Persian date
- ✨ Split weather into 4 modular widgets (Temp, AQI, Sun, Stats)
- 📐 New two-row layout for better space utilization
- 🎨 Improved visual hierarchy and organization
- 🔧 Freed ~824×86px for future expansions

### v2.0.0 (2026-12-24)
- 🎨 No-scroll carousel layout
- 🎮 Conditional PS5 widget (only when playing)
- 🔄 Auto-sliding carousel every 10 seconds
- 🌓 Dark/Light theme toggle
- 📸 Photos with Ken Burns effect + controls
- 🍓 Enhanced Raspberry Pi stats with progress bars
- ☀️ Larger sun arc with animations

## 🧪 Testing

```bash
# 1. Check APIs
curl http://[PI-IP]:8888/api/weather
curl http://[PI-IP]:8888/api/ps5-status
curl http://[PI-IP]:8888/api/pi-status

# 2. Verify widgets load
# Open Safari DevTools → Console
# Should see no errors

# 3. Test carousel
# PS5 should appear/disappear based on playing status
# Carousel should auto-advance every 10 seconds
```

## 📱 iPad Mini 2 Compatibility

- **Screen:** 1024×768px
- **iOS:** 12.5.8
- **Safari:** Legacy WebKit
- **JavaScript:** ES5 only (no arrow functions, const/let, template literals)
- **CSS:** Webkit prefixes required

## 🎨 Customization

Edit `src/index.html`:

```javascript
// Refresh intervals (milliseconds)
var REFRESH_INTERVALS = {
    clock: 1000,          // Clock update
    weather: 300000,      // Weather refresh (5 min)
    piStatus: 30000,      // Pi stats (30 sec)
    ps5Status: 30000,     // PS5 check (30 sec)
    photos: 5000,         // Photo slideshow (5 sec)
    carousel: 10000       // Carousel advance (10 sec)
};
```

## 🐛 Troubleshooting

**Carousel doesn't advance:**
- Check console for errors
- Verify `carouselSlides.length > 1`

**PS5 doesn't appear:**
- Check API: `curl http://[IP]:8888/api/ps5-status`
- Verify response has `"status": "playing"`
- Wait 30 seconds for status check

**Weather widgets empty:**
- Check API: `curl http://[IP]:8888/api/weather`
- Verify response structure matches expected format
- Check browser console for errors

**Clock not updating:**
- Check JavaScript console for errors
- Verify `updateClock()` is running every second

## 📚 Documentation

- **[CHANGELOG.md](CHANGELOG.md)** - Complete version history
- **[QUICK-START.md](QUICK-START.md)** - Get running in 3 steps
- **[WIDGET_BREAKDOWN_SUMMARY.md](WIDGET_BREAKDOWN_SUMMARY.md)** - Widget architecture

## 🔒 Security Note

This dashboard uses `innerHTML` for rendering API responses from a trusted local backend. If exposing to untrusted sources, implement DOMPurify or switch to safe DOM methods.

## 🎯 Design Goals Achieved

✅ **Modular widgets** - Easy to maintain and extend  
✅ **No vertical scrolling** - Fits 1024×768 viewport  
✅ **Auto-sliding carousel** - Configurable intervals  
✅ **PS5 conditional logic** - Shows only when playing  
✅ **ES5 compatibility** - Works on iOS 12.5.8  
✅ **Responsive design** - Adapts to iPad Mini 2  
✅ **Glassmorphism UI** - Modern, beautiful styling  
✅ **Real-time data** - Live updates via fetch API  

## 📊 Technical Stack

- **Frontend:** HTML5, CSS3 (ES5 JavaScript)
- **Backend:** Python 3 + Flask
- **APIs:** Weather, PS5 (PSN), Raspberry Pi system
- **Target:** iPad Mini 2 (1024×768, iOS 12.5.8)
- **Styling:** Glassmorphism, CSS Grid, Flexbox

## 📄 License

MIT License - Use freely for personal or commercial projects.

---

**Built for iPad Mini 2 • iOS 12.5.8 • 1024×768 • ES5 JavaScript**

**Repository:** https://github.com/aminrpg/ipad-dashboard  
**Latest Release:** https://github.com/aminrpg/ipad-dashboard/releases/tag/v2.1.0

For questions or issues, see troubleshooting section above.
