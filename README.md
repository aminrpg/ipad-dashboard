# iPad Dashboard v2.2.2 (local source)

A Persian-language home dashboard intended for an iPad Mini 2 (1024×768 landscape, iOS 12.5.8). A narrow left column holds the analog clock, temperature, AQI and a 2×2 weather grid. The large titleless photo slideshow sits above persistent Raspberry Pi and sun cards. Dark and light themes are available.

**Release status:** Version 2.2.2 is local source only, not a published release. The command below will work only after an authorized release includes the new bootstrap, updater, archive and checksum assets.

## Requirements

- **Host:** Linux (Raspberry Pi or any Linux server) with Python 3.7+
- **iPad:** iPad Mini 2 or newer, Safari browser (intended for iOS 12.5.8; current changes still need real-device testing)
- **Network:** Both devices on the same trusted local network
- **Dependencies:** Python standard library (no Flask); Linux utilities (`top`, `free`, `uptime`) for Pi metrics
- **Optional:** `qrcode[pil]` for QR codes; PSNAWP 3.1.0 for PSN gameplay (Python 3.11+ only for this optional integration).

## Installation

### Install or upgrade with one command

After v2.2.2 has actually been published, run in an interactive Linux terminal as the installation owner (not sudo):

```bash
f=$(mktemp) && curl -fsSL https://github.com/aminrpg/ipad-dashboard/releases/download/v2.2.2/bootstrap.sh -o "$f" && bash "$f"
```

The bootstrap is pinned to v2.2.2, so the command depends on that release remaining available. It resolves the latest stable tag once, requires that release's tagged archive and separately distributed updater, verifies their SHA-256 files and checks that the updater matches the archive manifest. The trusted bootstrap itself is executed directly over HTTPS; the command does **not** verify it independently before execution. Release checksums detect corruption, not a compromised release or publisher. Independently verify the source and assets if that trust is unacceptable.

The default destination is `~/ipad-dashboard`; to use a different installation append `--install-dir /path/to/install`. Back up and verify your whole installation first. The updater preserves configs, photos, unknown files and an unmanaged old updater, and retains verified backups and staging. Differing unmanaged code requires interactive `MIGRATE` approval; locally modified managed files can cause an abort. A failure during installation can leave a partial update; retain the printed backups and repair manually. It does not install dependencies, create a systemd service, or restart the server. Optional service setup/restart requires sudo; see below. Linux, Python 3.7+ and curl are required.

### Fresh installation (manual alternative)

Obtain and independently verify this checkout's `scripts/setup.sh` first; do not run an unverified downloaded script. Once a compatible release is actually published, run the verified script from outside the destination:

```bash
bash /path/to/verified-source/scripts/setup.sh --version v2.2.2
```

It queries GitHub `releases/latest` once and refuses a different tag. To select a particular published release rather than latest, add `--release-api https://api.github.com/repos/aminrpg/ipad-dashboard/releases/tags/v2.2.2`. It checks the archive SHA-256 asset, in-archive manifest, file names, entry types and version before creating `~/ipad-dashboard`; it refuses any existing destination. Supply `--install-dir /path/to/new-directory` for another location (the parent must exist). It retains its download directory, and retains a partial install on write failure. It does not install dependencies or start a service. The verified release format excludes user photos and root `config.json`. Setup refuses an existing installation and never creates or overwrites `config.json`; configure it explicitly as described below.

The checksum asset and manifest come from the same release as the archive: they detect corruption and inconsistency, but **do not independently authenticate** it. HTTPS protects transport, not against a compromised release source; independently verify the source and artifact before trusting or executing them.

To work from source instead, clone into a new directory: `git clone https://github.com/aminrpg/ipad-dashboard.git /path/to/new-source`.

### Update an existing installation

Do not extract over an installation or run its legacy updater. See [Updating and release safety](#updating-and-release-safety) for the verified-archive bootstrap, backup and interactive migration steps.

## Running the Dashboard

### Quick Start

```bash
cd ~/ipad-dashboard
./scripts/start.sh
```

The server starts on port 8888. Open `http://<raspberry-pi-ip>:8888/` in Safari on your iPad.

**Example:** If your Raspberry Pi IP is `192.168.1.100`, open `http://192.168.1.100:8888/`

To stop the server: press **Ctrl+C**

### Add Photos

The release archive does not include `src/photos/`. For a fresh release install, create it only if it does not already exist; the backend also creates it on the first `/api/photos` request. Copy photos with non-clobbering commands, and review name collisions:

```bash
mkdir -p ~/ipad-dashboard/src/photos
cp -n /path/to/your/photos/*.jpg ~/ipad-dashboard/src/photos/
```

Supported formats: JPG, JPEG, PNG, GIF

### Install as a System Service (Optional)

To run the dashboard automatically on boot:

```bash
cd ~/ipad-dashboard
sudo ./scripts/install_service.sh
```

Check service status:

```bash
sudo systemctl status ipad-dashboard.service
sudo journalctl -u ipad-dashboard.service -f
```

Stop/restart the service:

```bash
sudo systemctl stop ipad-dashboard.service
sudo systemctl restart ipad-dashboard.service
```

### Add to iPad Home Screen

1. Open the dashboard in Safari on your iPad
2. Tap the Share button (square with arrow)
3. Scroll down and tap "Add to Home Screen"
4. Name it "Dashboard" and tap "Add"
5. The dashboard now appears as an app icon on your home screen

## Configuration and limitations

The active server reads `config.json` from the installation root. The file is optional: missing, unreadable or malformed JSON uses built-in defaults; invalid or missing fields individually fall back to their defaults. The server never writes this file. `/api/config` exposes the normalized public settings (not arbitrary extra keys), so do not put secrets in it. New settings are read on API requests; the dashboard reloads settings on its polling cycle.

To customize, explicitly copy the **verified** example from the source/release into a new file. The exclusive-create command below fails if `config.json` already exists (including a symlink) and never replaces it:

```bash
cd ~/ipad-dashboard
python3 -c 'from pathlib import Path; data = Path("config.example.json").read_bytes(); f = open("config.json", "xb"); f.write(data); f.close()'
# Edit config.json with your preferred editor, then validate:
python3 -m json.tool config.json
curl http://localhost:8888/api/config
```

If the example is absent from an older installed release, obtain it from a separately verified compatible source; do not overwrite an existing config. The example contains the following defaults and supported settings:

| Setting | Default | Behavior |
| --- | --- | --- |
| `city`, `country` | `Tehran`, `Iran` | Manual weather location; non-empty printable strings up to 100 characters, excluding `<`, `>`, `&`, quotes. Use a city and country name (or country code) matching Open-Meteo's English geocoding result. |
| `language` | `fa` | `fa` or `en`; a language selected in the browser overrides this default via local storage. |
| `theme` | `auto` | `auto`, `dark`, or `light`; `auto` uses the browser's color-scheme preference, defaulting to dark when unavailable. A browser theme selection overrides this setting via local storage. |
| `weather.api` | `open-meteo` | Only `open-meteo` is supported. |
| `weather.units` | `metric` | `metric` or `imperial` for weather temperature, wind and precipitation; Pi temperature remains Celsius. |
| `weather.auto_location` | `true` | Try IP-based location first; if disabled or unsuccessful, geocode the configured city and country. |
| `display.show_aqi`, `show_sun_position`, `show_detailed_weather` | `true` | Show or hide the corresponding widgets. |
| `display.photo_interval`, `update_interval` | `5`, `30` | Integer seconds, 1–86400. Photo transition interval and polling interval respectively; polling includes config, weather, Pi, PS5 and photo list. |
| `raspberry_pi.enabled` | `true` | Enable the Pi card and status polling. |
| `raspberry_pi.monitor_cpu`, `monitor_memory`, `monitor_temperature` | `true` | Control those Pi metrics; disk and uptime are independent. |
| `ps5.enabled` | `true` | Enable PS5 status polling. |
| `ps5.use_psnawp` | `true` | Enable optional PSN gameplay polling; disabled or unavailable PSN falls back to LAN presence. |

With auto-location enabled the server requests `http://ip-api.com/json/` (unencrypted); a valid IP location takes precedence over city/country. Manual lookup uses Open-Meteo geocoding and requires an exact case-insensitive city and country/country-code match. If lookup fails, `/api/weather` returns an error rather than silently substituting Tehran coordinates. Forecast and air quality use Open-Meteo; the frontend also requests the Vazirmatn font from jsDelivr.

To configure network presence, create `src/ps5_config.json` without overwriting an existing file, containing `{"ps5_ip": "<PS5-IP>"}`. Network presence alone never indicates gameplay.

### Optional PSN gameplay

The installed systemd unit uses `/usr/bin/python3` and its service user's home. The main dashboard still supports Python 3.7+, but PSN requires `/usr/bin/python3` 3.11+ and PSNAWP 3.1.0. Do not install globally, use `--break-system-packages`, or assume another venv is visible to the service. Run these commands **as the service user**, without sudo, after reviewing the network/install side effects:

```bash
/usr/bin/python3 --version
/usr/bin/python3 -m pip --version
mkdir -p "$HOME/.local/share/ipad-dashboard"
/usr/bin/python3 -m pip install --ignore-installed --target "$HOME/.local/share/ipad-dashboard/psn-deps" 'PSNAWP==3.1.0'
bash scripts/setup_psn.sh
```

If pip is unavailable, arrange a distribution-managed `python3-pip` first; pip's `--target` isolates PSN dependencies from the system interpreter and dashboard. Use a fresh target, never overwrite a prior installation without review. The setup prompts for NPSSO with input hidden and tests authenticated account and presence before creating `~/.config/ipad-dashboard/psn.json` (0600). It refuses existing credentials, including symlinks; legacy PSN files are preserved, not imported or removed. To replace expired credentials, first obtain approval and manually move the old private file to a secure backup; rerun setup. Never paste NPSSO into a command or chat. Run setup with the same HOME and user as the service. Restart the service only after approval.

The isolated PSN worker keeps its rate limiter in memory rather than creating per-process database directories. It is bounded to 30 seconds; the dashboard retries after at least 60 seconds, including on failure. The limiter does not persist across worker runs. Setup publishes a fully written, fsynced private credential without replacing an existing file; it deliberately retains a 0600 staging hard link on success, and reports the retained path on a partial failure. These retained files contain credentials and must remain private; do not remove them without review.

`/api/ps5-status` returns `playing` with a string `game` when PSN reports a PS5 game, independent of local ping. Background refresh is cached for 60 seconds and the isolated worker is limited to 30 seconds. Missing dependency, invalid/expired credentials, hidden presence or malformed responses safely fall back to LAN; actual PSN login and Pi/iPad behavior require real-device verification. No legacy files are migrated.

The clock updates every second, version checks every minute, and the photo/PS5 carousel uses its own 10-second interval. Browser storage overrides theme and language only when available. The server has no authentication or TLS, enables permissive CORS, and exposes only allowlisted public assets and image files under `photos/` (not symlinks). Do not expose it to untrusted networks or put secrets in `src/`. The backend is single-threaded, so slow weather or LAN calls can delay other requests.

## Updating and release safety

Some older updaters use `rsync --delete` and can remove user files; the manifest-based v2.2.0 updater and earlier v2.2.1-source updaters without `config.example.json` in their allowlist reject the expanded archive. **Do not run an old updater for this migration.** The new updater intentionally leaves an unmanaged old `update.sh` untouched and untracked. First make and independently verify a separate complete backup of the installation, including photos, configs, local changes and the old updater. Keep the verified setup script outside the installation. Once the intended compatible release exists, prepare a separate updater from that release in a retained staging directory:

```bash
bash /path/to/verified-source/scripts/setup.sh --version v2.2.2 --prepare-updater
```

Read the printed `Prepared separate updater:` path. Independently verify the release source and artifact before executing it; the checksums are not a signature. Then in a real interactive terminal, using that printed path (not the old installed updater):

```bash
bash /path/printed/by/setup/update.sh --install-dir /path/to/existing-installation --release-api https://api.github.com/repos/aminrpg/ipad-dashboard/releases/tags/v2.2.2
```

The default `--release-api` is GitHub's `releases/latest`; it may point to an older or incompatible release. The new updater expects exactly one `ipad-dashboard.tar.gz` asset with the expected `ipad-dashboard/` layout and `release-manifest.json`; legacy assets lacking the manifest are rejected. The tag in release metadata and manifest must match. The updater downloads the release again when run; independently verify the fetched artifact as well. **This source is not evidence of a published release:** no GitHub release was checked. Pushing to `main` runs the publishing workflow; do not push or publish without explicit approval.

For differing unmanaged application code under `src/` and `scripts/`, the updater lists the exact paths and requires interactive stdin **and** stdout plus the exact confirmation `MIGRATE`; these files are backed up then overwritten. Review the list before deciding. If that prompt is required, `--yes` does **not** bypass it and non-interactive execution fails. `--yes` skips only the ordinary `Install ...? [y/N]` prompt; without it, type `y` at that second prompt. Root unmanaged README, requirements and a differing existing `config.example.json` are preserved and left untracked, as is the unmanaged old updater. A missing template is installed and managed; a previously managed template is updated only when its recorded hash still matches. Put personal settings in `config.json`, never in the release template. Photos, configuration, unknown and stale files are not removed. Matching existing files can become managed without migration approval. The state file `.ipad-dashboard-update-state.json` records version and managed hashes; a managed file that differs from both its recorded and incoming hashes causes a conflict and abort, rather than being silently overwritten. The updater checks metadata/manifest version equality but does **not** compare versions to prevent downgrades: inspect the offered tag before approving.

The updater prints a retained sibling `ipad-dashboard-update-*` staging directory, containing the downloaded archive, staged files and `backup/`. It verifies backups of existing changed files (including metadata) before writing, and stops if that verification fails. This is not a full-installation backup: retain a separate verified backup. Writes are sequential, not transactional; an error or interruption during installation can leave partial writes or an incomplete state file. There is no automatic rollback. Stop and inspect the printed retained backups and installation before manually restoring or retrying; do not discard them. A checksum manifest supplied inside the same downloaded archive establishes internal consistency only, **not independent authenticity or a signature**. HTTPS does not substitute for separately verifying the release source and artifact.

After a successful update, **no restart is performed**. If the service is active the updater prints a restart command; otherwise restart the manually run server as appropriate. Verify the endpoint after restart:

```bash
sudo systemctl restart ipad-dashboard.service   # only if using that service
sudo systemctl status ipad-dashboard.service     # only if using that service
curl http://localhost:8888/api/version
curl http://localhost:8888/api/pi-status
curl http://localhost:8888/api/photos
```

Confirm `/api/version` returns the intended version and inspect service status, logs and API responses. For a manually launched foreground server, stop with Ctrl+C and start `./scripts/start.sh` again; the updater does not perform a health check. A direct `python3 src/backend.py` process is not managed by `scripts/stop.sh`.

### Build an offline candidate

From the source root, with a new output path in an existing directory:

```bash
python3 release_package.py --tag v2.2.2 --output /path/to/new/ipad-dashboard.tar.gz
```

The builder requires the tag to match `VERSION`, rejects symlinks and existing output, includes only allowlisted application files, the required `config.example.json` template and a SHA-256 manifest, and excludes photos and user configuration. The archive is reproducible for identical inputs. Building it is local and does not create a Git tag, publish a release, or authenticate the artifact. The builder can package current working-tree content, so review the source revision and local changes before building; the builder itself and root `config.json` are not in the resulting archive. The updater's `--release-api` can point to HTTPS or loopback HTTP test metadata; a bare archive is not a release API. The release workflow additionally creates an archive SHA-256 file, but the updater verifies the in-archive manifest, not that external file.

## Scripts and service

- `./scripts/start.sh` runs in the foreground with a project marker. `./scripts/stop.sh` signals only same-user marked processes started by that project, using Linux `/proc` and pidfd support; it fails closed if pidfd APIs are unavailable. It does not manage the systemd service. Ctrl+C is simplest for a foreground server.
- `sudo ./scripts/install_service.sh` requires an existing `src/backend.py`, refuses an existing unit or symlink, creates `/etc/systemd/system/ipad-dashboard.service`, reloads systemd, enables and starts it. It runs `/usr/bin/python3` as `SUDO_USER` (or `USER`/root), with the project's `src/` as working directory. Review side effects and the selected user first. Status/logs: `sudo systemctl status ipad-dashboard.service` and `sudo journalctl -u ipad-dashboard.service -f`.
- `sudo ./scripts/uninstall_service.sh --disable` is opt-in: it writes a systemd drop-in that blocks future starts, reloads systemd and stops the service; unit, links and data remain. It refuses an existing drop-in and may leave it in place if reload/stop fails. Restoration requires manual review; do not delete anything automatically.
- `./scripts/setup.sh --version v2.2.2` verifies the pinned release and refuses an existing destination; `--prepare-updater` stages a separate updater without touching an install. See installation and migration instructions above. `./scripts/deploy.sh` prompts for a host, uses SSH/SCP as `pi`, refuses an existing `~/ipad-dashboard` and copies `VERSION`, the entire `src`, `scripts`, README, config and requirements. This includes PWA assets and any photos and configuration already in `src/`, and does not copy the updater. Review the source tree for private data before using it. These commands access remote systems and should be used only with authorization.
- `./scripts/install_qrcode.sh` checks `/usr/bin/python3` and may use apt/sudo to install QR packages; `./scripts/install_dependencies.sh` uses apt and pip, potentially `--break-system-packages` or a new venv. Both can change the host and use the network. `scripts/setup_psn.sh` prompts privately and authenticates with PSN; it never installs dependencies. See the optional PSN instructions above.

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
- `scripts/start.sh`, `config.example.json`, optional `config.json`, `src/photos/`: launcher, settings template, user configuration and local photos.
- `tests/dashboard_browser.py`: fixture-based browser regression.
- Default API: `GET /api/config`, `/api/weather`, `/api/pi-status` (`status`, `cpu`, `memory`, `temperature`, `uptime`), `/api/ps5-status`, `/api/photos`, `/api/version`, `/api/services`, `/api/server-ip`, and `/qr`.

See [CHANGELOG.md](CHANGELOG.md) for history. **Security warning:** [docs/PSN_API_GUIDE.md](docs/PSN_API_GUIDE.md) and [docs/PSN_SUMMARY.md](docs/PSN_SUMMARY.md) contain historical commands that can expose credentials or overwrite files. Do not run those commands; use the current optional PSN instructions above. Older guides and release records are retained as historical material, not current deployment instructions.

MIT License.
