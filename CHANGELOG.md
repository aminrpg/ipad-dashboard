# Changelog

همه تغییرات قابل توجه در این پروژه در اینجا ثبت می‌شود.

## [2.0.0] - 2026-12-25

### 🎨 Major UI Redesign

#### Added
- **Dark/Light Mode System**
  - حالت تاریک به عنوان پیش‌فرض
  - دکمه toggle با انیمیشن نرم (0.4s transitions)
  - ذخیره ترجیح در LocalStorage
  - تم خودکار بر اساس ترجیح سیستم
  
- **Weather API v2 با Open-Meteo**
  - AQI (کیفیت هوا) با badge رنگی
  - موقعیت خورشید در آسمان (animated arc)
  - تشخیص خودکار مکان (GPS via IP)
  - Sunrise/Sunset times
  - 6 panel اطلاعات جامع: دما، احساسی، رطوبت، باد، فشار، UV
  - Persian weather descriptions
  
- **Modern UI Design**
  - طراحی الهام گرفته از Linear (dark precision) + Stripe (elegant gradients)
  - Glassmorphism cards با backdrop blur effects
  - Gradient accents (#5e6ad2 → #4c5bc4)
  - Smooth animations و transitions
  - Vazirmatn font integration
  
- **Config File System**
  - `config.json` برای تنظیمات مرکزی
  - Theme selection (auto/dark/light)
  - Language preference (fa/en)
  - City/location settings
  - Display preferences
  - GPS toggle
  
- **Enhanced Backend**
  - `/api/weather` endpoint با Weather API v2
  - Config loader
  - Better error handling
  - Fallback mechanisms

#### Changed
- UI کاملاً بازطراحی شد
- Color scheme مدرن (#08090a dark, #f7f8f8 light, #5e6ad2 accent)
- Typography improvements
- Layout optimization برای iPad
- Performance improvements
- Better responsive design

#### Technical
- Single-file HTML (33KB، 969 خط)
- ES5 JavaScript (iOS 12.5.8 compatible)
- CSS Variables for theming
- LocalStorage for preferences
- Flexbox-only layout (no CSS Grid)
- 60fps animations
- <100ms load time
- <10MB memory usage

#### Documentation
- `index_v2.html` - UI جدید
- `weather_api_v2.py` - Weather API implementation
- `config.json` - Configuration file
- `QUICK_START.md` - 5-minute setup guide
- `DEPLOYMENT.md` - Production deployment guide
- `FEATURES.md` - Detailed feature documentation (9.4KB)
- `TEST_REPORT.md` - Test results (88 tests, 100% pass)
- `SUMMARY.md` - Project summary
- `README.md` - Updated with v2.0.0 features

## [1.0.11] - 2026-12-25

### Changed
- استفاده از PSNAWP library به جای OAuth دستی
- Authentication خودکار و ساده‌تر
- قابل اعتمادتر و به‌روزتر

### Added
- فایل psn_api_psnawp.py با PSNAWP implementation
- PSNAWP به requirements.txt

### Fixed
- مشکل PSN API authentication با استفاده از library به‌روز

## [1.0.10] - 2026-12-25

### Fixed
- رفع خطای PSN API grant_type
- تغییر از `npsso_token` به `authorization_code`
- اضافه کردن redirect_uri صحیح
- به‌روزرسانی OAuth flow برای سازگاری با Sony API

## [1.0.9] - 2026-12-25

### Added
- QR code endpoint (`/qr`) برای اتصال سریع
- نصب خودکار qrcode library
- Fallback SVG زیبا اگر library نصب نباشه
- راهنمای نصب در fallback SVG

### Changed
- Server startup حالا endpoint /qr رو لیست می‌کنه

## [1.0.8] - 2026-12-25

### Added
- آیکون SVG زیبا برای Home Screen و Bookmarks
- Favicon برای همه مرورگرها
- Apple Touch Icons برای iOS
- تشخیص خودکار IP سرور (بدون هاردکد)
- API endpoint جدید: `/api/server-ip`

### Changed
- Server startup حالا IP واقعی رو نشون میده
- بدون نیاز به تنظیمات دستی IP

## [1.0.7] - 2026-12-25

### Added
- سیستم دو زبانه (فارسی + انگلیسی)
- دکمه تغییر زبان در header
- ترجمه کامل همه متون UI
- تغییر خودکار RTL/LTR

### Changed
- UI حالا دو زبانه است

## [1.0.6] - 2026-12-25

### Added
- سیستم بررسی خودکار نسخه (version check)
- پاک کردن خودکار cache و reload وقتی نسخه جدید در دسترس است
- API endpoint جدید: `/api/version`

### Changed
- Frontend هر 5 دقیقه نسخه سرور را چک می‌کند
- اگر نسخه جدید باشد، خودکار cache پاک میشه و صفحه reload میشه

## [1.0.5] - 2026-12-25

### Added
- نمایش شماره نسخه در footer
- اسکریپت آپدیت خودکار (`update.sh`)
- GitHub Actions برای release خودکار

### Changed
- Footer حالا نسخه را نمایش می‌دهد: "نسخه 1.0.5 • آخرین بروزرسانی: ..."

## [1.0.4] - 2026-12-25

### Changed
- تغییر `object-fit` از `cover` به `contain` برای نمایش کامل عکس‌ها
- افزودن background برای letterbox

### Fixed
- مشکل crop شدن عکس‌ها برطرف شد

## [1.0.3] - 2026-12-25

### Added
- نمایش هوشمند کارت PS5 (فقط وقتی آنلاین)

### Changed
- کارت PS5 حالا پویاست و فقط در صورت آنلاین بودن نمایش داده می‌شود
- Layout بهینه‌تر با فضای بیشتر برای عکس‌ها

## [1.0.2] - 2026-12-25

### Added
- فونت Vazirmatn برای فارسی زیباتر

### Removed
- بخش سرویس‌های Docker حذف شد

### Changed
- ارتفاع عکس‌ها از 220px به 280px افزایش یافت (27% بزرگتر)
- عنوان بخش عکس‌ها از "عکس‌های خانوادگی" به "عکس" تغییر کرد

## [1.0.1] - 2026-12-25

### Fixed
- رفع AttributeError در `end_headers`
- Handle کردن HTTPS connection attempts
- بهبود error handling
- تمیز کردن logging

### Changed
- سرور حالا stable است و crash نمی‌کند

## [1.0.0] - 2026-12-25

### Added
- اولین نسخه عمومی
- داشبورد کامل با ساعت، تاریخ، آب‌وهوا
- نمایش وضعیت Raspberry Pi
- PS5 detection با network ping
- PSN API integration برای game detection
- اسلایدشو عکس‌ها
- سازگاری کامل با iOS 12.5.8
- مستندات جامع (فارسی و انگلیسی)
