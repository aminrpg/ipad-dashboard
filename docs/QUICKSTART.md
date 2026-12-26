# راهنمای سریع نصب

> **راهنمای تاریخی است، نه دستور نصب نسخه فعلی.** برای اجرای نسخه محلی ۲٫۲، مسیرهای صحیح و هشدار به‌روزرسانی [README اصلی](../README.md) را ببینید. از به‌روزرسان قدیمی استفاده نکنید.

## گام 1: دانلود فایل‌ها روی Raspberry Pi

```bash
# روی Raspberry Pi:
cd ~
wget http://192.168.1.X:XXXX/ipad-dashboard.tar.gz
# یا با scp از مک:
# scp ~/ipad-dashboard.tar.gz pi@192.168.1.15:~/

# استخراج فایل‌ها
mkdir -p ~/ipad_dashboard
tar xzf ipad-dashboard.tar.gz -C ~/ipad_dashboard
cd ~/ipad_dashboard
```

## گام 2: اجرای سرور

```bash
python3 backend.py
```

## گام 3: باز کردن روی آیپد

1. Safari → `http://192.168.1.15:8888`
2. دکمه Share (مربع با فلش) → **Add to Home Screen**
3. اسم بذار: **داشبورد خانگی**
4. روی آیکون روی صفحه اصلی کلیک کن

## اجرای خودکار با systemd

```bash
# کپی فایل service
sudo cp ipad-dashboard.desktop /etc/xdg/autostart/

# یا با systemd:
sudo tee /etc/systemd/system/ipad-dashboard.service > /dev/null <<EOF
[Unit]
Description=iPad Dashboard Server
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/ipad_dashboard
ExecStart=/usr/bin/python3 /home/pi/ipad_dashboard/backend.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable ipad-dashboard
sudo systemctl start ipad-dashboard
```

## اسکن PS5

```bash
# برای یافتن PS5 در شبکه:
python3 ps5_scanner.py

# با sudo برای دسترسی بهتر:
sudo python3 ps5_scanner.py
```

## افزودن عکس‌ها

```bash
# عکس‌ها را در پوشه photos بریز:
cd ~/ipad_dashboard/photos
# سپس با scp یا USB عکس‌ها را کپی کن
```

---

**آدرس داشبورد:** http://192.168.1.15:8888

✅ سازگار با iOS 12.5.8 و Safari قدیمی  
✅ بدون نیاز به اکانت یا سرویس ابری  
✅ همه چیز local و روی شبکه خودت
