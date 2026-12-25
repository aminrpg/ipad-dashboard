# iPad Dashboard

A beautiful live dashboard for iPad Mini 2 (iOS 12.5.8) and Raspberry Pi.

[فارسی](README.md) | English

## Features

- ⏰ Live clock & Persian date
- 🌤️ Real-time weather for Tehran
- 🖥️ Raspberry Pi status (CPU, RAM, temperature)
- 🎮 Smart PS5 display (only when online)
- 📷 Photo slideshow (full images, no crop)
- 🔤 Beautiful Vazirmatn Persian font
- 🔄 Auto-update from GitHub

## Quick Start

```bash
# Download latest release
wget https://github.com/aminrpg/ipad-dashboard/releases/latest/download/ipad-dashboard.tar.gz

# Install
tar xzf ipad-dashboard.tar.gz
cd ipad_dashboard
./start.sh
```

From iPad:
- Safari → `http://<raspberry-pi-ip>:8888`
- Share → Add to Home Screen

## Auto Update

```bash
cd ~/ipad_dashboard
./update.sh
```

## Documentation

- [Installation Guide](docs/INSTALL.md)
- [PSN API Setup](docs/PSN_SETUP.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

## Requirements

- Raspberry Pi 3/4/5
- Python 3.7+
- iPad with iOS 12.5.8+ and Safari

## License

MIT - See [LICENSE](LICENSE)

## Author

**Amin (AMIN_RPG)**
- GitHub: [@aminrpg](https://github.com/aminrpg)
