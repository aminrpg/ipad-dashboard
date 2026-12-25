# راهنمای دانلود و نصب فونت Vazirmatn

فونت Vazirmatn یک فونت فارسی مدرن و زیبا است که از Google Fonts قابل دسترسی است.

## روش 1: استفاده از Google Fonts CDN (توصیه میشه)

در `index.html`، قبل از تگ `</head>` اضافه کن:

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700&display=swap" rel="stylesheet">
```

## روش 2: دانلود Local (برای offline)

### دانلود:
1. برو: https://fonts.google.com/specimen/Vazirmatn
2. کلیک "Download family"
3. فایل ZIP دانلود میشه

### نصب روی Pi:
```bash
mkdir -p ~/ipad_dashboard/fonts
cd ~/ipad_dashboard/fonts
unzip ~/Downloads/Vazirmatn.zip
```

### استفاده در CSS:
```css
@font-face {
    font-family: 'Vazirmatn';
    src: url('/fonts/Vazirmatn-Regular.ttf') format('truetype');
    font-weight: 400;
    font-style: normal;
}

@font-face {
    font-family: 'Vazirmatn';
    src: url('/fonts/Vazirmatn-Bold.ttf') format('truetype');
    font-weight: 700;
    font-style: normal;
}

body {
    font-family: 'Vazirmatn', Tahoma, Arial, sans-serif;
}
```

## نکته:

فونت فعلی از Google Fonts CDN لود میشه، پس نیاز به نصب نیست.
اگه میخوای offline باشه، از روش 2 استفاده کن.

**لینک:** https://fonts.google.com/specimen/Vazirmatn
