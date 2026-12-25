# Changelog

همه تغییرات قابل توجه در این پروژه در اینجا ثبت می‌شود.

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
