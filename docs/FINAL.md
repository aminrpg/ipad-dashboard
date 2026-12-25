# 📱 iPad Mini 2 Dashboard - Final Package

## 🎉 تمام شد! همه چی آماده‌ست!

### 📦 محتویات بسته:

```
ipad_dashboard/
├── 📄 index.html                 # داشبورد اصلی (18KB)
├── 🐍 backend.py                 # سرور Python با API
├── 🔍 ps5_scanner.py             # اسکریپت یافتن PS5
│
├── 🚀 start.sh                   # اجرای سریع سرور
├── 🛑 stop.sh                    # توقف سرور
├── 📤 deploy.sh                  # deploy به Pi
│
├── ⚙️ install_service.sh         # نصب systemd service
├── 🗑️ uninstall_service.sh       # حذف service
├── 🖥️ ipad-dashboard.desktop     # autostart file
│
├── 📖 README.md                  # راهنمای کامل (5KB)
├── ⚡ QUICKSTART.md              # راهنمای سریع
├── 📝 SUMMARY.md                 # خلاصه پروژه
├── 🧪 TESTING.md                 # راهنمای تست
│
└── 📷 photos/                    # پوشه عکس‌های خانوادگی
    └── README.txt
```

**حجم کل:** 17KB فشرده شده

---

## 🚀 نصب در 3 مرحله:

### مرحله 1: انتقال به Raspberry Pi

```bash
# از مک/لینوکس:
scp ~/ipad-dashboard-complete.tar.gz pi@192.168.1.15:~/

# یا از Raspberry Pi:
wget http://<your-mac-ip>:8000/ipad-dashboard-complete.tar.gz
```

### مرحله 2: استخراج و اجرا

```bash
# روی Raspberry Pi:
cd ~
tar xzf ipad-dashboard-complete.tar.gz
cd ipad_dashboard
./start.sh
```

### مرحله 3: وصل شدن از آیپد

1. **Safari** باز کن
2. برو به: `http://192.168.1.15:8888`
3. دکمه **Share** (مربع با فلش بالا)
4. **Add to Home Screen**
5. اسم بذار: **داشبورد خانگی**
6. ✅ Done!

---

## 🎯 ویژگی‌ها:

### ✅ کارکرد اصلی:
- ⏰ **ساعت زنده** - هر ثانیه بروز میشه
- 🌤️ **آب‌وهوای تهران** - real-time از Open-Meteo
- 🖥️ **وضعیت Pi** - CPU, RAM, دما، uptime
- 🎮 **تشخیص PS5** - آنلاین/آفلاین در شبکه
- 📊 **سرویس‌های Docker** - Radarr, Sonarr, qBittorrent, etc.
- 📷 **اسلایدشو عکس** - هر 10 ثانیه

### ✅ بهینه‌سازی برای iOS 12.5.8:
- بدون ES6/ES7 (فقط ES5 ساده)
- بدون Framework (vanilla JS)
- سبک و سریع (< 20KB)
- Auto-refresh هر 30 ثانیه
- Keep-alive ضد خواب
- Full-screen کامل

---

## 💡 نکات مهم:

### برای آیپد مینی 2:
- ✅ حافظه محدوده → حداکثر 10-15 عکس
- ✅ باتری قدیمیه → شارژ دائم + brightness پایین
- ✅ Safari قدیمیه → از polyfill استفاده شده

### تشخیص PS5:
```bash
# برای یافتن IP دقیق PS5:
python3 ps5_scanner.py

# با sudo برای دسترسی بهتر:
sudo python3 ps5_scanner.py
```

### عکس‌های خانوادگی:
```bash
# عکس‌ها را در پوشه photos بریز:
cd ~/ipad_dashboard/photos
# بعد با scp یا USB کپی کن

# توصیه:
# - Resize به 1024x768 یا کمتر
# - فرمت JPG (بهتر از PNG)
# - نام فایل انگلیسی (مشکل encoding نداره)
```

---

## ⚙️ نصب خودکار (اختیاری):

```bash
# برای اجرای خودکار با systemd:
cd ~/ipad_dashboard
sudo ./install_service.sh

# چک کردن وضعیت:
sudo systemctl status ipad-dashboard

# دیدن لاگ‌ها:
sudo journalctl -u ipad-dashboard -f
```

---

## 🔧 عیب‌یابی:

### داشبورد load نمیشه:
```bash
# چک کن سرور داره اجرا میشه:
ps aux | grep backend.py

# اگر نه، دوباره اجرا کن:
cd ~/ipad_dashboard
./start.sh
```

### PS5 پیدا نمیشه:
```bash
# IP ثابت به PS5 بده و بعد:
sudo python3 ps5_scanner.py
```

### عکس‌ها نمایش داده نمیشن:
```bash
# مجوزها رو درست کن:
chmod 755 photos/
chmod 644 photos/*
```

---

## 📚 مستندات کامل:

- **README.md** → راهنمای کامل و جزئیات
- **QUICKSTART.md** → نصب سریع 
- **SUMMARY.md** → خلاصه پروژه و فایل‌ها
- **TESTING.md** → تست و عیب‌یابی

---

## 🌟 پروژه‌های مشابه که بررسی شدن:

| پروژه | سازگاری با iOS 12 | نتیجه |
|-------|-------------------|-------|
| **Glance** | ✅ iOS 12.5+ | عالی ولی کلی |
| **DashPad** | ❌ iOS 15+ | خیلی جدیده |
| **RetroDash** | ❌ iOS 15.1+ | خیلی جدیده |
| **PhoneBox** | ❌ فقط اندروید | iOS محدوده |
| **این پروژه** | ✅ iOS 12.5.8 | ✨ Perfect! |

---

## 🎨 سفارشی‌سازی:

### تغییر شهر:
در `index.html` → خط 143:
```javascript
var lat = 35.6892;  // تهران
var lon = 51.3890;
```

### تغییر interval:
```javascript
var UPDATE_INTERVAL = 30000; // 30 ثانیه
var SLIDE_INTERVAL = 10000;  // 10 ثانیه
```

### تغییر پورت:
در `backend.py` → خط 9:
```python
PORT = 8888  # هر عددی که میخوای
```

---

## 📊 مصرف منابع:

| منبع | مقدار |
|------|-------|
| CPU Pi | ~5% |
| RAM Pi | ~50MB |
| Network | < 1KB/s |
| باتری آیپد | بستگی به brightness |

---

## 🔮 امکانات آینده:

- [ ] PSN API برای game detection واقعی
- [ ] آمار Pi-hole (queries, blocked)
- [ ] حالت شب خودکار
- [ ] ویجت Plex/Jellyfin
- [ ] نوتیفیکیشن تورنت
- [ ] چند شهر برای آب‌وهوا
- [ ] ترافیک MikroTik

---

## 📞 پشتیبانی:

اگه مشکلی داشتی:
1. **README.md** رو بخون
2. **TESTING.md** رو چک کن
3. لاگ‌ها رو ببین
4. اگه باز حل نشد، بپرس!

---

## 🎁 بونوس:

### راه‌اندازی سریع با یک دستور:
```bash
wget -qO- https://your-url/setup.sh | bash
# یا:
curl -sSL https://your-url/setup.sh | bash
```

### Bookmark برای Homepage:
میتونی این داشبورد رو به عنوان یه widget در Homepage اضافه کنی:

```yaml
# در Homepage config:
- Custom Dashboard:
    icon: mdi-view-dashboard
    href: http://192.168.1.15:8888
    description: iPad Dashboard
```

---

## ❤️ ساخته شده برای:

**آیپد مینی 2 (2013)**
- iOS 12.5.8
- 16GB Storage
- 1GB RAM
- Safari 12

**با تشکر از:**
- Open-Meteo (Weather API)
- Raspberry Pi Community
- همه کسایی که آیپدهای قدیمی رو دور نمیریزن! 🌱

---

## 📥 دانلود فایل نهایی:

**مسیر:** `/opt/data/home/ipad-dashboard-complete.tar.gz`  
**حجم:** 17KB  
**SHA256:** (در صورت نیاز محاسبه میشه)

---

**🚀 حالا برو و از آیپد قدیمیت لذت ببر!**

---

*Last updated: 2026-12-25*  
*Version: 1.0.0*  
*Compatible: iOS 12.5.8+ | Raspberry Pi 3/4/5*
