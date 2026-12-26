# iPad Dashboard v2.1.0

> **Historical v2.1 feature overview.** See [the current README](../README.md) for local v2.2 layout, setup, backend limitations, verification and update safety. The details and compatibility claims below may not apply to the current source.

Modern dark/light mode dashboard for iPad with weather, system monitoring, and photo slideshow.

## Features

✨ **Design**
- Dark mode by default with smooth theme toggle
- Inspired by Linear (dark precision) + Stripe (elegant gradients)
- Glassmorphism cards with blur effects
- Smooth animations and transitions
- Persian/English bilingual support

📊 **Dashboard Components**
- Large centered clock with Persian date
- Weather widget with:
  - Current temperature and conditions
  - AQI (Air Quality Index) color-coded badge
  - Animated sun position arc
  - Detailed stats (humidity, wind, pressure, PM2.5)
- Raspberry Pi system monitoring
- PlayStation 5 network status
- Photo slideshow with fade transitions

🎨 **Color Scheme**
- Dark mode: `#08090a` background, `#f7f8f8` text, `#5e6ad2` accent
- Light mode: `#f7f8f8` background, `#08090a` text, `#5e6ad2` accent
- Smooth 0.4s transitions between themes

## Technical Details

**Compatibility**
- ES5 JavaScript only (no arrow functions, const, let, template literals)
- iOS 12.5.8 compatible CSS (no CSS Grid, limited flexbox)
- Works on iPad Mini 2 (1024x768) and newer
- No polyfills needed - native backward compatibility

**Architecture**
- Single HTML file with inline CSS and JavaScript
- Responsive flexbox layout
- Real-time API updates with configurable intervals
- LocalStorage for theme persistence

**API Endpoints**
- `GET /api/weather` - Weather with AQI and sun position
- `GET /api/pi-status` - Raspberry Pi system stats
- `GET /api/ps5-status` - PS5 network presence
- `GET /api/photos` - Photo list for slideshow

## Usage

1. Start the backend server:
   ```bash
   cd src
   python3 backend.py
   ```

2. Open in iPad browser:
   ```
   http://<server-ip>:8888/
   ```

3. The dashboard will:
   - Auto-fetch weather data every 5 minutes
   - Update Pi/PS5 status every 30 seconds
   - Cycle through photos every 5 seconds
   - Remember your theme preference

## File Structure

```
src/
├── index.html          # Main dashboard (33KB, 969 lines)
├── backend.py             # Python HTTP server
├── weather_api_v2.py      # Weather API with AQI
├── config.json            # Configuration
└── photos/                # Photo slideshow directory
```

## Browser Testing Results

✅ **Verified Working:**
- Theme toggle (dark ↔ light)
- Clock updates every second
- Weather data loads with AQI badge
- Sun position animated arc (75.5% at test time)
- Raspberry Pi status display
- PS5 status monitoring
- Photo slideshow container
- Persian date formatting
- LocalStorage theme persistence

## Security Notes

The dashboard uses `innerHTML` for rendering API responses. In production:
- Sanitize all API responses before rendering
- Use textContent for plain text
- Consider DOMPurify for HTML content
- Current implementation assumes trusted backend

## Performance

- Initial load: ~33KB (single file, no external dependencies except font)
- Font: Vazirmatn from CDN
- Update intervals optimized for battery life
- Pauses updates when tab is hidden

## Credits

Design inspiration: Linear, Stripe
Font: Vazirmatn by @rastikerdar
Version: 2.1.0
