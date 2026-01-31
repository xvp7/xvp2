import os
import json
import logging
import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

# --- الإعدادات ---
TOKEN = os.getenv("TOKEN")
# تحويل الآيدي لرقم صحيح فوراً عند القراءة
ADMIN_ID = int(os.getenv("ADMIN_ID")) if os.getenv("ADMIN_ID") else None

DB_FILE = "users_db.json"
logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f: return json.load(f)
    return {}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f: json.dump(data, f, indent=4)

message_mapping = load_db()

async def handle_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or update.message.from_user.id == ADMIN_ID: return
    
    user = update.message.from_user
    # محاولة إرسال التنبيه للآدمن
    try:
        user_info = f"📩 **رسالة جديدة**\n👤 الاسم: {user.first_name}\n🆔 الآيدي: `{user.id}`"
        await context.bot.send_message(chat_id=ADMIN_ID, text=user_info, parse_mode="Markdown")
        
        forwarded = await context.bot.forward_message(chat_id=ADMIN_ID, from_chat_id=update.message.chat.id, message_id=update.message.message_id)
        message_mapping[str(forwarded.message_id)] = update.message.chat.id
        save_db(message_mapping)
        
        await update.message.reply_text("✅ تم استلام رسالتك.")
    except Exception as e:
        logging.error(f"خطأ في إرسال الرسالة للآدمن: {e}")

async def handle_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.reply_to_message: return
    target_id = message_mapping.get(str(update.message.reply_to_message.message_id))
    if target_id:
        try:
            await context.bot.copy_message(chat_id=target_id, from_chat_id=ADMIN_ID, message_id=update.message.message_id)
            await update.message.reply_text("🚀 تم الرد!")
        except Exception as e:
            await update.message.reply_text(f"❌ فشل الرد: {e}")

if __name__ == "__main__":
    if not TOKEN or not ADMIN_ID:
        print("❌ تأكد من ضبط TOKEN و ADMIN_ID في Railway!")
    else:
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(MessageHandler(filters.ALL & (~filters.User(user_id=ADMIN_ID)), handle_user))
        app.add_handler(MessageHandler(filters.User(user_id=ADMIN_ID), handle_admin))
        print("🚀 البوت انطلق...")
        app.run_polling(drop_pending_updates=True)
