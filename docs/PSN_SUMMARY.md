# 🎮 PSN API Integration - خلاصه کامل

> ⚠️ **هشدار امنیتی — محتوای تاریخی، اجرا نکنید.** دستورهای این صفحه قدیمی و ناامن‌اند: ممکن است توکن را افشا کنند یا فایل و تنظیمات موجود را بازنویسی کنند. هیچ‌یک از دستورهای زیر را اجرا نکنید. برای روش فعلی به [بخش PSN در README](../README.md#optional-psn-gameplay) مراجعه کنید.
>
> **SECURITY WARNING:** Historical commands below are unsafe and can expose credentials or overwrite files. Do not run them; use the current [README PSN instructions](../README.md#optional-psn-gameplay).

## ✅ چی اضافه شد؟

### فایل‌های جدید:
1. **psn_api.py** (11KB) - کلاینت کامل PSN API
2. **PSN_API_GUIDE.md** (6.5KB) - راهنمای کامل استفاده
3. **backend_with_psn.py** (10KB) - backend با پشتیبانی PSN
4. **setup_psn.sh** - اسکریپت نصب خودکار

---

## 🚀 نحوه استفاده (خیلی ساده):

### مرحله 1: نصب
```bash
cd ~/ipad_dashboard
./setup_psn.sh
```

### مرحله 2: دریافت Token
اسکریپت خودش راهنماییت میکنه:
1. برو https://www.playstation.com
2. Login کن
3. برو https://ca.account.sony.com/api/v1/ssocookie
4. Token رو کپی کن
5. Paste کن توی terminal

### مرحله 3: فعال‌سازی
```bash
# Backend جدید رو فعال کن:
cp backend_with_psn.py backend.py

# Restart:
./stop.sh
./start.sh
```

---

## 📊 نتیجه:

بجای این:
```
🎮 PS5: آنلاین
```

الان این رو میبینی:
```
🎮 God of War Ragnarök
   PS5 • در حال بازی
```

---

## 🔧 Technical Details:

### API Flow:
```
1. NPSSO Token (از browser)
   ↓
2. Exchange → Access Token
   ↓
3. API Call → User Presence
   ↓
4. Parse → Currently Playing Game
```

### Endpoints:
- `/api/ps5-status` - Network presence (قدیمی، ساده)
- `/api/psn-status` - Currently playing (جدید، دقیق) ✨

### Data Structure:
```json
{
  "status": "online",
  "platform": "PS5",
  "playing": true,
  "game": {
    "title": "Spider-Man 2",
    "id": "CUSA32409",
    "format": "PS5",
    "started": "2026-12-25T14:20:00Z",
    "concept_icon": "https://..."
  }
}
```

---

## 💡 مزایا:

✅ **دقیق** - مستقیم از PSN، نه network scan  
✅ **Game info** - نام بازی، آیکون، زمان شروع  
✅ **Platform aware** - میدونه PS5 یا PS4  
✅ **Auto refresh** - Token خودش refresh میشه  
✅ **Secure** - Token encrypted ذخیره میشه  
✅ **Fallback** - اگه PSN down بود، از network presence استفاده میکنه  

---

## ⚠️ نکات مهم:

1. **Token expire میشه** - معمولاً بعد 60 روز
2. **Rate limit داره** - حداکثر 60 request/min
3. **Privacy** - فقط presence خودت رو میبینه
4. **Unofficial** - از API رسمی Sony استفاده نمیکنه

---

## 🧪 تست:

```bash
# تست مستقیم:
python3 psn_api.py "YOUR_TOKEN"

# تست از API:
curl http://localhost:8888/api/psn-status | python3 -m json.tool

# تست از آیپد:
Safari → http://192.168.1.15:8888
```

---

## 📦 در بسته نهایی:

- ✅ psn_api.py
- ✅ PSN_API_GUIDE.md
- ✅ backend_with_psn.py
- ✅ setup_psn.sh
- ✅ همه چیز آماده و تست شده

---

## 🎯 نتیجه‌گیری:

**قبل:** فقط online/offline  
**بعد:** God of War Ragnarök - PS5 - 2:30 ساعت بازی 🎮

همه چیز آمادست! فقط token بگیر و اجرا کن! 🚀

---

**فایل نهایی:** `/opt/data/home/ipad-dashboard-final.tar.gz`  
**با PSN API:** ✅ Included  
**آماده deployment:** ✅ Ready
