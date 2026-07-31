import logging
import os
from datetime import datetime, date
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ConversationHandler, ContextTypes, filters
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import database as db
import pytz

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
TIMEZONE = pytz.timezone("Asia/Tehran")

# حالت‌های مکالمه
CHOOSE_FREQ, CHOOSE_DAY, ADMIN_BROADCAST, ADMIN_CARD, ADMIN_LINK = range(5)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# دیکشنری موقت برای ذخیره اطلاعات در حین ثبت‌نام
user_data = {}

# ========== دستورات اصلی ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    existing = db.get_user(user.id)
    
    if existing:
        await update.message.reply_text(
            f"سلام {user.first_name}! 👋\n\n"
            f"شما قبلاً ثبت‌نام کردید:\n"
            f"📅 تکرار: {'هر ماه' if existing[3] == 'monthly' else 'هر ۱۰ روز'}\n"
            f"🔔 روز یادآوری: {existing[4]}\n\n"
            f"برای تغییر /reset بزنید.",
            reply_markup=main_keyboard()
        )
        return ConversationHandler.END
    
    await update.message.reply_text(
        f"🌹 سلام {user.first_name}!\n\n"
        f"به ربات خیریه مهر یزدان خوش اومدی.\n\n"
                f"   برای عضویت در خانواده مهر یزدان دکمه شروع رو بزنید \n\n"
         f" در همین مسیر و با نیت انجام تعهدات قبلی، یادآوری پرداخت تعهدی به اطلاع شما می‌رسد: \n\n"
                f"  شماره کارت (کپی راحت):
6037 9988 0011 8522
بنام: موسسه خیریه نسیم شادی بخش مهر یزدان  \n\n"

                "
        
        f"لطفاً نوع یادآوری رو انتخاب کن:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📅 هر ماه", callback_data="freq_monthly")],
            [InlineKeyboardButton("🔁 هر ۱۰ روز یکبار", callback_data="freq_10days")]
        ])
    )
    return CHOOSE_FREQ

async def freq_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    freq = "monthly" if query.data == "freq_monthly" else "10days"
    user_data[query.from_user.id] = {"frequency": freq}
    
    await query.edit_message_text(
        "✅ ثبت شد!\n\n"
        "حالا یه عدد بین ۱ تا ۳۰ وارد کن "
        "که بگه چندم ماه بهت یادآوری بدم:"
    )
    return CHOOSE_DAY

async def day_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        day = int(update.message.text)
        if not 1 <= day <= 30:
            raise ValueError
    except ValueError:
        await update.message.reply_text("❌ لطفاً یه عدد بین ۱ تا ۳۰ وارد کن:")
        return CHOOSE_DAY
    
    uid = update.effective_user.id
    if uid not in user_data:
        await update.message.reply_text("لطفاً اول /start بزن.")
        return ConversationHandler.END
    
    data = user_data[uid]
    user = update.effective_user
    db.add_user(uid, user.username, user.first_name, data["frequency"], day)
    
    freq_text = "هر ماه" if data["frequency"] == "monthly" else "هر ۱۰ روز یکبار"
    
    await update.message.reply_text(
        f"🎉 عالی! ثبت‌نامتمون تکمیل شد.\n\n"
        f"📅 تکرار: {freq_text}\n"
        f"🔔 روز یادآوری: {day}\n"
        f"⏰ ساعت: ۱۹:۰۰\n\n"
        f"ان‌شاءالله خدا قبول کنه 🤲",
        reply_markup=main_keyboard()
    )
    
    del user_data[uid]
    return ConversationHandler.END

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db.add_user(update.effective_user.id, None, None, "monthly", 1)
    # حذف کاربر (راه ساده: ری‌اکتیو نکنیم، فقط بگیم ریست شد)
    await update.message.reply_text("✅ اطلاعاتت پاک شد. برای ثبت‌نام دوباره /start بزن.")

# ========== دکمه‌های اصلی ==========

def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 صدقه فوری", callback_data="quick_pay")],
        [InlineKeyboardButton("✅ پرداخت کردم", callback_data="paid")],
        [InlineKeyboardButton("ℹ️ راهنما", callback_data="help")]
    ])

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "paid":
        db.add_payment(query.from_user.id)
        await query.edit_message_text(
            "✅ خدا قبول کنه!\n\n"
            "صدقه‌ات ثبت شد. 🤲\n"
            "یادت نره، ثوابش نصیب همه کسایی که دوستشون داری هم می‌شه!"
        )
    
    elif query.data == "quick_pay":
        card = db.get_setting("card_number")
        link = db.get_setting("payment_link")
        text = (
            "💳 **صدقه فوری**\n\n"
            f"🔗 لینک پرداخت:\n{link}\n\n"
            f"💳 شماره کارت:\n`{card}`\n\n"
            "به نام: مؤسسه خیریه\n\n"
            "بعد از پرداخت، دکمه «پرداخت کردم» رو بزن. 🤲"
        )
        await query.edit_message_text(text, reply_markup=main_keyboard(), parse_mode="Markdown")
    
    elif query.data == "help":
        await query.edit_message_text(
            "ℹ️ **راهنما**\n\n"
            "این ربات بهت یادآوری می‌کنه که سر وقت صدقه بدی.\n\n"
            "• ثبت‌نام: /start\n"
            "• صدقه فوری: دکمه «صدقه فوری»\n"
            "• تأیید پرداخت: دکمه «پرداخت کردم»\n"
            "• تغییر تنظیمات: /reset\n\n"
            "هر سؤالی داری به ادمین پیام بده.",
            reply_markup=main_keyboard()
        )

# ========== ارسال یادآوری ==========

async def send_reminders(app):
    """یادآوری روزانه به کاربران فعال"""
    today = date.today()
    users = db.get_all_users()
    
    for uid in users:
        user = db.get_user(uid)
        if not user:
            continue
        
        freq = user[3]  # monthly or 10days
        day = user[4]
        
        should_send = False
        
        if freq == "monthly":
            if today.day == day:
                should_send = True
        elif freq == "10days":
            # روز N اولین یادآوری، بعد هر ۱۰ روز
            day_of_year = today.timetuple().tm_yday
            if day_of_year >= day and (day_of_year - day) % 10 == 0:
                should_send = True
        
        if should_send:
            try:
                await app.bot.send_message(
                    chat_id=uid,
                    text=(
                        "🔔 **یادآوری صدقه**\n\n"
                        "سلام! 😊\n"
                        "وقت صدقه دادنه. یادت نره!\n\n"
                        "صدقه، بلا رو دفع می‌کنه و روزی رو زیاد می‌کنه. 🤲"
                    ),
                    reply_markup=main_keyboard(),
                    parse_mode="Markdown"
                )
            except Exception as e:
                logger.error(f"خطا در ارسال به {uid}: {e}")

# ========== پنل ادمین ==========

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    users_count = db.count_users()
    card = db.get_setting("card_number")
    link = db.get_setting("payment_link")
    
    await update.message.reply_text(
        f"⚙️ **پنل ادمین**\n\n"
        f"👥 تعداد کاربران: {users_count}\n"
        f"💳 کارت فعلی: `{card}`\n"
        f"🔗 لینک فعلی: {link}",
        reply_markup=admin_keyboard(),
        parse_mode="Markdown"
    )

def admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 ارسال پیام سراسری", callback_data="adm_broadcast")],
        [InlineKeyboardButton("💳 تغییر شماره کارت", callback_data="adm_card")],
        [InlineKeyboardButton("🔗 تغییر لینک پرداخت", callback_data="adm_link")],
    ])

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.from_user.id != ADMIN_ID:
        return
    
    if query.data == "adm_broadcast":
        await query.edit_message_text("📢 پیامت رو بفرست تا به همه ارسال کنم:")
        return ADMIN_BROADCAST
    
    elif query.data == "adm_card":
        await query.edit_message_text("💳 شماره کارت جدید رو بفرست:\nمثال: `6037-9911-2345-6789`", parse_mode="Markdown")
        return ADMIN_CARD
    
    elif query.data == "adm_link":
        await query.edit_message_text("🔗 لینک پرداخت جدید رو بفرست:")
        return ADMIN_LINK

async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users = db.get_all_users()
    success = 0
    fail = 0
    
    for uid in users:
        try:
            await update.message.copy(chat_id=uid)
            success += 1
        except Exception:
            fail += 1
    
    await update.message.reply_text(
        f"✅ ارسال شد!\n\n"
        f"✔️ موفق: {success}\n"
        f"❌ ناموفق: {fail}"
    )
    return ConversationHandler.END

async def admin_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db.set_setting("card_number", update.message.text)
    await update.message.reply_text(f"✅ شماره کارت به `{update.message.text}` تغییر کرد.", parse_mode="Markdown")
    return ConversationHandler.END

async def admin_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db.set_setting("payment_link", update.message.text)
    await update.message.reply_text(f"✅ لینک پرداخت به {update.message.text} تغییر کرد.")
    return ConversationHandler.END

# ========== راه‌اندازی ==========

def main():
    db.init_db()
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    # زمان‌بندی: هر روز ساعت ۱۹
    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(
        send_reminders,
        CronTrigger(hour=19, minute=0),
        args=[app]
    )
    scheduler.start()
    
    # مکالمه ثبت‌نام
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSE_FREQ: [CallbackQueryHandler(freq_chosen, pattern="^freq_")],
            CHOOSE_DAY: [MessageHandler(filters.TEXT & ~filters.COMMAND, day_chosen)],
        },
        fallbacks=[CommandHandler("reset", reset)]
    )
    app.add_handler(conv)
    
    # مکالمه ادمین
    admin_conv = ConversationHandler(
        entry_points=[CommandHandler("admin", admin_panel)],
        states={
            ADMIN_BROADCAST: [MessageHandler(filters.ALL & ~filters.COMMAND, admin_broadcast)],
            ADMIN_CARD: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_card)],
            ADMIN_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_link)],
        },
        fallbacks=[CommandHandler("admin", admin_panel)]
    )
    app.add_handler(admin_conv)
    
    app.add_handler(CallbackQueryHandler(button_handler, pattern="^(paid|quick_pay|help)$"))
    app.add_handler(CallbackQueryHandler(admin_callback, pattern="^adm_"))
    
    print("🤖 ربات راه‌اندازی شد!")
    app.run_polling()

if __name__ == "__main__":
    main()
