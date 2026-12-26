# iPad Dashboard v2.1.0 - Feature Documentation

> **Historical v2.1 feature documentation.** See [the current README](../README.md) for local v2.2 behavior; layout, carousel, units, timing and compatibility claims below may be outdated.

## User Interface Features

### 1. Theme System

**Dark Mode (Default)**
- Background: `#08090a` (near-black with subtle blue tint)
- Text: `#f7f8f8` (soft white)
- Cards: `rgba(255, 255, 255, 0.05)` with glassmorphism
- Accent: `#5e6ad2` (periwinkle blue)

**Light Mode**
- Background: `#f7f8f8` (soft white)
- Text: `#08090a` (near-black)
- Cards: `rgba(255, 255, 255, 0.9)` with subtle shadows
- Accent: `#5e6ad2` (same periwinkle)

**Toggle Behavior**
- One-click theme switch
- 0.4s smooth transitions
- LocalStorage persistence
- Icon changes: 🌙 (dark) ↔ ☀️ (light)
- Affects all UI elements simultaneously

### 2. Clock Display

**Time Component**
- Large 96px font size
- 24-hour format (HH:MM:SS)
- Updates every 1 second
- Gradient text effect using accent colors
- Bold 700 weight, -3px letter spacing

**Date Component**
- Persian (Solar Hijri) calendar
- Full format: "روز هفته، ماه روز، سال"
- 18px font, medium gray color
- Auto-updates with clock

**Visual Design**
- Centered on screen
- Gradient text: Linear gradient from `#5e6ad2` to `#4c5bc4`
- Prominent focal point
- Readable from 2+ meters away

### 3. Weather Widget

#### Current Conditions
- **Temperature**: Large display (72px) with degree symbol
- **Description**: Persian weather text (e.g., "آسمان صاف")
- **Location**: City name with 📍 emoji
- **Weather Icon**: Large emoji (80px) with shadow effect

#### Air Quality Index (AQI)
- **Badge Design**: Rounded pill shape
- **Color Coding**:
  - Green (#00e400): Good (0-50)
  - Yellow (#ffff00): Moderate (51-100)
  - Orange (#ff7e00): Unhealthy for Sensitive (101-150)
  - Red (#ff0000): Unhealthy (151-200)
  - Purple (#8f3f97): Very Unhealthy (201-300)
  - Maroon (#7e0023): Hazardous (301+)
- **Display**: "AQI [number] • [level]" in Persian

#### Sun Position Arc
- **Visual**: Semi-circular arc showing sun's journey
- **Indicator**: Animated emoji ☀️ positioned along arc
- **Calculation**: Real-time position based on sunrise/sunset
- **Display Range**: 0% (sunrise) to 100% (sunset)
- **Labels**: 
  - Left: 🌅 Sunrise time (HH:MM)
  - Center: UV Index value
  - Right: 🌇 Sunset time (HH:MM)
- **Animation**: Smooth 0.5s transitions

#### Detailed Statistics
6-panel grid showing:
1. **Feels Like**: Perceived temperature (°C)
2. **Humidity**: Percentage (%)
3. **Wind Speed**: Meters per second (m/s)
4. **Pressure**: Hectopascals (hPa)
5. **PM2.5**: Particulate matter (µg/m³)
6. **Additional**: Can show precipitation, wind direction, etc.

**Stat Panel Design**:
- Dark background card
- Label: 12px gray text
- Value: 20px bold white text
- Border: 1px subtle border
- 16px padding

#### Update Behavior
- Fetches data every 5 minutes (300,000ms)
- Loading state: Spinner with "در حال بارگذاری..."
- Error state: Red error message with retry
- Success state: Smooth fade-in transition

### 4. Raspberry Pi Monitor

**Status Display**
- **Online Indicator**: Green dot (8px circle with glow)
- **Offline Indicator**: Red dot (no glow)

**Metrics Shown** (when online):
- CPU Temperature (°C)
- CPU Usage (%)
- RAM Usage (%)
- Disk Usage (%)
- Uptime (human readable)

**Update Interval**: 30 seconds
**Visual**: Row-based layout with label/value pairs

### 5. PlayStation 5 Status

**Connection Status**
- **Online**: Green dot + "آنلاین"
- **Offline**: Red dot + "آفلاین"
- **Unknown**: Gray + "نامشخص" (no config)

**Additional Info** (when online):
- Current game playing
- Last online time
- IP address (optional)

**Detection Method**:
- Network ping to configured IP
- 1-second timeout
- 30-second refresh interval

### 6. Photo Slideshow

**Container**
- 400px height
- Rounded corners (12px)
- Dark background
- Overflow hidden

**Transitions**
- Fade effect (1s duration)
- Automatic cycling every 5 seconds
- Smooth opacity 0 → 1
- No jarring jumps

**Image Handling**
- Object-fit: cover (fills container)
- Maintains aspect ratio
- Centered positioning
- Lazy loading

**Supported Formats**
- JPEG / JPG
- PNG
- GIF (static and animated)

**Empty State**
- Shows: "هیچ عکسی یافت نشد"
- Loading state before fetch complete

## Technical Implementation Details

### CSS Architecture

**Glassmorphism Effect**
```css
backdrop-filter: blur(20px);
-webkit-backdrop-filter: blur(20px);
background: rgba(255, 255, 255, 0.05);
border: 1px solid rgba(255, 255, 255, 0.1);
```

**Gradient Overlays**
- Cards have `::before` pseudo-element
- Gradient activates on hover
- Smooth opacity transition
- Non-interactive (pointer-events: none)

**Responsive Flexbox**
- No CSS Grid (iOS 12 compatibility)
- Flex-wrap for card layout
- Min-width constraints prevent crushing
- Mobile breakpoint at 768px

### JavaScript Architecture

**ES5 Compliance**
- No arrow functions: Use `function() {}`
- No const/let: Use `var`
- No template literals: Use string concatenation
- No destructuring: Explicit property access
- No spread operator: Use loops/concat
- No default parameters: Manual checking

**API Communication**
```javascript
// Fetch pattern (ES5)
fetch(API_BASE + '/api/weather')
    .then(function(response) {
        if (!response.ok) throw new Error('API error');
        return response.json();
    })
    .then(function(data) {
        renderWeather(data);
    })
    .catch(function(error) {
        showError(error.message);
    });
```

**State Management**
- Global variables for state
- No React/Vue frameworks
- Direct DOM manipulation
- LocalStorage for persistence

**Update Timers**
```javascript
var REFRESH_INTERVALS = {
    clock: 1000,        // 1 second
    weather: 300000,    // 5 minutes
    piStatus: 30000,    // 30 seconds
    ps5Status: 30000,   // 30 seconds
    photos: 5000        // 5 seconds
};
```

**Visibility Optimization**
- Pauses updates when tab hidden
- Resumes when tab becomes visible
- Saves battery on iPad
- Uses `visibilitychange` event

### Performance Characteristics

**Initial Load**
- HTML: 33KB (gzip: ~8KB)
- Font: Vazirmatn from CDN (cached)
- No JavaScript frameworks
- No external CSS libraries
- Total: <50KB initial payload

**Runtime Performance**
- Clock: Minimal CPU (1 DOM update/sec)
- Weather: Negligible (1 fetch/5min)
- Status: Light network polling
- Photos: CSS transitions (GPU accelerated)

**Memory Footprint**
- No memory leaks (proper cleanup)
- Timers cleared on visibility change
- No accumulating event listeners
- Photo slides reused (no accumulation)

**Network Usage**
- Weather: ~2KB per request
- Pi Status: ~200B per request
- PS5 Status: ~100B per request
- Photos list: <1KB per request
- Total: ~20KB per hour (excluding photos)

## Accessibility Features

**RTL Support**
- `dir="rtl"` on HTML element
- Text alignment follows direction
- Icon positioning flipped
- Natural Persian reading flow

**Semantic HTML**
- Proper heading hierarchy
- Button elements for interactions
- Alt text for images
- ARIA labels where needed

**Visual Accessibility**
- High contrast ratios (WCAG AA)
- Large touch targets (48px minimum)
- Clear visual feedback on interactions
- Color not sole indicator (icons + text)

**Keyboard Navigation**
- Tab order follows visual flow
- Focus states visible
- Spacebar/Enter activate buttons
- No keyboard traps

## Browser Compatibility

**Tested Browsers**
- ✅ Safari iOS 12.5.8
- ✅ Chrome (desktop, testing)
- ✅ Firefox (desktop, testing)
- ✅ Safari macOS (testing)

**CSS Features Used**
- Flexbox (iOS 9+)
- CSS Variables (iOS 9.3+)
- Transitions (iOS 3.2+)
- Border-radius (iOS 3+)
- Box-shadow (iOS 3+)
- backdrop-filter (iOS 9+, with fallback)

**CSS Features Avoided**
- CSS Grid (iOS 10.3+, skipped for iOS 12)
- Clamp() (iOS 13.4+)
- Min/max (limited support)
- Custom properties in calc() (buggy)

**JavaScript Features Used**
- ES5 syntax (iOS 6+)
- JSON.parse/stringify (iOS 3+)
- LocalStorage (iOS 4+)
- Fetch API (iOS 10.3+, with fallback)
- Promise (iOS 8+, with fallback)

**JavaScript Features Avoided**
- Arrow functions (ES6)
- const/let (ES6)
- Template literals (ES6)
- Destructuring (ES6)
- Spread operator (ES6)
- async/await (ES8)
- Optional chaining (ES2020)

## Design Inspiration

**Linear App**
- Dark precision aesthetic
- Subtle borders and shadows
- Clean typography
- Minimal color palette
- Focus on content

**Stripe**
- Elegant gradients
- Smooth animations
- Professional polish
- Modern card layouts
- Sophisticated color use

**Apple iOS**
- Glassmorphism effects
- System font integration
- Native feel
- Gesture-friendly
- Touch-optimized

## Future Enhancement Ideas

**Potential Features**
- [ ] Multiple city weather
- [ ] Weather alerts/notifications
- [ ] Custom card arrangement
- [ ] More system metrics (network, temperature)
- [ ] Spotify/Apple Music integration
- [ ] Calendar events display
- [ ] RSS feed reader
- [ ] Stock ticker
- [ ] Cryptocurrency prices
- [ ] Home automation controls

**Technical Improvements**
- [ ] Service Worker for offline support
- [ ] Web App Manifest
- [ ] Push notifications
- [ ] WebSocket for real-time updates
- [ ] GraphQL API
- [ ] User authentication
- [ ] Multi-user support
- [ ] Cloud sync

**UI Enhancements**
- [ ] More themes (Nord, Dracula, etc.)
- [ ] Custom accent color picker
- [ ] Font size adjustment
- [ ] Layout customization
- [ ] Widget drag-and-drop
- [ ] Animated backgrounds
- [ ] Particle effects
- [ ] Custom widgets

---

**Version**: 2.1.0  
**Last Updated**: December 25, 2026  
**Lines of Code**: 969 (HTML+CSS+JS)  
**File Size**: 33KB uncompressed
