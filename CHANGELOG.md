# Changelog

All notable changes to iPad Dashboard will be documented in this file.

## [2.2.8] - local, unpublished

- Make PSN integration and security test temporary directories portable across local and CI environments.

## [2.2.7] - local, unpublished

- Add optional PSNAWP gameplay with private verified setup, bounded background polling, cache and LAN fallback; the core dashboard does not require Python 3.11.
- Restrict static GET/HEAD to public assets and photos without following symlinks. Existing PSN configuration is preserved. Real PSN authentication and Pi/iPad tests remain outstanding.

## [2.2.6] - local, unpublished

- Replace stacked photo slides with one in-flow `<img>` whose `src` changes on a timer, defaulting to five seconds; existing configured intervals are preserved. The PS5/photo panel switch detaches the inactive panel instead of relying on visibility or stacking.
- iOS 12.5.8 device testing is still required.

## [2.2.5] - local, unpublished

- Switch carousel and photo slides from display toggling to visibility toggling; keep inactive photos hidden when the PS5 panel is active. This is a compatibility attempt, not yet verified on iOS 12 Safari.

## [2.2.2] - local, unpublished

- Add a pinned bootstrap that resolves latest once and verifies the matching release archive and separate safe updater before installing or migrating.
- Attach bootstrap and updater with SHA-256 files in the release workflow; checksums are not independent signatures.

## [2.2.1] - 2026-12-26 (local, unpublished source)

This entry describes the current local source, not a verified published release or updated release asset. The updater, scripts and manifest-based release builder are present locally; no v2.2.1 release or tag is created by these changes.

### Changed
- Add a manifest-based updater with retained staging/backups and interactive approval for unmanaged code migration; unmanaged legacy updaters remain untouched.
- Add a reproducible release builder and harden service, process, setup and deployment scripts; see [README.md](README.md#updating-and-release-safety) for limitations and release safety.
- Redesigned the landscape layout with a stacked clock and weather sidebar, a titleless photo stage, and persistent Pi and sun cards.
- Prioritize PS5 exclusively when the status endpoint reports `playing`; otherwise show the photo slideshow.

### Fixed
- Use backend photo paths and Pi CPU/memory fields; preserve weather when AQI data is unavailable.
- Avoid duplicate refresh timers when the dashboard returns to the foreground.
- Correct the displayed wind unit to km/h (Open-Meteo default).

### Testing
- Deterministic headless Chromium fixture regression; iPad/Safari device testing remains outstanding.

## [2.1.0] - 2026-12-25

### Added
- **Analog Clock Widget**: Compact 180×180px widget with circular clock face, hour/minute/second hands, digital time display, and Persian Jalali date
- **Modular Weather Widgets**: Split weather into 4 focused widgets:
  - Temperature Widget: 48px temp display with icon and location
  - AQI Widget: Color-coded air quality with PM2.5/PM10 values
  - Sun Widget: Mini sun arc with sunrise/sunset times and UV index
  - Stats Widget: 2×2 grid for feels like, humidity, wind, pressure

### Changed
- **Layout Restructure**: New two-row layout (Clock+Carousel | 4 Weather Widgets)
- **Space Optimization**: Freed ~824×86px for future widget expansions
- **Better Visual Hierarchy**: Improved organization and information density

### Technical
- Maintained ES5 compatibility (iOS 12.5.8)
- Added custom padStart polyfill for clock
- Jalali calendar converter for Persian dates
- All widgets with glassmorphism styling and hover effects
- Responsive to iPad Mini 2 (1024×768px)

## [2.0.0] - 2026-12-24

### Added
- No-scroll carousel layout with auto-sliding (10s intervals)
- Conditional PS5 widget (appears only when playing)
- Dark/Light theme toggle with persistent preference
- Photo slideshow with Ken Burns effect, controls, and counter
- Enhanced Raspberry Pi widget with progress bars and color coding
- Larger sun arc (80px) with improved animations
- Persian + Gregorian dual date display

### Changed
- Replaced scrolling layout with fixed carousel
- Weather section: two-column layout (Temp+Icon | Stats grid)
- Sun arc: increased from 60px to 80px height
- Photos: added Previous/Next/Play-Pause controls
- Raspberry Pi: grid 2×2 layout with hostname, uptime, and metrics

### Fixed
- Duplicate stats rendering in weather section
- Scripts: auto-detect src/ directory
- URLs: clean path (/) instead of /index_v2.html

### Technical
- ES5 JavaScript only (no arrow functions, const/let)
- Optimized for iPad Mini 2 (1024×768px, iOS 12.5.8)
- Glassmorphism with backdrop-filter
- All transitions smoothed to 0.5s cubic-bezier

## [1.0.0] - Initial Release

### Added
- Basic dashboard with weather display
- Clock and date section
- Simple layout
