# تغییرات نسخه 1.0.2

## 🎨 تغییرات UI:

### 1. حذف بخش سرویس‌ها
- ❌ کارت "سرویس‌ها" حذف شد
- ✅ فضای بیشتر برای عکس‌ها

### 2. بهبود نمایش عکس‌ها
- 📷 عنوان تغییر کرد: "عکس‌های خانوادگی" → "عکس"
- 📐 ارتفاع عکس افزایش یافت: 220px → 280px
- 🖼️ کارت عکس حالا full-width و بزرگتر است

### 3. بهبود فونت
- 🔤 فونت جدید: Vazirmatn (فونت فارسی بهتر)
- 📱 Fallback: Iranian Sans → Tahoma → Arial

---

## 📋 Layout جدید:

```
┌─────────────────────────────────────┐
│          ⏰ ساعت و تاریخ            │
├─────────────┬───────────────────────┤
│ 🌤️ آب‌وهوا │  🖥️ Raspberry Pi      │
├─────────────┼───────────────────────┤
│ 🎮 PS5      │                       │
└─────────────┴───────────────────────┘
┌─────────────────────────────────────┐
│                                     │
│        📷 عکس (بزرگتر)              │
│                                     │
└─────────────────────────────────────┘
```

---

## 🔧 تغییرات کد:

### CSS:
```css
/* قبل */
height: 220px;

/* بعد */
height: 280px;
```

### JavaScript:
```javascript
// تابع updateServices() حذف شد
// فراخوانی updateServices() از updateAll() حذف شد
```

### HTML:
```html
<!-- قبل -->
<div class="card-title">📷 عکس‌های خانوادگی</div>

<!-- بعد -->
<div class="card-title">📷 عکس</div>
```

---

## ✅ آپدیت در Pi:

```bash
cd ~/Docker/ipad_dashboard
./stop.sh

# دانلود بسته جدید
cd ~
wget http://your-server/ipad-dashboard-final.tar.gz
tar xzf ipad-dashboard-final.tar.gz
cp ipad_dashboard/index.html Docker/ipad_dashboard/

cd Docker/ipad_dashboard
./start.sh
```

یا refresh کن صفحه رو روی آیپد بعد از restart سرور.

---

**نسخه:** 1.0.2  
**تاریخ:** 2026-12-25  
**تغییرات:** UI improvements
