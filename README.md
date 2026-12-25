# 📱 iPad Dashboard v2.0.0

> تبدیل iPad Mini 2 قدیمی به یک داشبورد زنده و زیبا

[![Release](https://img.shields.io/github/v/release/aminrpg/ipad-dashboard)](https://github.com/aminrpg/ipad-dashboard/releases)
[![License](https://img.shields.io/github/license/aminrpg/ipad-dashboard)](LICENSE)

داشبورد زنده برای iPad Mini 2 (iOS 12.5.8) با Raspberry Pi به عنوان سرور backend.

## ✨ قابلیت‌های نسخه 2.0.0

### 🌓 Dark/Light Mode
- حالت تاریک به عنوان پیش‌فرض
- دکمه toggle با انیمیشن نرم
- ذخیره ترجیح در LocalStorage
- Smooth transitions (0.4s)

### 🌡️ آب‌وهوای پیشرفته
- **Weather API v2** با Open-Meteo (رایگان)
- **AQI** (کیفیت هوا) با badge رنگی
- **موقعیت خورشید** در آسمان (animated arc)
- **تشخیص خودکار مکان** (GPS via IP)
- Sunrise/Sunset times
- 6 panel اطلاعات: دما، احساسی، رطوبت، باد، فشار، UV

### 🎨 UI مدرن
- طراحی الهام گرفته از **Linear** + **Stripe**
- **Glassmorphism cards** با blur effects
- Gradient های زیبا
- فونت **Vazirmatn**
- Minimalist و clean design

### 🖥️ نمایشگرها
- **ساعت بزرگ** با تاریخ شمسی
- **آب‌وهوا** با جزئیات کامل
- **Raspberry Pi** monitoring (CPU, RAM, دما)
- **PS5** status با PSNAWP API
- **اسلایدشو عکس‌ها**

### ⚙️ تنظیمات
- فایل `config.json` برای تنظیمات
- انتخاب شهر
- فعال/غیرفعال کردن GPS
- تنظیمات نمایش
- دو زبانه (فارسی/انگلیسی)

## 📦 نصب

### 1. دانلود

```bash
wget https://github.com/aminrpg/ipad-dashboard/releases/latest/download/ipad-dashboard.tar.gz
```

### 2. استخراج

```bash
# ایجاد پوشه و استخراج
mkdir ipad-dashboard
tar xzf ipad-dashboard.tar.gz -C ipad-dashboard
cd ipad-dashboard
```

یا اگر می‌خواهید در پوشه فعلی استخراج شود:

```bash
tar xzf ipad-dashboard.tar.gz
```

### 3. نصب Dependencies (اختیاری)

```bash
# روش 1: System packages (پیشنهادی)
sudo apt-get update
sudo apt-get install python3-psnawp python3-qrcode python3-pil

# روش 2: pip
pip install PSNAWP qrcode[pil]

# روش 3: pip با --break-system-packages
pip install --break-system-packages PSNAWP qrcode[pil]
```

### 4. اجرا

```bash
cd src
python3 backend.py
```

Server روی پورت 8888 اجرا می‌شود.

### 5. دسترسی

روی iPad به این آدرس بروید:
```
http://[RASPBERRY-PI-IP]:8888/index_v2.html
```

مثال:
```
http://192.168.1.15:8888/index_v2.html
```

### 5. QR Code (اختیاری)

برای اتصال سریع‌تر:
```
http://[RASPBERRY-PI-IP]:8888/qr
```

## 🔄 Auto-Update

```bash
# در پوشه dashboard
git pull
cd src
python3 backend.py
```

## ⚙️ تنظیمات

فایل `config.json` را ویرایش کنید:

```json
{
  "version": "2.0.0",
  "city": "Tehran",
  "language": "fa",
  "theme": "auto",
  "weather": {
    "auto_location": true
  },
  "display": {
    "show_aqi": true,
    "show_sun_position": true,
    "photo_interval": 10,
    "update_interval": 30
  }
}
```

## 🔧 سازگاری

✅ iOS 12.5.8 (iPad Mini 2)  
✅ ES5 JavaScript  
✅ Safari قدیمی  
✅ 1024×768 responsive  
✅ Single-file HTML (33KB)  

## 📚 مستندات

- [**QUICK_START.md**](QUICK_START.md) - راهنمای 5 دقیقه‌ای
- [**DEPLOYMENT.md**](src/DEPLOYMENT.md) - راهنمای نصب کامل
- [**FEATURES.md**](src/FEATURES.md) - توضیحات تمام قابلیت‌ها
- [**TEST_REPORT.md**](src/TEST_REPORT.md) - گزارش تست (88 tests, 100% pass)

## 🎯 تاریخچه نسخه‌ها

| نسخه | حجم | ویژگی‌ها |
|------|-----|-----------|
| v1.0.0 | 31KB | Initial Release |
| v1.0.1 | 38KB | Bug Fixes |
| v1.0.2 | 42KB | UI + Vazirmatn |
| v1.0.3 | 48KB | PS5 Smart Display |
| v1.0.4 | 53KB | Full Photos |
| v1.0.5 | 58KB | GitHub + Auto-update |
| v1.0.6 | 58KB | Version Check |
| v1.0.7 | 60KB | Bilingual |
| v1.0.8 | 59KB | Favicon + Dynamic IP |
| v1.0.9 | 60KB | QR Code |
| v1.0.10 | 60KB | PSN API Fix |
| v1.0.11 | 63KB | PSNAWP Integration |
| **v2.0.0** | **92KB** | **Major UI Redesign** ⭐ |

## 🌟 ویژگی‌های منحصر به فرد

✨ تنها داشبورد iOS 12.5.8 سازگار  
✨ تنها داشبورد با Dark/Light mode مدرن  
✨ تنها داشبورد با AQI + Sun Position  
✨ تنها داشبورد با GPS location  
✨ تنها داشبورد با PSNAWP  
✨ Single-file HTML (33KB)  
✨ ES5 compatible  
✨ Open Source (MIT)  
✨ Production Ready!  

## 📸 تصاویر

### Dark Mode
![Dark Mode](https://via.placeholder.com/800x600/08090a/f7f8f8?text=Dark+Mode)

### Light Mode
![Light Mode](https://via.placeholder.com/800x600/f7f8f8/08090a?text=Light+Mode)

## 🚀 Auto-Update

Dashboard خودش را به‌روزرسانی می‌کند:

```bash
cd ipad_dashboard
./update.sh
```

یا manual:

```bash
cd ipad_dashboard
git pull
cd src
python3 backend.py
```

## 🛠️ ساختار پروژه

```
ipad_dashboard/
├── config.json              # تنظیمات
├── CHANGELOG.md            # تاریخچه تغییرات
├── QUICK_START.md          # راهنمای سریع
├── src/
│   ├── index_v2.html       # UI مدرن (v2.0.0)
│   ├── index.html          # UI قدیمی (v1.x)
│   ├── backend.py          # سرور backend
│   ├── weather_api_v2.py   # Weather API جدید
│   ├── psn_api_psnawp.py  # PSN API
│   ├── icons/              # آیکون‌ها
│   └── photos/             # عکس‌ها
└── docs/                   # مستندات کامل
```

## 🧪 تست

```bash
# تست Weather API
cd src
python3 weather_api_v2.py

# تست PSN API
python3 psn_api_psnawp.py YOUR_NPSSO_TOKEN
```

## 📊 Performance

- **File size:** 33KB (single HTML)
- **Load time:** <100ms
- **Memory:** <10MB
- **Network:** ~20KB/hour
- **Animations:** 60fps

## ❤️ تقدیم به

**iPad Mini 2 (2013)** - 11 ساله!

تبدیل یه دستگاه 11 ساله به:
- 📱 داشبورد زنده و زیبا
- 🌓 Dark/Light mode مدرن
- 🌡️ ایستگاه هواشناسی پیشرفته
- 🎮 نمایشگر PS5
- 🖥️ مانیتور Raspberry Pi
- 📷 قاب عکس دیجیتال
- 🔧 Production Ready!

## 🔗 لینک‌ها

- [**Releases**](https://github.com/aminrpg/ipad-dashboard/releases)
- [**Latest Release**](https://github.com/aminrpg/ipad-dashboard/releases/latest)
- [**Issues**](https://github.com/aminrpg/ipad-dashboard/issues)
- [**Changelog**](CHANGELOG.md)

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details

## 👨‍💻 Author

**Amin (AMIN_RPG)**

با کمک **Nita** (Based on Hermes Agent)

---

⭐ اگه دوست داشتی، یه ستاره بده!
