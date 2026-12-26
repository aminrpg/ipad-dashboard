# iPad Dashboard v2.2.0 (local source)

A Persian-language home dashboard intended for an iPad Mini 2 (1024×768 landscape, iOS 12.5.8). A narrow left column holds the analog clock, temperature, AQI and a 2×2 weather grid. The large titleless photo slideshow sits above persistent Raspberry Pi and sun cards. Dark and light themes are available.

**Release status:** This checkout's frontend, default backend and `config.json` identify as 2.2.0. It is local, unpublished source, not evidence of a published 2.2.0 release or updated release asset. The locally recorded `origin/main` predates the v2.2 source commit and the newest local version tag is `v2.1.0`; no remote release state was checked. Older archives and historical documents can describe different layouts and installation paths.

## Requirements and run

Use a Linux host with Python 3.7+; the default server and weather module use the Python standard library, not Flask. Pi metrics rely on Linux utilities (`top`, `free`, `uptime`, `grep`, `awk`, `cut`) and optionally a thermal sensor; PS5 presence requires `ping`. Weather requires outbound internet access. `requirements.txt` lists optional PSNAWP and `qrcode[pil]` integrations, not requirements for the basic dashboard. Without the optional `qrcode` package, `/qr` returns a decorative fallback rather than a scannable QR code.

From the repository root:

```bash
./scripts/start.sh
# Open http://<server-ip>:8888/ on the iPad
# Ctrl+C stops this foreground server
```

The launcher executes `src/backend.py`, which also works directly as `python3 src/backend.py`. It serves HTTP on port 8888 on all interfaces; use only a trusted network. Add to Home Screen in Safari if desired. The service installer and other scripts are under revision: check their final implementation and installation effects before running them.

Copy JPG, JPEG, PNG or GIF photos to `src/photos/`. The backend lists them via `/api/photos`, and serves them as `/photos/...`. An empty folder or an API failure shows a message instead of sample data. Weather uses Open-Meteo via `src/weather_api_v2.py`; if AQI is unavailable, remaining weather data is still displayed. Pi CPU, memory, temperature and uptime come from the host running the backend.

## Configuration and limitations

- The default backend reads root `config.json` only for `city` and `weather.auto_location`. When auto-location is enabled, it requests location from `http://ip-api.com/json/`; if that fails, or if disabled, it uses fixed Tehran coordinates (the `city` field changes the label, not the coordinates). Open-Meteo is contacted for forecast and air quality. The frontend also requests the Vazirmatn font from jsDelivr. Other `config.json` settings are not wired to the current frontend/default backend; refresh intervals are defined in `src/index.html`.
- To configure network presence, create `src/ps5_config.json` with `{"ps5_ip": "<PS5-IP>"}`. The default `/api/ps5-status` responds `online`, `offline`, or `unknown` based on configuration and ping; a failed request can return an error. **It cannot detect gameplay.** The frontend replaces photos exclusively with the PS5 card only if an integration supplies `status: playing` on that endpoint; photos return otherwise or on request failure. The alternate PSN backend uses a separate endpoint and is not automatically wired into this dashboard. Network presence alone never activates the gameplay card.
- Clock refreshes every second, weather every 5 minutes, Pi and PS5 every 30 seconds, and photos every 5 seconds. Photo controls allow previous, next and pause. Theme preference is stored when local storage is available.
- The server has no authentication or TLS, enables permissive CORS and serves static files from `src/`; files placed there, including `src/ps5_config.json`, can be requested by network clients. API data is rendered using `innerHTML`. Do not expose it to untrusted networks or put secrets in the served directory. The backend is single-threaded, so slow weather calls can delay other requests.

## Updating and release safety

**Do not run the legacy updater.** The committed legacy `update.sh` uses `rsync --delete` against the installation and can remove user files. A replacement updater and related scripts are being worked on separately; their final behavior, release asset format, migration steps, backup/rollback policy and commands are **pending integration and verification**. Do not infer those details from this document or use old `latest` download instructions as a v2.2 source. Before any future update, make and independently verify backups of the entire installation, including photos, configs and local changes; review the final updater and its matching release package first. No update or release is performed by these instructions.

## Verification

The deterministic browser regression serves the actual frontend with mocked API responses; no real service calls or private photos are needed:

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/dashboard_browser.py
# Optional: CHROMIUM_PATH=/path/to/chrome DASHBOARD_SCREENSHOTS=/path/to/output python3 tests/dashboard_browser.py
```

The test checks landscape geometry, real image loading, Pi and weather data, photo controls, empty/error states, PS5 priority and return, theme, clock, and portrait containment. Screenshots are written to `DASHBOARD_SCREENSHOTS` (default `/opt/data/cache/scratch/dashboard-screenshots`). This is a headless Chromium test, **not a real iPad or Safari 12 test**. Device testing remains necessary. Installing dependencies can require network access; the test itself intercepts the font and API requests.

The old `src/verify-es5.js` references a missing `index_v2.html` and is not a valid test of the current page. For local operational checks after starting the backend, `curl http://localhost:8888/api/version`, `curl http://localhost:8888/api/pi-status`, and `curl http://localhost:8888/api/photos` query local endpoints. `/api/weather` makes outbound requests.

## Files and API

- `src/index.html`, `src/dashboard-layout.css`: current frontend and v2.2 layout.
- `src/backend.py`, `src/weather_api_v2.py`: default server and weather integration.
- `scripts/start.sh`, `config.json`, `src/photos/`: launcher, partial backend configuration, local photos.
- `tests/dashboard_browser.py`: fixture-based browser regression.
- Default API: `GET /api/weather`, `/api/pi-status` (`status`, `cpu`, `memory`, `temperature`, `uptime`), `/api/ps5-status`, `/api/photos`, `/api/version`, `/api/services`, `/api/server-ip`, and `/qr`.

See [CHANGELOG.md](CHANGELOG.md) for history and [docs/PSN_API_GUIDE.md](docs/PSN_API_GUIDE.md) for the separate PSN implementation (historical guidance may not match this checkout). Older guides and release records are retained as historical material, not current deployment instructions.

MIT License.
