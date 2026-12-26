# Quick Start Guide

> **Historical v2.0/v2.1 guide — not current instructions.** Port 5000 and the carousel instructions below do not describe v2.2. See [README.md](README.md) for the current local source, port 8888, and safe operation. The default backend cannot detect gameplay. Do not use a legacy updater.

## 🚀 Get Dashboard Running in 3 Steps

### Step 1: Start the Backend Server
```bash
cd /opt/data/cache/scratch/ipad-dashboard-repo/src
python3 backend.py
```

Expected output:
```
 * Running on http://0.0.0.0:5000
 * Dashboard available at: http://your-ip:5000
```

### Step 2: Open Dashboard on iPad Mini 2
1. Open Safari on iPad
2. Navigate to: `http://your-server-ip:5000`
3. Add to Home Screen for fullscreen experience

### Step 3: Verify Carousel Behavior

**Test PS5 Conditional Display:**
1. When PS5 is NOT playing → Carousel shows 2 slides (Pi, Photos)
2. When PS5 IS playing → Carousel shows 3 slides (PS5, Pi, Photos)
3. PS5 slide appears FIRST when playing

---

## 📋 What to Expect

### Visual Layout
```
┌─────────────────────────────────────────────────────┐
│ iPad Dashboard v2.1.0                          🌙   │ ← Header
├─────────────────────────────────────────────────────┤
│                    12:34:56                         │ ← Clock
│         Friday, January 5, 2026                     │
├──────────────────────┬──────────────────────────────┤
│                      │                              │
│   Weather Widget     │    Carousel Container        │
│   (48% width)        │    (52% width)               │
│   Always Visible     │    Auto-sliding              │
│                      │                              │
│   • Temperature      │    Active Slide:             │
│   • AQI Badge        │    ┌──────────────────────┐  │
│   • Sun Arc          │    │  PS5 (when playing)  │  │
│   • 6 Stats          │    │  or Pi Stats         │  │
│                      │    │  or Photos           │  │
│                      │    └──────────────────────┘  │
│                      │         ● ● ○               │ ← Dots
├──────────────────────┴──────────────────────────────┤
│                   No Scroll Needed                  │
└─────────────────────────────────────────────────────┘
      1024px × 768px viewport (iPad Mini 2)
```

### Carousel Behavior

**Scenario 1: PS5 Offline or Online (not playing)**
- Slides: `[Pi, Photos]`
- Dots: `● ○`
- Rotation: Pi → Photos → Pi → ...
- Interval: 10 seconds

**Scenario 2: PS5 Playing**
- Slides: `[PS5, Pi, Photos]`
- Dots: `● ○ ○`
- Rotation: PS5 → Pi → Photos → PS5 → ...
- Interval: 10 seconds

**Scenario 3: PS5 Starts Playing Mid-Session**
- Initial: 2 slides (Pi, Photos)
- After 30s: PS5 status check detects "playing"
- Carousel automatically rebuilds with 3 slides
- PS5 becomes first slide

---

## 🔧 Configuration

### API Endpoints (backend must provide)
```
GET /api/weather        → Weather data with current, sun, AQI
GET /api/ps5-status     → { status: 'playing'|'online'|'offline', game, last_online }
GET /api/pi-status      → Raspberry Pi system stats
GET /api/photos         → List of photo filenames
GET /photos/{filename}  → Serve photo image
```

### Timers
```javascript
Clock:    1 second
Weather:  5 minutes (300s)
PS5:      30 seconds
Pi:       30 seconds
Carousel: 10 seconds
Photos:   5 seconds
```

### Theme
- Default: Dark mode
- Toggle: Click 🌙/☀️ button in header
- Persists: localStorage

---

## ✅ Verification Checklist

After opening dashboard, verify:

- [ ] No scrollbar appears
- [ ] Clock ticks every second
- [ ] Weather card loads on left
- [ ] Carousel container on right
- [ ] Carousel dots visible at bottom
- [ ] Active dot is elongated and bright
- [ ] Slides fade in/out smoothly
- [ ] Clicking dots changes slide
- [ ] Auto-advance works (10s)

**PS5 Specific:**
- [ ] Check current PS5 status in backend
- [ ] If NOT playing: only 2 dots appear
- [ ] If playing: 3 dots appear
- [ ] If playing: first slide is PS5
- [ ] Game title displays when playing

---

## 🐛 Troubleshooting

### Dashboard doesn't load
```bash
# Check backend is running
curl http://localhost:5000/api/weather

# Check iPad can reach server
# On iPad Safari, navigate to: http://server-ip:5000
```

### Carousel doesn't auto-advance
1. Open Safari Developer Console (connect iPad to Mac)
2. Check for JavaScript errors
3. Verify: `carouselTimer` is not null
4. Verify: `carouselSlides.length > 1`

### PS5 doesn't appear when playing
1. Check API response: `curl http://server-ip:5000/api/ps5-status`
2. Verify response has `"status": "playing"`
3. Wait 30 seconds for next status check
4. Check browser console: `ps5IsPlaying` should be `true`

### Layout scrolls on iPad
1. Viewport meta tag present: `width=device-width, initial-scale=1.0`
2. Body CSS: `overflow: hidden`
3. Container CSS: `height: 100vh`
4. Check if content exceeds 768px

### ES6 errors on iOS 12.5.8
- Dashboard uses only ES5 JavaScript
- If errors occur, check Safari console
- Verify no `const`, `let`, `=>`, or `` ` `` in code

---

## 📱 iPad Setup Tips

### Fullscreen Mode
1. Open dashboard in Safari
2. Tap Share button
3. Select "Add to Home Screen"
4. Launch from home screen for fullscreen

### Prevent Sleep
```
Settings → Display & Brightness → Auto-Lock → Never
```

### Guided Access (Kiosk Mode)
1. Settings → Accessibility → Guided Access → Enable
2. Open dashboard fullscreen
3. Triple-click Home button
4. iPad locked to dashboard app

---

## 📊 Monitoring

### Check Dashboard Health
```bash
# API responses
curl http://server-ip:5000/api/weather | jq
curl http://server-ip:5000/api/ps5-status | jq
curl http://server-ip:5000/api/pi-status | jq
curl http://server-ip:5000/api/photos | jq
```

### Browser Console Commands
```javascript
// Check carousel state
console.log('Slides:', carouselSlides);
console.log('Current:', currentSlideIndex);
console.log('PS5 playing:', ps5IsPlaying);

// Force rebuild
buildCarousel();

// Jump to slide
goToSlide(0);  // First slide
goToSlide(1);  // Second slide
```

---

## 🎯 Success Indicators

Your dashboard is working correctly when:

✅ No scrolling needed on iPad Mini 2  
✅ Carousel auto-rotates every 10 seconds  
✅ PS5 appears only when playing  
✅ PS5 is always first slide when present  
✅ Transitions are smooth (no jank)  
✅ Theme toggle works  
✅ All APIs respond within 2 seconds  
✅ Dashboard runs stable for 24+ hours  

---

## 📚 More Documentation

- `REDESIGN-SUMMARY.md` - What changed from original
- `TESTING-GUIDE.md` - Comprehensive test scenarios
- `IMPLEMENTATION-NOTES.md` - Technical deep dive
- `src/index.html` - Main dashboard file (40KB, 1163 lines)

---

## 🆘 Support

If issues persist:
1. Check backend logs for API errors
2. Check Safari console for JavaScript errors
3. Verify network connectivity between iPad and server
4. Test APIs individually with curl
5. Try a simple page refresh (pull down in Safari)

**Last resort:** Reload backend and hard refresh dashboard (Cmd+Shift+R on Mac, or clear Safari cache)
