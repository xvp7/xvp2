import os
import json
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

# ===============================
# ======= Basic Settings ========
# ===============================

BOT_TOKEN = os.getenv("BOT_TOKEN")  # يجب ضبطه كمتغير بيئة
ADMIN_ID = 1234567890               # ضع آيدي حسابك الشخصي هنا

DB_FILE = "users_db.json"           # لتخزين mapping الرسائل ↔ المستخدمين

# ===============================
# ======= Database Helpers ======
# ===============================

def load_database():
    """Load the database from a JSON file."""
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_database(data):
    """Save the database to a JSON file."""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

message_mapping = load_database()

# ===============================
# ======= Handlers ===============
# ===============================

async def handle_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Forward messages from users to admin and store mapping."""
    user = update.message.from_user
    chat_id = update.message.chat.id

    # تجاهل رسائل الادمن في هذا الهاندلر
    if user.id == ADMIN_ID:
        return

    # 1️⃣ معلومات المستخدم مع إيموجيات
    user_info = (
        f"📩 **New Message Received**\n\n"
        f"👤 Name: {user.first_name}\n"
        f"🔗 Username: @{user.username if user.username else 'N/A'}\n"
        f"🆔 User ID: `{user.id}`"
    )
    await context.bot.send_message(chat_id=ADMIN_ID, text=user_info, parse_mode="Markdown")

    # 2️⃣ إعادة توجيه الرسالة للادمن
    forwarded = await context.bot.forward_message(
        chat_id=ADMIN_ID,
        from_chat_id=chat_id,
        message_id=update.message.message_id
    )

    # 3️⃣ حفظ mapping الرسالة ↔ المستخدم
    message_mapping[str(forwarded.message_id)] = chat_id
    save_database(message_mapping)

    # 4️⃣ تأكيد للمستخدم
    await update.message.reply_text("✅ Your message has been received. I will reply as soon as possible.")

async def handle_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Allow the admin to reply to forwarded user messages."""
    if update.message.reply_to_message:
        reply_msg_id = str(update.message.reply_to_message.message_id)

        # العثور على المستخدم الأصلي من قاعدة البيانات
        target_chat_id = message_mapping.get(reply_msg_id)

        # fallback: إذا لم نجد، نحاول استخدام forward_from
        if not target_chat_id and update.message.reply_to_message.forward_from:
            target_chat_id = update.message.reply_to_message.forward_from.id

        if target_chat_id:
            try:
                await context.bot.copy_message(
                    chat_id=target_chat_id,
                    from_chat_id=ADMIN_ID,
                    message_id=update.message.message_id
                )
                await update.message.reply_text("🚀 Your reply has been sent successfully!")

            except Exception as e:
                await update.message.reply_text(f"❌ Failed to send reply: {e}")

        else:
            await update.message.reply_text("❌ Could not identify the original user from the database.")

    else:
        await update.message.reply_text("💡 To reply to a user, use (Reply) on their forwarded message.")

# ===============================
# ======= Bot Startup ===========
# ===============================

print("---------------------------")
print("✅ Bot is online and secure")
print("---------------------------")

# ===============================
# ======= Run the Bot ===========
# ===============================

app = ApplicationBuilder().token(BOT_TOKEN).build()

# لجميع رسائل المستخدمين
app.add_handler(MessageHandler(filters.ALL & (~filters.User(user_id=ADMIN_ID)), handle_user))

# لجميع رسائل الادمن
app.add_handler(MessageHandler(filters.User(user_id=ADMIN_ID), handle_admin))

# تشغيل البوت باستمرار
app.run_polling(drop_pending_updates=True)
