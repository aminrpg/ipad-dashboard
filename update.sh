#!/bin/bash
# Auto-update script for iPad Dashboard
# این اسکریپت آخرین نسخه را از GitHub دریافت و نصب می‌کند

set -e

REPO="aminrpg/ipad-dashboard"
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKUP_DIR="${INSTALL_DIR}_backup_$(date +%Y%m%d_%H%M%S)"
TEMP_DIR="/tmp/ipad-dashboard-update-$$"

echo "🔄 iPad Dashboard Auto-Update"
echo "================================"
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "⚠️  Don't run this with sudo"
    echo "   Run as normal user: ./update.sh"
    exit 1
fi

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
if [ "$CURRENT_VERSION" = "${LATEST_RELEASE#v}" ]; then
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
mkdir -p "$TEMP_DIR"
cd "$TEMP_DIR"
wget -q --show-progress "https://github.com/$REPO/releases/latest/download/ipad-dashboard.tar.gz"

if [ $? -ne 0 ]; then
    echo "❌ خطا در دانلود"
    rm -rf "$TEMP_DIR"
    exit 1
fi

# استخراج و نصب
echo ""
echo "📦 استخراج فایل‌ها..."
tar xzf ipad-dashboard.tar.gz

echo ""
echo "🔄 نصب نسخه جدید..."

# حفظ عکس‌ها
if [ -d "$INSTALL_DIR/src/photos" ]; then
    echo "📸 نگهداری عکس‌ها..."
    cp -r "$INSTALL_DIR/src/photos/"* "$TEMP_DIR/src/photos/" 2>/dev/null || true
fi

# حفظ تنظیمات
if [ -f "$INSTALL_DIR/config.json" ]; then
    echo "⚙️  نگهداری تنظیمات..."
    cp "$INSTALL_DIR/config.json" "$TEMP_DIR/config.json"
fi

# حفظ تنظیمات PSN
if [ -f "$INSTALL_DIR/psn_config.json" ]; then
    echo "💾 حفظ تنظیمات PSN..."
    cp "$INSTALL_DIR/psn_config.json" "$TEMP_DIR/psn_config.json"
fi

# جایگزینی فایل‌ها
echo "🔄 کپی فایل‌های جدید..."
rsync -av --delete "$TEMP_DIR/" "$INSTALL_DIR/"

# پاکسازی
rm -rf "$TEMP_DIR"

echo ""
echo "✅ آپدیت با موفقیت انجام شد!"
echo ""
echo "📌 نسخه قبلی: $CURRENT_VERSION"
echo "🆕 نسخه جدید: ${LATEST_RELEASE#v}"
echo ""
echo "💾 بکاپ قدیمی: $BACKUP_DIR"
echo ""
echo "🌐 داشبورد در http://$(hostname -I | awk '{print $1}'):8888 در دسترس است"
