"""إعدادات البوت: تحميل .env والتحقق من القيم الحرجة.

جميع القيم قابلة للضبط عبر متغيرات البيئة أو ملف .env:

- TELEGRAM_BOT_TOKEN   : توكن البوت (إلزامي)
- ADMIN_ID             : معرف المسؤول أو قائمة معرفات مفصولة بفواصل (إلزامي)
- BOT_LOG_FILE         : المسار الأساسي للسجلات (افتراضي: ~/bot-logs/mybot.log) —
                         منه يُشتقّ اسم سجل الأحداث والأخطاء
- BOT_EVENT_LOG_FILE   : مسار سجل الأحداث (كل فعل، مستوى INFO فأعلى)
- BOT_ERROR_LOG_FILE   : مسار سجل التحذيرات/الأخطاء (مستوى WARNING فأعلى)
- LOG_MAX_BYTES       : الحد الأقصى لحجم كل ملف سجل بالبايت قبل إرساله
                         وإعادة تعيينه (افتراضي: 1000000 = 1 م.ب.)
- LOG_BACKUP_COUNT    : عدد النسخ الاحتياطية المحلية بعد الإرسال (افتراضي: 1)
- BATTERY_CHECK_INTERVAL: فترة مراقبة البطارية بالثواني (افتراضي: 1800)
- RECORD_MAX_SECONDS   : الحد الأقصى لمدة التسجيل الصوتي (افتراضي: 600)
- RATE_LIMIT_WINDOW    : النافذة الزمنية لحد الطلبات لكل مستخدم بالثواني (افتراضي: 3)
- SMS_SECRET           : المفتاح السري لبوابة استقبال SMS (اختياري؛ يُولَّد عشوائياً إن غاب)
- SMS_GATEWAY_PORT     : منفذ بوابة استقبال SMS (افتراضي: 8765، مربوط على 127.0.0.1 فقط)
"""

import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ================== ثوابت المشروع ==================
APP_NAME = "Phone Status Monitor Bot"

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_IDS_RAW = os.getenv("ADMIN_ID", "").strip()
ADMIN_IDS = {
    int(x)
    for x in re.split(r"[,\s]+", ADMIN_IDS_RAW)
    if x.strip().lstrip("-").isdigit()
}

LOG_FILE = os.getenv("BOT_LOG_FILE", str(Path.home() / "bot-logs" / "mybot.log"))
LOG_DIR = Path(LOG_FILE).parent
_BASE_LOG_NAME = Path(LOG_FILE).stem

# ملحقان منفصلان: سجل الأحداث وسجل التحذيرات/الأخطاء
EVENT_LOG_FILE = os.getenv(
    "BOT_EVENT_LOG_FILE", str(LOG_DIR / f"{_BASE_LOG_NAME}_events.log"))
ERROR_LOG_FILE = os.getenv(
    "BOT_ERROR_LOG_FILE", str(LOG_DIR / f"{_BASE_LOG_NAME}_errors.log"))
LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", "1000000"))  # 1 م.ب.
LOG_BACKUP_COUNT = max(1, int(os.getenv("LOG_BACKUP_COUNT", "1")))
BATTERY_CHECK_INTERVAL = int(os.getenv("BATTERY_CHECK_INTERVAL", "1800"))
RECORD_MAX_SECONDS = int(os.getenv("RECORD_MAX_SECONDS", "600"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "3"))
EVENT_CHECK_INTERVAL = int(os.getenv("EVENT_CHECK_INTERVAL", "15"))

# بوابة استقبال SMS (تعمل على loopback فقط في الوضع الافتراضي)
# ملاحظة: التوكن والمفتاح يُقرأان من البيئة — إذا كنت تصدّرهما من ~/.bashrc
# عبر export فلن يحتاج المشروع ملف .env إطلاقاً (load_dotenv لا يستبدل القيم الموجودة).
SMS_SECRET = os.getenv("SMS_SECRET", "").strip()
SMS_GATEWAY_PORT = int(os.getenv("SMS_GATEWAY_PORT", "8765"))
# حد الطلبات للبوابة: عدد الطلبات الأقصى داخل النافذة الزمنية (بالثواني)
SMS_RATE_MAX = int(os.getenv("SMS_RATE_MAX", "10"))
SMS_RATE_WINDOW = int(os.getenv("SMS_RATE_WINDOW", "60"))

# عتبات تنبيه البطارية (من الأعلى إلى الأدنى)
BATTERY_THRESHOLDS = [60, 50, 40, 30]

# مجلد العمل المشترك (سجلات وملفات تسجيل صوتي)
DATA_DIR = LOG_DIR
RECORDING_DIR = DATA_DIR

# مسارات افتراضية خاصة ببيئة Termux
TERMUX_PREFIX = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")
TERMUX_TMPDIR = os.environ.get("TMPDIR", f"{TERMUX_PREFIX}/tmp")


def validate_settings():
    """التحقق من الإعدادات الحرجة عند بدء التشغيل؛ يرفع SystemExit برسالة واضحة."""
    if not BOT_TOKEN:
        raise SystemExit("❌ لم يتم العثور على TELEGRAM_BOT_TOKEN داخل ملف .env أو البيئة.")
    if not ADMIN_IDS:
        raise SystemExit(
            "❌ قيمة ADMIN_ID غير صحيحة أو فارغة. يجب أن تكون رقمًا مثل: 6002823280 "
            "(أو قائمة مفصولة بفواصل)"
        )
