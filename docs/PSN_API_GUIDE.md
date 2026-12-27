# راهنمای استفاده از PSN API

> ⚠️ **هشدار امنیتی — محتوای تاریخی، اجرا نکنید.** دستورهای این صفحه قدیمی و ناامن‌اند: ممکن است توکن را افشا کنند یا فایل و تنظیمات موجود را بازنویسی کنند. هیچ‌یک از دستورهای زیر را اجرا نکنید. برای روش فعلی به [بخش PSN در README](../README.md#optional-psn-gameplay) مراجعه کنید.
>
> **SECURITY WARNING:** Historical commands below are unsafe and can expose credentials or overwrite files. Do not run them; use the current [README PSN instructions](../README.md#optional-psn-gameplay).

## 🎮 دریافت بازی در حال اجرا روی PS5

### مرحله 1: نصب وابستگی

```bash
pip3 install requests
# یا:
python3 -m pip install requests
```

### مرحله 2: دریافت NPSSO Token

1. **مرورگر باز کن** و برو به:
   ```
   https://www.playstation.com/
   ```

2. **Login کن** با PSN account خودت

3. بعد login، برو این آدرس:
   ```
   https://ca.account.sony.com/api/v1/ssocookie
   ```

4. یه JSON میبینی مثل این:
   ```json
   {"npsso":"v3.1.A1B2C3D4E5F6..."}
   ```

5. **کپی کن** اون رشته طولانی رو (بدون گیومه)

⚠️ **مهم:** این token خصوصیه! به کسی نده و به هیچ سایت بیگانه‌ای ارسال نکن.

### مرحله 3: تست اولیه

```bash
cd ~/ipad_dashboard

# اجرای تست با token خودت:
python3 psn_api.py "v3.1.YOUR_NPSSO_TOKEN_HERE"
```

**خروجی موفق:**
```
🔐 Getting access token...
✅ Access token obtained
💾 Config saved to psn_config.json
🎮 Getting presence for YourPSNID...

📊 Result:
{
  "status": "online",
  "platform": "PS5",
  "playing": true,
  "game": {
    "title": "God of War Ragnarök",
    "id": "CUSA34281",
    "format": "PS5",
    "started": "2026-12-25T10:30:00Z"
  }
}

🎮 Currently Playing: God of War Ragnarök
   Platform: PS5
   Format: PS5
```

### مرحله 4: اضافه کردن به Backend

فایل `backend.py` رو ویرایش کن:

```python
# در backend.py اضافه کن:
from psn_api import PSNAPI

# در __init__:
self.psn = None
if os.path.exists('psn_config.json'):
    self.psn = PSNAPI()

# اضافه کردن endpoint جدید:
def handle_psn_status(self):
    """Get PS5 currently playing game via PSN API"""
    if not self.psn:
        self.send_json({
            'status': 'not_configured',
            'message': 'PSN API not configured'
        })
        return
    
    try:
        result = self.psn.get_currently_playing()
        self.send_json(result)
    except Exception as e:
        self.send_json({
            'status': 'error',
            'message': str(e)
        }, 500)

# در do_GET اضافه کن:
elif path == '/api/psn-status':
    self.handle_psn_status()
```

### مرحله 5: بروزرسانی Frontend

در `index.html` بجای `/api/ps5-status` از `/api/psn-status` استفاده کن:

```javascript
function updatePS5Status() {
    fetch(API_BASE + '/api/psn-status')
        .then(function(response) { return response.json(); })
        .then(function(data) {
            var contentElem = document.getElementById('ps5Content');
            
            if (data.status === 'online' && data.playing) {
                // داره بازی میکنه
                document.getElementById('ps5Status').className = 'status-indicator status-online';
                contentElem.innerHTML = 
                    '<div class="ps5-game">' +
                    '<div class="ps5-game-title">' + data.game.title + '</div>' +
                    '<small style="opacity: 0.8;">' + data.platform + ' • ' + data.game.format + '</small>' +
                    '</div>';
            } else if (data.status === 'online') {
                // آنلاینه ولی بازی نمیکنه
                document.getElementById('ps5Status').className = 'status-indicator status-online';
                contentElem.innerHTML = '<div style="text-align: center;">آنلاین<br><small>در حال بازی نیست</small></div>';
            } else {
                // آفلاین
                document.getElementById('ps5Status').className = 'status-indicator status-offline';
                contentElem.innerHTML = '<div style="text-align: center; opacity: 0.7;">آفلاین</div>';
            }
        })
        .catch(function(error) {
            document.getElementById('ps5Status').className = 'status-indicator status-offline';
        });
}
```

## 🔄 Refresh خودکار Token

Token بعد مدتی expire میشه. کد خودش خودکار refresh میکنه:

```python
# psn_api.py خودش این کار رو میکنه:
def ensure_token(self):
    if token_expired:
        self.refresh_access_token()
```

## 🧪 تست

```bash
# تست مستقیم:
python3 psn_api.py "YOUR_NPSSO_TOKEN"

# تست از طریق API:
curl http://localhost:8888/api/psn-status | python3 -m json.tool
```

## 📊 نمونه خروجی‌های مختلف

### در حال بازی:
```json
{
  "status": "online",
  "platform": "PS5",
  "playing": true,
  "game": {
    "title": "Spider-Man 2",
    "id": "CUSA32409",
    "format": "PS5",
    "started": "2026-12-25T14:20:00Z"
  }
}
```

### آنلاین ولی بازی نمیکنه:
```json
{
  "status": "online",
  "platform": "PS5",
  "playing": false,
  "message": "Online but not playing"
}
```

### آفلاین:
```json
{
  "status": "offline",
  "message": "User is offline"
}
```

## ⚠️ نکات امنیتی

1. **NPSSO Token خصوصیه** - هیچوقت commit نکن به git
2. **Token expire میشه** - معمولاً بعد 60 روز باید دوباره بگیری
3. **Rate Limit داره** - بیش از 60 request در دقیقه نزن
4. **Config فایل** - `psn_config.json` رو در `.gitignore` بذار

## 🔐 Secure Storage

برای امنیت بیشتر، token رو encrypt کن:

```python
# با cryptography:
from cryptography.fernet import Fernet

key = Fernet.generate_key()
cipher = Fernet(key)

# Encrypt
encrypted_token = cipher.encrypt(npsso_token.encode())

# Decrypt
decrypted_token = cipher.decrypt(encrypted_token).decode()
```

## 📝 TODO برای آینده

- [ ] Cache کردن نتایج (refresh هر 30 ثانیه کافیه)
- [ ] Fallback به network detection اگه PSN API fail کرد
- [ ] نمایش آیکون بازی (game.concept_icon)
- [ ] Trophy tracking
- [ ] Friend activity

## 🆘 عیب‌یابی

### Error: "Invalid NPSSO token"
→ Token expire شده، دوباره از website بگیر

### Error: "Failed to get access token"
→ Check کن login هستی به PSN

### Empty game list
→ مطمئن شو PS5 روشنه و داری بازی میکنی

### Rate limit error
→ کمتر request بزن، cache استفاده کن

---

**نکته:** این روش رسمی Sony نیست و ممکنه در آینده تغییر کنه.
برای استفاده تجاری، از PlayStation Official API استفاده کن.
