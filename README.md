# iPad Dashboard v2.2.0

A Persian-language home dashboard intended for an iPad Mini 2 (1024×768 landscape, iOS 12.5.8). A narrow left column holds the analog clock, temperature, AQI and a 2×2 weather grid. The large titleless photo slideshow sits above persistent Raspberry Pi and sun cards. Dark and light themes are available.

When `/api/ps5-status` reports `playing`, the PS5 card replaces the photos exclusively; when it stops or the request fails, photos return. **The default `scripts/start.sh` backend only detects PS5 network presence (`online`, `offline`, or `unknown`), not active gameplay.** To show playing activity, an integration must supply `status: playing` on that endpoint. The alternate PSN backend exposes a separate endpoint and is not automatically wired to this dashboard.

## Run

```bash
./scripts/start.sh
# Open http://<server-ip>:8888/ on the iPad
```

Copy JPEG, PNG or GIF photos into `src/photos/`. The backend lists them through `/api/photos`. An empty folder or an API failure shows a message instead of sample data. Weather uses Open-Meteo via `src/weather_api_v2.py`; if AQI is unavailable, the remaining weather data is still displayed. Pi CPU, memory, temperature and uptime come from the host running `src/backend.py`.

Refresh intervals in `src/index.html`: clock 1 second, weather 5 minutes, Pi and PS5 30 seconds, photo slideshow 5 seconds. Photo controls allow previous, next and pause. The browser theme preference is stored when local storage is available.

## Verification

The deterministic browser regression serves the actual frontend with mocked API responses; no real service calls or private photos are needed:

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/dashboard_browser.py
# Optional: CHROMIUM_PATH=/path/to/chrome DASHBOARD_SCREENSHOTS=/path/to/output python3 tests/dashboard_browser.py
```

The test checks landscape geometry, real image loading, Pi and weather data, photo controls, empty/error states, PS5 priority and return, theme, clock, and portrait containment. Screenshots are written to `DASHBOARD_SCREENSHOTS` (default `/opt/data/cache/scratch/dashboard-screenshots`). This is a headless Chromium test, **not a real iPad or Safari 12 test**. Device testing remains necessary.

The old `src/verify-es5.js` references a missing `index_v2.html` and is not a valid test of the current page.

## API contracts

- `GET /api/weather`: current weather, sun and optional air quality.
- `GET /api/pi-status`: `status`, `cpu`, `memory`, `temperature`, `uptime`.
- `GET /api/ps5-status`: status, optionally game and last activity.
- `GET /api/photos`: photo URL paths; `GET /photos/{file}` serves the images.
- `GET /api/version`: backend version.

API responses are rendered using `innerHTML`; use only a trusted local backend and network. See [CHANGELOG.md](CHANGELOG.md) for version history and [docs/PSN_API_GUIDE.md](docs/PSN_API_GUIDE.md) for the separate PSN implementation. Historical release archives and documentation are not updated by these source changes.

MIT License.
