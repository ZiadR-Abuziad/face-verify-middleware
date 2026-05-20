"""
Telegram Face Verification Bot with Liveness Detection
"""

import base64
import logging
import httpx

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Face Verification Bot*\n\n"
        "Send me a photo of an employee and I will verify their identity.\n\n"
        "📸 Just send a photo — no commands needed.\n\n"
        "🛡️ Liveness detection is active — fake photos will be rejected.",
        parse_mode="Markdown"
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Verifying... please wait.")

    try:
        photo = update.message.photo[-1]
        file = await context.bot.get_file(photo.file_id)
        photo_bytes = await file.download_as_bytearray()
        image_b64 = base64.b64encode(photo_bytes).decode("utf-8")

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{settings.MIDDLEWARE_URL}/verify",
                json={"image_base64": image_b64}
            )
            resp.raise_for_status()
            result = resp.json()

        message = result.get("message", "")
        liveness = result.get("liveness")
        liveness_str = f"{liveness * 100:.1f}%" if liveness is not None else "N/A"

        # Spoof detected
        if "Spoof" in message or "spoof" in message:
            reply = (
                f"🚨 *Spoof Detected!*\n\n"
                f"This appears to be a fake photo or screen capture.\n"
                f"🛡️ Liveness score: {liveness_str}\n\n"
                f"❌ Authentication rejected for security."
            )

        # Matched
        elif result.get("matched"):
            confidence = result.get("confidence", 0) * 100
            reply = (
                f"✅ *Match Found!*\n\n"
                f"👤 Name: *{result.get('user_name', 'Unknown')}*\n"
                f"🆔 User ID: `{result.get('user_id', '')}`\n"
                f"📊 Confidence: *{confidence:.1f}%*\n"
                f"🛡️ Liveness: {liveness_str}\n\n"
                f"✔️ Authentication successful."
            )

        # No match
        else:
            confidence = result.get("confidence", 0) * 100
            reply = (
                f"🚫 *No Match Found*\n\n"
                f"This person is not enrolled in the system.\n"
                f"📊 Best score: {confidence:.1f}%\n"
                f"🛡️ Liveness: {liveness_str}\n\n"
                f"❌ Authentication failed."
            )

        await update.message.reply_text(reply, parse_mode="Markdown")

    except httpx.ConnectError:
        await update.message.reply_text(
            "⚠️ Cannot connect to the verification server.\n"
            "Please make sure the middleware is running."
        )
    except Exception as e:
        logger.error(f"Error processing photo: {e}")
        await update.message.reply_text("❌ Something went wrong. Please try again.")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📸 Please send a *photo* — I only process face images.",
        parse_mode="Markdown"
    )


def main():
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN not set in .env file")
        return

    print("🤖 Starting Telegram Face Verification Bot...")
    print(f"🌐 Middleware URL: {settings.MIDDLEWARE_URL}")
    print("🛡️ Liveness detection: ACTIVE")
    print("✅ Bot is running — press Ctrl+C to stop\n")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
