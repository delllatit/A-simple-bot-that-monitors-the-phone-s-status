"""إعداد نظام السجلات: ملحقان دوّاران (أحداث + تحذيرات/أخطاء) يُرسلان عبر
Telegram عند بلوغ الحد الأقصى، ثم يُعاد تعيينهما من البداية، مع وحدة تحكم."""

import logging
import time
from logging.handlers import RotatingFileHandler

from phone_status_bot.core import config

logger = logging.getLogger("telegram_bot")

_configured = False


class _InfoOnlyFilter(logging.Filter):
    """يسمح فقط بسجلات INFO (الأحداث/الأفعال) داخل سجل الأحداث،
    حتى لا تتكرر التحذيرات/الأخطاء في الملفين."""

    def filter(self, record):
        return record.levelno == logging.INFO


class TelegramRotatingFileHandler(RotatingFileHandler):
    """ملف سجل دوّار: عند بلوغ الحد الأقصى يُرسل المحتوى إلى المسؤولين عبر
    Telegram ثم يُعاد تعيين الملف من البداية."""

    def __init__(self, filename, *args, admin_ids=None, label="سجل", **kwargs):
        super().__init__(filename, *args, **kwargs)
        self._admin_ids = tuple(admin_ids or config.ADMIN_IDS)
        self._label = label

    def doRollover(self):
        # أرسل المحتوى الحالي قبل إعادة التسمية/التفريغ حتى يصل كاملاً
        self._send_log_file()
        super().doRollover()

    def _send_log_file(self):
        if not self._admin_ids:
            return
        if self.stream is not None:
            try:
                self.stream.flush()
            except Exception:
                pass

        from phone_status_bot.core import state
        bot = state.bot
        if bot is None:
            logger.warning(
                "تعذر إرسال %s عبر Telegram: البوت غير جاهز بعد", self._label)
            return

        caption = (
            f"📄 <b>{self._label}</b>\n"
            f"بلغ الحد الأقصى ({self.maxBytes // 1024} KB) — جارٍ بدء سجل جديد.\n"
            f"🕓 {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )
        for admin_id in self._admin_ids:
            try:
                with open(self.baseFilename, "rb") as f:
                    bot.send_document(admin_id, f, caption=caption, parse_mode="HTML")
            except Exception as e:
                logger.error(
                    "فشل إرسال %s إلى %s: %s", self._label, admin_id, e)


def _make_file_handler(path, level, label):
    handler = TelegramRotatingFileHandler(
        path,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT,
        encoding="utf-8",
        label=label,
    )
    handler.setLevel(level)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    handler.setFormatter(formatter)
    return handler


def setup_logging():
    """تهيئة السجلات مرة واحدة فقط (idempotent)."""
    global _configured
    if _configured:
        return logger

    config.LOG_DIR.mkdir(parents=True, exist_ok=True)

    # ملحق الأحداث: الأفعال فقط (INFO)
    event_handler = _make_file_handler(
        config.EVENT_LOG_FILE, logging.INFO, "سجل الأحداث")
    event_handler.addFilter(_InfoOnlyFilter())
    # ملحق التحذيرات/الأخطاء: WARNING فأعلى
    error_handler = _make_file_handler(
        config.ERROR_LOG_FILE, logging.WARNING, "سجل الأخطاء")

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    console_handler.setFormatter(formatter)

    logger.setLevel(logging.INFO)
    logger.addHandler(event_handler)
    logger.addHandler(error_handler)
    logger.addHandler(console_handler)

    _configured = True
    return logger
