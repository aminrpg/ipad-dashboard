# Testing Guide for Redesigned iPad Dashboard

> **Historical v2.0 testing guide.** The carousel, port and layout scenarios below do not describe v2.2. For the current fixture-based regression, status limitations and outstanding iPad/Safari testing, see [README.md](README.md#verification).

## Quick Test Checklist

### 1. Visual Layout Test
Open `src/index.html` on iPad Mini 2 (1024x768) and verify:

- [ ] No vertical scroll bar appears
- [ ] Header + Clock + Two-column layout fits in viewport
- [ ] Left column: Weather card (48% width)
- [ ] Right column: Carousel container (52% width)
- [ ] Clock shows current time and updates every second
- [ ] Both Persian and English dates display

### 2. Weather Widget Test
- [ ] Weather data loads and displays
- [ ] Temperature, icon, and AQI badge visible
- [ ] Sun position arc animates correctly
- [ ] 6 stat items display in 2-column grid
- [ ] All text is readable (not too small)

### 3. Carousel Basic Function
- [ ] Carousel dots appear at bottom
- [ ] Active dot is highlighted and elongated
- [ ] Slides auto-advance every 10 seconds
- [ ] Fade transition is smooth (0.5s)
- [ ] Clicking dots jumps to that slide

### 4. PS5 Conditional Logic Test

**Scenario A: PS5 is NOT playing**
1. Set API to return `{ "status": "offline" }` or `{ "status": "online" }`
2. Verify carousel shows only 2 slides:
   - Slide 1: Raspberry Pi (🍓)
   - Slide 2: Photos (📸)
3. Verify 2 dots appear in indicator

**Scenario B: PS5 IS playing**
1. Set API to return `{ "status": "playing", "game": "Spider-Man 2" }`
2. Wait up to 30 seconds (or reload page)
3. Verify carousel rebuilds with 3 slides:
   - Slide 1: PS5 (🎮) - **MUST BE FIRST**
   - Slide 2: Raspberry Pi (🍓)
   - Slide 3: Photos (📸)
4. Verify 3 dots appear in indicator
5. Verify PS5 card shows "در حال بازی" status and game title

**Scenario C: PS5 status changes during session**
1. Start with PS5 offline (2 slides)
2. After 30 seconds, change API to return playing
3. Verify carousel automatically rebuilds to 3 slides
4. Verify PS5 appears as first slide
5. Change back to offline
6. Verify carousel rebuilds back to 2 slides

### 5. Photo Slideshow Test
- [ ] Photos load in the Photos carousel slide
- [ ] Photos auto-advance every 5 seconds
- [ ] Photo transitions are smooth
- [ ] Photos fill the container properly

### 6. Raspberry Pi Widget Test
- [ ] Pi status displays (online/offline indicator)
- [ ] CPU temp, usage, RAM, disk stats show when online
- [ ] Data updates every 30 seconds

### 7. Theme Toggle Test
- [ ] Click theme button in header
- [ ] Dashboard switches between dark/light mode
- [ ] All colors/contrasts remain readable
- [ ] Theme preference persists on reload

### 8. Browser Compatibility Test (iOS 12.5.8)
On iPad Mini 2 running iOS 12.5.8:
- [ ] Page loads without JavaScript errors
- [ ] All features work (carousel, fetch, timers)
- [ ] CSS flexbox layout renders correctly
- [ ] No ES6 syntax errors in console

### 9. Performance Test
- [ ] Page loads quickly
- [ ] Carousel transitions don't lag
- [ ] No memory leaks after 1+ hour
- [ ] API calls don't pile up

### 10. Edge Cases
- [ ] What if weather API fails? (Should show error message)
- [ ] What if photos API returns empty array? (Should show "no photos" message)
- [ ] What if all APIs fail? (Each widget shows individual error)
- [ ] What if tab is hidden then visible again? (Should resume properly)

## Mock API Server for Testing

Create a simple test server:

```javascript
// test-server.js (Node.js)
var http = require('http');
var fs = require('fs');

var ps5Playing = false; // Toggle this for testing

http.createServer(function(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Content-Type', 'application/json');
  
  if (req.url === '/api/weather') {
    res.end(JSON.stringify({
      status: 'success',
      current: {
        temperature: 22.5,
        feels_like: 21.0,
        humidity: 45,
        wind_speed: 3.2,
        pressure: 1013,
        description: 'آسمان صاف',
        icon: '☀️'
      },
      sun: {
        sunrise: new Date(Date.now() - 3600000 * 2).toISOString(),
        sunset: new Date(Date.now() + 3600000 * 6).toISOString(),
        uv_index: 5.2
      },
      air_quality: {
        aqi: 42,
        pm25: 12.3,
        pm10: 23.4,
        level: { level: 'خوب', color: '#00d26a' }
      },
      location: { city: 'Tehran' }
    }));
  }
  else if (req.url === '/api/ps5-status') {
    if (ps5Playing) {
      res.end(JSON.stringify({
        status: 'playing',
        game: 'Spider-Man 2',
        last_online: '2 دقیقه پیش'
      }));
    } else {
      res.end(JSON.stringify({
        status: 'offline',
        last_online: '1 ساعت پیش'
      }));
    }
  }
  else if (req.url === '/api/pi-status') {
    res.end(JSON.stringify({
      status: 'online',
      cpu_temp: '45.2',
      cpu_usage: 23,
      memory_usage: '1.2GB / 4GB',
      disk_usage: '45GB / 128GB'
    }));
  }
  else if (req.url === '/api/photos') {
    res.end(JSON.stringify({
      photos: ['photo1.jpg', 'photo2.jpg', 'photo3.jpg']
    }));
  }
  else if (req.url.startsWith('/photos/')) {
    res.setHeader('Content-Type', 'image/jpeg');
    // Serve a placeholder or real image
    res.end();
  }
  else {
    res.statusCode = 404;
    res.end('Not found');
  }
}).listen(3000);

console.log('Test server running on http://localhost:3000');
console.log('Toggle ps5Playing variable to test PS5 conditional logic');
```

Run: `node test-server.js`

## Expected Behavior Summary

| PS5 Status | Carousel Slides | First Slide | Dot Count |
|------------|----------------|-------------|-----------|
| offline    | Pi, Photos     | Pi 🍓       | 2         |
| online     | Pi, Photos     | Pi 🍓       | 2         |
| playing    | PS5, Pi, Photos| PS5 🎮      | 3         |

## Success Criteria

✅ Dashboard fits in 1024x768 without scrolling  
✅ Carousel auto-advances every 10 seconds  
✅ PS5 only appears when playing  
✅ PS5 is first slide when active  
✅ Smooth fade transitions  
✅ Works on iOS 12.5.8 (iPad Mini 2)  
✅ Theme toggle works  
✅ All APIs integrated correctly  

## Troubleshooting

**Problem: Carousel doesn't auto-advance**
- Check browser console for JavaScript errors
- Verify `carouselTimer` is being set
- Check if `carouselSlides.length > 1`

**Problem: PS5 doesn't appear when playing**
- Check API returns `{ "status": "playing" }`
- Wait 30 seconds for status check
- Check `ps5IsPlaying` variable in console

**Problem: Layout scrolls on iPad**
- Check viewport meta tag is present
- Verify container has `overflow: hidden`
- Check total height doesn't exceed 768px

**Problem: ES6 errors on iOS 12**
- Check Safari console for specific error
- Verify no const/let/arrow functions in code
- Use only ES5 compatible syntax
