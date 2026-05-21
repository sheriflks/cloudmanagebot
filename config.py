import os

# Bot (hanya ini yang perlu di-set oleh admin bot)
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
DB_ENCRYPTION_KEY = os.environ.get("DB_ENCRYPTION_KEY", "")
ADMIN_USER_IDS = [int(x) for x in os.environ.get("ADMIN_USER_IDS", "").split(",") if x]
