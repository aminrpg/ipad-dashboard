# تست و بررسی عملکرد

## 1. تست سرور backend

```bash
# اجرای سرور در حالت تست
cd ~/ipad_dashboard
python3 backend.py

# در ترمینال دیگر، تست APIها:
curl http://localhost:8888/api/pi-status
curl http://localhost:8888/api/services
curl http://localhost:8888/api/photos
curl http://localhost:8888/api/ps5-status
```

## 2. تست از مرورگر روی Pi

```bash
# نصب lynx (text browser) اگر نداری:
sudo apt install lynx -y

# تست صفحه اصلی:
lynx http://localhost:8888

# یا با curl ساده:
curl -I http://localhost:8888
```

## 3. تست از شبکه (کامپیوتر دیگر)

```bash
# Replace 192.168.1.15 با IP واقعی Pi
curl http://192.168.1.15:8888/api/pi-status

# یا در مرورگر:
# http://192.168.1.15:8888
```

## 4. تست عملکرد API

### Pi Status API
باید بازگرداند:
```json
{
  "status": "online",
  "cpu": "15.2%",
  "memory": "45.8%",
  "temperature": "52.3°C",
  "uptime": "up 2 days, 5 hours"
}
```

### Services API
باید بازگرداند:
```json
{
  "services": [
    {"name": "Radarr", "status": "online"},
    {"name": "Sonarr", "status": "online"},
    ...
  ]
}
```

### Photos API
باید بازگرداند:
```json
{
  "photos": ["/photos/image1.jpg", "/photos/image2.jpg"],
  "count": 2
}
```

## 5. تست PS5 Scanner

```bash
# اجرای اسکن شبکه:
python3 ps5_scanner.py

# با sudo برای دسترسی بهتر:
sudo python3 ps5_scanner.py

# با شبکه سفارشی:
python3 ps5_scanner.py 192.168.1
```

نتیجه باید PS5 رو پیدا کنه (اگر روشنه):
```
✅ Found 1 PS5 device(s):
  IP: 192.168.1.42
  Port: 9295
  MAC: AA:BB:CC:DD:EE:FF
```

## 6. تست روی آیپد

### Checklist:
- [ ] صفحه load میشه؟
- [ ] ساعت بروزرسانی میشه؟
- [ ] آب‌وهوا نمایش داده میشه؟
- [ ] وضعیت Pi نشون داده میشه؟
- [ ] سرویس‌ها لیست میشن؟
- [ ] عکس‌ها نمایش داده میشن؟
- [ ] PS5 status چک میشه؟
- [ ] Add to Home Screen کار میکنه؟

### مشکلات متداول:

#### صفحه سفید:
```bash
# چک کن سرور داره اجرا میشه:
ps aux | grep backend.py

# چک کن پورت باز هست:
netstat -tuln | grep 8888
```

#### API خطا میده:
```bash
# لاگ‌ها رو ببین:
tail -f dashboard.log

# یا با systemd:
journalctl -u ipad-dashboard -f
```

#### عکس‌ها load نمیشن:
```bash
# چک کن فرمت عکس‌ها درسته:
file photos/*

# چک کن مجوزها درست هست:
ls -la photos/

# درست کردن مجوزها:
chmod 755 photos/
chmod 644 photos/*
```

## 7. تست Performance

### مصرف CPU روی Pi:
```bash
top -p $(pgrep -f backend.py)
```

باید زیر 10% CPU باشه (در حالت idle)

### مصرف RAM:
```bash
ps aux | grep backend.py | awk '{print $6/1024 " MB"}'
```

باید حدود 30-50 MB باشه

### تست Load:
```bash
# 10 درخواست همزمان:
for i in {1..10}; do
  curl http://localhost:8888/api/pi-status &
done
wait

# چک کن سرور respond میکنه
```

## 8. تست Keep-Alive روی آیپد

1. داشبورد رو باز کن
2. 5 دقیقه صبر کن
3. چک کن آیپد خاموش نشده
4. ساعت باید همچنان بروزرسانی بشه

## 9. تست Auto-Refresh

1. یکی از سرویس‌ها رو stop کن
2. صبر کن 30 ثانیه
3. باید status تغییر کنه به offline

## 10. Load Testing (اختیاری)

```bash
# نصب apache bench:
sudo apt install apache2-utils -y

# تست با 100 درخواست، 10 همزمان:
ab -n 100 -c 10 http://localhost:8888/api/pi-status

# نتیجه باید بدون خطا باشه
```

## Expected Results:

✅ **Response Time:** < 100ms برای API calls  
✅ **CPU Usage:** < 10% در حالت عادی  
✅ **RAM Usage:** < 100MB  
✅ **Uptime:** 24/7 بدون crash  
✅ **Network:** < 1KB/s traffic در حالت idle  

## Debug Mode

برای debug بیشتر، می‌تونی backend.py رو با verbose اجرا کنی:

```python
# در backend.py، تغییر بده:
def log_message(self, format, *args):
    # Detailed logging
    print(f"[{datetime.now()}] {self.client_address[0]} - {format % args}")
```

یا با Python debugger:

```bash
python3 -m pdb backend.py
```

---

**اگه همه تست‌ها OK بودن، آماده استفاده‌ی واقعیه! 🎉**
