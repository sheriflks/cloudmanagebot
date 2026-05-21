import os
import logging
import threading
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from config import TELEGRAM_BOT_TOKEN
from handlers.menu import start, button_callback, handle_text_input, handle_photo_input

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)

WEBAPP_URL = os.environ.get("WEBAPP_URL", "")


def run_webapp():
    """Run Flask webapp in background thread"""
    from webapp.app import app
    app.run(host="127.0.0.1", port=8090, debug=False)


def main():
    # Start WebApp server in background
    if WEBAPP_URL:
        t = threading.Thread(target=run_webapp, daemon=True)
        t.start()
        logging.info(f"🌐 WebApp running at {WEBAPP_URL}")

    # Telegram bot
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_input))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo_input))

    logging.info("🚀 Multi-Cloud Manager Bot started")
    app.run_polling()


if __name__ == "__main__":
    main()
