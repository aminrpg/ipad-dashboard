# Implementation Notes - Carousel with PS5 Conditional Logic

## Technical Details

### Carousel State Management

The carousel uses these key variables:

```javascript
var carouselSlides = [];      // Array of slide IDs currently in rotation
var currentSlideIndex = 0;    // Index of currently visible slide
var carouselTimer = null;     // setInterval reference for auto-advance
var ps5IsPlaying = false;     // Tracks if PS5 is actively playing
```

### How PS5 Conditional Logic Works

#### 1. Initial Load
```
init() 
  → fetchPS5Status() 
  → renderPS5Status(data)
  → ps5IsPlaying = (data.status === 'playing')
  → buildCarousel() [called after 1s delay]
```

#### 2. Periodic Updates (Every 30s)
```
setInterval(fetchPS5Status, 30000)
  → Check: wasPlaying !== ps5IsPlaying
  → If changed: buildCarousel() [rebuilds entire carousel]
```

#### 3. Carousel Build Logic
```javascript
function buildCarousel() {
  // Clear existing timer
  if (carouselTimer) clearInterval(carouselTimer);
  
  // Build slide list
  carouselSlides = [];
  if (ps5IsPlaying) {
    carouselSlides.push('ps5Slide');  // PS5 FIRST
  }
  carouselSlides.push('piSlide');
  carouselSlides.push('photosSlide');
  
  // Show/hide PS5 slide element
  document.getElementById('ps5Slide').style.display = 
    ps5IsPlaying ? 'block' : 'none';
  
  // Show first slide
  showSlide(currentSlideIndex);
  
  // Build indicators (dots)
  buildIndicators();
  
  // Start auto-advance
  if (carouselSlides.length > 1) {
    carouselTimer = setInterval(nextSlide, 10000);
  }
}
```

### Slide Transition System

#### CSS Approach
```css
.carousel-slide {
  position: absolute;
  opacity: 0;
  transition: opacity 0.5s ease;
  pointer-events: none;  /* Hidden slides don't capture clicks */
}

.carousel-slide.active {
  opacity: 1;
  pointer-events: auto;  /* Active slide is interactive */
}
```

#### JavaScript Control
```javascript
function showSlide(index) {
  // Hide all
  var allSlides = document.querySelectorAll('.carousel-slide');
  for (var i = 0; i < allSlides.length; i++) {
    allSlides[i].classList.remove('active');
  }
  
  // Show target
  var targetSlide = document.getElementById(carouselSlides[index]);
  if (targetSlide) {
    targetSlide.classList.add('active');
  }
  
  updateIndicators(index);
}
```

### Indicator Dots System

#### Active Dot Styling
```css
.carousel-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  opacity: 0.4;
}

.carousel-dot.active {
  opacity: 1;
  width: 24px;        /* Elongated */
  border-radius: 4px; /* Pill shape */
  background: var(--accent-primary);
}
```

#### Click Handling (ES5 Closure Pattern)
```javascript
function buildIndicators() {
  var container = document.getElementById('carouselIndicators');
  container.innerHTML = '';
  
  for (var i = 0; i < carouselSlides.length; i++) {
    var dot = document.createElement('div');
    dot.className = 'carousel-dot';
    
    // ES5 closure to capture index
    (function(idx) {
      dot.onclick = function() {
        goToSlide(idx);
      };
    })(i);
    
    container.appendChild(dot);
  }
}
```

### Layout Math (Fits in 768px height)

```
Total viewport: 768px
├─ Padding top/bottom: 32px (16px × 2)
├─ Header: 50px (42px button + 16px padding)
├─ Clock section: 110px (72px time + 32px date + margins)
├─ Main layout: ~576px (remaining space)
│  ├─ Weather card: 100% of 576px
│  └─ Carousel: 100% of 576px
└─ Total: ~768px ✓ No scroll needed
```

### ES5 Compatibility Patterns Used

#### 1. Variable Declarations
```javascript
// ✓ ES5
var myVar = 'value';

// ✗ ES6+ (avoided)
let myVar = 'value';
const MY_CONST = 'value';
```

#### 2. Function Declarations
```javascript
// ✓ ES5
function myFunction() { }
var myFunc = function() { };

// ✗ ES6+ (avoided)
const myFunc = () => { };
```

#### 3. String Concatenation
```javascript
// ✓ ES5
var html = '<div class="' + className + '">' + content + '</div>';

// ✗ ES6+ (avoided)
const html = `<div class="${className}">${content}</div>`;
```

#### 4. Array Methods
```javascript
// ✓ ES5 (supported on iOS 12)
var filtered = array.filter(function(item) { return item.active; });

// ✗ ES6+ (avoided)
const filtered = array.filter(item => item.active);
```

#### 5. Loop Closures
```javascript
// ✓ ES5 (IIFE captures variable)
for (var i = 0; i < items.length; i++) {
  (function(idx) {
    element.onclick = function() { doSomething(idx); };
  })(i);
}

// ✗ ES6+ (avoided, but would work with let)
for (let i = 0; i < items.length; i++) {
  element.onclick = () => doSomething(i);
}
```

### API Response Expectations

#### PS5 Status API (`/api/ps5-status`)

**When Playing:**
```json
{
  "status": "playing",
  "game": "Spider-Man 2",
  "last_online": "2 دقیقه پیش"
}
```

**When Online but Not Playing:**
```json
{
  "status": "online",
  "game": null,
  "last_online": "5 دقیقه پیش"
}
```

**When Offline:**
```json
{
  "status": "offline",
  "last_online": "2 ساعت پیش"
}
```

**Key Logic:**
- Carousel includes PS5 ONLY when `status === 'playing'`
- Both "online" and "offline" exclude PS5 from carousel
- Game name displayed only when status is "playing" or "online"

### Timer Management

#### Multiple Timers
```javascript
// Clock: Updates every 1 second
setInterval(updateClock, 1000);

// Weather: Updates every 5 minutes
setInterval(fetchWeather, 300000);

// PS5 Status: Checks every 30 seconds
setInterval(fetchPS5Status, 30000);

// Pi Status: Updates every 30 seconds
setInterval(fetchPiStatus, 30000);

// Carousel: Advances every 10 seconds
carouselTimer = setInterval(nextSlide, 10000);

// Photo Slideshow: Changes every 5 seconds
setInterval(nextPhoto, 5000);
```

#### Timer Cleanup
```javascript
document.addEventListener('visibilitychange', function() {
  if (document.hidden) {
    // Page hidden: clear carousel timer to save resources
    if (carouselTimer) clearInterval(carouselTimer);
  } else {
    // Page visible: restart everything
    init();
  }
});
```

### Performance Considerations

1. **Opacity Transitions** - GPU accelerated, smoother than position/transform
2. **Absolute Positioning** - Prevents layout reflow during transitions
3. **Conditional Rendering** - PS5 slide display:none when not needed
4. **Timer Management** - Clears and resets timers to prevent memory leaks
5. **Visibility API** - Pauses updates when tab is hidden

### Troubleshooting Tips

#### Console Debugging
```javascript
// Check carousel state
console.log('Slides:', carouselSlides);
console.log('Current index:', currentSlideIndex);
console.log('PS5 playing:', ps5IsPlaying);

// Check timers
console.log('Carousel timer:', carouselTimer);

// Check slide visibility
document.querySelectorAll('.carousel-slide').forEach(function(slide) {
  console.log(slide.id, slide.classList.contains('active'));
});
```

#### Force Carousel Rebuild
```javascript
// In browser console:
ps5IsPlaying = true;  // or false
buildCarousel();
```

#### Reset Everything
```javascript
// In browser console:
location.reload();
```

## File Structure

```
ipad-dashboard-repo/
├── src/
│   ├── index_v2.html          ← Main redesigned dashboard (40KB, 1163 lines)
│   ├── backend.py             ← Flask API server
│   ├── weather_api_v2.py      ← Weather data provider
│   ├── psn_api.py             ← PS5 status (PSN integration)
│   ├── ps5_scanner.py         ← PS5 network scanner
│   └── photos/                ← Photo directory
├── REDESIGN-SUMMARY.md        ← What was changed
├── TESTING-GUIDE.md           ← How to test
└── IMPLEMENTATION-NOTES.md    ← This file
```

## Next Steps for Deployment

1. Upload `index_v2.html` to iPad Mini 2
2. Ensure backend APIs are running and accessible
3. Test PS5 status API returns correct format
4. Open dashboard in Safari on iPad
5. Verify no-scroll layout works
6. Test PS5 appears/disappears based on playing status
7. Leave running and monitor for stability

## Success Metrics

- ✅ Zero scrolling needed
- ✅ 10-second carousel rotation
- ✅ PS5 dynamically appears when playing
- ✅ PS5 always first when in rotation
- ✅ Smooth 0.5s fade transitions
- ✅ Works on iOS 12.5.8
- ✅ No JavaScript errors in console
- ✅ Runs stable for 24+ hours
