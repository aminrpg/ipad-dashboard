# داشبورد آیپد مینی 2 - راهنمای نصب و راه‌اندازی

> **راهنمای تاریخی است، نه دستور نصب نسخه فعلی.** برای نسخه محلی ۲٫۲، مسیرها، پورت، امنیت و هشدار به‌روزرسانی [README اصلی](../README.md) را ببینید. بک‌اند پیش‌فرض بازی‌کردن PS5 را تشخیص نمی‌دهد. از به‌روزرسان قدیمی استفاده نکنید.

این داشبورد مخصوص آیپد مینی 2 با iOS 12.5.8 طراحی شده و شامل:
- ⏰ ساعت و تاریخ زنده
- 🌤️ آب‌و‌هوای تهران (Open-Meteo API)
- 🖥️ وضعیت Raspberry Pi (CPU, RAM, دما)
- 🎮 تشخیص PS5 در شبکه
- 📊 وضعیت سرویس‌های Docker (Radarr, Sonarr, etc.)
- 📷 اسلایدشو عکس‌های خانوادگی

## نصب روی Raspberry Pi

### 1. آپلود فایل‌ها به Pi

```bash
# روی مک یا کامپیوتر خودت:
scp -r /opt/data/cache/scratch/ipad_dashboard pi@192.168.1.15:~/

# یا روی Pi:
mkdir -p ~/ipad_dashboard
cd ~/ipad_dashboard
```

### 2. نصب وابستگی‌ها (اگر نیاز بود)

```bash
sudo apt update
sudo apt install python3 -y
```

### 3. ساخت پوشه عکس‌ها

```bash
cd ~/ipad_dashboard
mkdir -p photos
```

عکس‌های خانوادگی رو داخل پوشه `photos` بریز (JPG, PNG)

### 4. اجرای سرور

```bash
cd ~/ipad_dashboard
python3 backend.py
```

یا برای اجرا در پس‌زمینه:

```bash
nohup python3 backend.py > dashboard.log 2>&1 &
```

سرور روی پورت **8888** اجرا میشه.

## دسترسی از آیپد

### روش 1: مستقیم
1. Safari رو باز کن
2. برو به: `http://192.168.1.15:8888`
3. دکمه Share > Add to Home Screen
4. اسم بذار "داشبورد خانگی"
5. حالا مثل یه اپ کار میکنه!

### روش 2: با Homepage موجود
اگه Homepage داری، میتونی این داشبورد رو به عنوان یه bookmark/widget اضافه کنی.

## تنظیمات پیشرفته

### اجرای خودکار با systemd

```bash
sudo nano /etc/systemd/system/ipad-dashboard.service
```

محتوای فایل:

```ini
[Unit]
Description=iPad Dashboard Server
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/ipad_dashboard
ExecStart=/usr/bin/python3 /home/pi/ipad_dashboard/backend.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

فعال‌سازی:

```bash
sudo systemctl daemon-reload
sudo systemctl enable ipad-dashboard.service
sudo systemctl start ipad-dashboard.service
sudo systemctl status ipad-dashboard.service
```

### تغییر پورت

در فایل `backend.py`، خط `PORT = 8888` رو تغییر بده.

### افزودن دامنه local

اگه میخوای به جای IP از دامنه استفاده کنی:

```bash
# در فایل /etc/hosts روی Pi:
127.0.0.1 dashboard.local

# و روی آیپد، تو تنظیمات Wi-Fi > DNS، اضافه کن:
# 192.168.1.15
```

## تشخیص PS5

برای تشخیص دقیق‌تر PS5 و بازی در حال اجرا، نیاز به PSN API هست که پیچیده‌تر است.
فعلاً فقط presence در شبکه رو چک میکنه (ping).

برای بهبود:
1. IP ثابت به PS5 بده
2. از nmap برای scan پورت‌های PS5 استفاده کن
3. برای game detection، باید PSN API را پیاده کنی

## عیب‌یابی

### داشبورد load نمیشه
```bash
# چک کن سرور داره اجرا میشه:
ps aux | grep backend.py

# log ها رو ببین:
tail -f dashboard.log

# یا اگر systemd:
sudo journalctl -u ipad-dashboard.service -f
```

### عکس‌ها نمایش داده نمیشن
```bash
# چک کن عکس‌ها وجود دارن:
ls -lh ~/ipad_dashboard/photos/

# مجوزها رو درست کن:
chmod 644 ~/ipad_dashboard/photos/*
```

### سرویس‌ها offline نشون میده
```bash
# چک کن Docker داره اجرا میشه:
docker ps

# اگه permission error بود:
sudo usermod -aG docker pi
# بعد logout/login کن
```

## بهینه‌سازی برای آیپد قدیمی

### کاهش مصرف باتری
- Brightness رو کم کن
- Auto-Lock رو روی Never بذار (Settings > Display & Brightness)
- Background App Refresh رو خاموش کن

### جلوگیری از خاموش شدن صفحه
در Safari، بعد از Add to Home Screen، اپ به صورت full-screen اجرا میشه.
کد JavaScript داخل صفحه، هر 25 ثانیه یک keep-alive میفرسته.

### کاهش استفاده از حافظه
اگه آیپد کند شد:
- تعداد عکس‌ها رو کم کن (حداکثر 10-15 تا)
- `UPDATE_INTERVAL` رو از 30 ثانیه به 60 ثانیه افزایش بده

## امکانات اضافی (TODO)

- [ ] تشخیص دقیق بازی PS5 با PSN API
- [ ] نمایش پخش فعلی از Plex/Jellyfin
- [ ] نوتیفیکیشن برای تورنت‌های تمام شده
- [ ] نمایش آمار Pi-hole (تعداد query، blocked)
- [ ] حالت شب (تاریک‌تر برای شب)
- [ ] ویجت آب‌وهوای چند شهر

## مشارکت

اگه بهبودی اضافه کردی یا باگی پیدا کردی، شیر کن!

---

ساخته شده با ❤️ برای آیپد مینی 2 با 16GB حافظه و iOS 12.5.8
