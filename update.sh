#!/bin/bash
# Auto-update script for iPad Dashboard
# این اسکریپت آخرین نسخه را از GitHub دریافت و نصب می‌کند

set -e

REPO="aminrpg/ipad-dashboard"
INSTALL_DIR="$HOME/ipad_dashboard"
BACKUP_DIR="$HOME/ipad_dashboard_backup_$(date +%Y%m%d_%H%M%S)"

echo "🔄 iPad Dashboard Auto-Update"
echo "================================"
echo ""

# بررسی اتصال به اینترنت
if ! ping -c 1 github.com &> /dev/null; then
    echo "❌ خطا: اتصال به اینترنت برقرار نیست"
    exit 1
fi

# دریافت نسخه فعلی
if [ -f "$INSTALL_DIR/index.html" ]; then
    CURRENT_VERSION=$(grep -oP 'نسخه \K[0-9.]+' "$INSTALL_DIR/index.html" | head -1)
    echo "📌 نسخه فعلی: $CURRENT_VERSION"
else
    echo "⚠️  نسخه فعلی یافت نشد"
    CURRENT_VERSION="unknown"
fi

# دریافت آخرین نسخه از GitHub
echo ""
echo "📥 دریافت آخرین نسخه..."
LATEST_RELEASE=$(curl -s "https://api.github.com/repos/$REPO/releases/latest" | grep '"tag_name"' | cut -d'"' -f4)

if [ -z "$LATEST_RELEASE" ]; then
    echo "❌ خطا: نمی‌توان آخرین نسخه را دریافت کرد"
    exit 1
fi

echo "🆕 آخرین نسخه: $LATEST_RELEASE"

# بررسی نیاز به آپدیت
if [ "v$CURRENT_VERSION" = "$LATEST_RELEASE" ]; then
    echo ""
    echo "✅ شما آخرین نسخه را دارید!"
    exit 0
fi

echo ""
read -p "آیا می‌خواهید آپدیت کنید؟ (y/n): " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ آپدیت لغو شد"
    exit 0
fi

# توقف سرور در حال اجرا
echo ""
echo "🛑 توقف سرور..."
if [ -f "$INSTALL_DIR/stop.sh" ]; then
    cd "$INSTALL_DIR"
    ./stop.sh 2>/dev/null || true
fi

# بکاپ گرفتن
echo ""
echo "💾 ایجاد بکاپ..."
if [ -d "$INSTALL_DIR" ]; then
    cp -r "$INSTALL_DIR" "$BACKUP_DIR"
    echo "✅ بکاپ ذخیره شد: $BACKUP_DIR"
fi

# دانلود نسخه جدید
echo ""
echo "📥 دانلود نسخه $LATEST_RELEASE..."
cd /tmp
wget -q "https://github.com/$REPO/releases/download/$LATEST_RELEASE/ipad-dashboard.tar.gz" -O ipad-dashboard-new.tar.gz

if [ $? -ne 0 ]; then
    echo "❌ خطا در دانلود"
    exit 1
fi

# استخراج و نصب
echo ""
echo "📦 استخراج فایل‌ها..."
tar xzf ipad-dashboard-new.tar.gz

echo ""
echo "🔄 نصب نسخه جدید..."

# حفظ تنظیمات PSN اگر وجود داشته باشد
if [ -f "$INSTALL_DIR/psn_config.json" ]; then
    echo "💾 حفظ تنظیمات PSN..."
    cp "$INSTALL_DIR/psn_config.json" /tmp/psn_config_backup.json
fi

# حفظ تنظیمات PS5 اگر وجود داشته باشد
if [ -f "$INSTALL_DIR/ps5_config.json" ]; then
    echo "💾 حفظ تنظیمات PS5..."
    cp "$INSTALL_DIR/ps5_config.json" /tmp/ps5_config_backup.json
fi

# حفظ عکس‌ها
if [ -d "$INSTALL_DIR/photos" ] && [ "$(ls -A $INSTALL_DIR/photos)" ]; then
    echo "💾 حفظ عکس‌ها..."
    mkdir -p /tmp/photos_backup
    cp -r "$INSTALL_DIR/photos/"* /tmp/photos_backup/
fi

# پاک کردن نسخه قدیمی
rm -rf "$INSTALL_DIR"

# نصب نسخه جدید
mv ipad_dashboard "$INSTALL_DIR"

# بازگردانی تنظیمات و عکس‌ها
if [ -f "/tmp/psn_config_backup.json" ]; then
    mv /tmp/psn_config_backup.json "$INSTALL_DIR/psn_config.json"
    echo "✅ تنظیمات PSN بازگردانی شد"
fi

if [ -f "/tmp/ps5_config_backup.json" ]; then
    mv /tmp/ps5_config_backup.json "$INSTALL_DIR/ps5_config.json"
    echo "✅ تنظیمات PS5 بازگردانی شد"
fi

if [ -d "/tmp/photos_backup" ]; then
    mkdir -p "$INSTALL_DIR/photos"
    cp -r /tmp/photos_backup/* "$INSTALL_DIR/photos/"
    rm -rf /tmp/photos_backup
    echo "✅ عکس‌ها بازگردانی شد"
fi

# پاکسازی
rm -f /tmp/ipad-dashboard-new.tar.gz

# اجرای سرور
echo ""
echo "🚀 راه‌اندازی سرور..."
cd "$INSTALL_DIR"
chmod +x *.sh
./start.sh

echo ""
echo "✅ آپدیت با موفقیت انجام شد!"
echo ""
echo "📌 نسخه قبلی: $CURRENT_VERSION"
echo "🆕 نسخه جدید: ${LATEST_RELEASE#v}"
echo ""
echo "💾 بکاپ قدیمی: $BACKUP_DIR"
echo ""
echo "🌐 داشبورد در http://$(hostname -I | awk '{print $1}'):8888 در دسترس است"
