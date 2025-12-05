
from flask import Flask, request
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)
import re
import asyncio

# ------------------------- Utility -------------------------

def fa_to_en_digits(text):
    fa = "۰۱۲۳۴۵۶۷۸۹"
    en = "0123456789"
    trans = str.maketrans(fa, en)
    return text.translate(trans)

# ------------------------- Texts -------------------------

TEXT_HOURS = """⏰ *ساعت کاری*
همه روزه و ایام تعطیل از ساعت ۱۱ تا ۱۹

رزرو الزامی نیست.
فقط قبل از تشریف‌فرمایی تماس بگیرید یا استوری اینستاگرام را چک کنید تا رزرو اختصاصی نباشد.
"""

TEXT_PRICES = """🎉 *تعرفه‌ها (هزار تومان)*

تا یک ساعت: ۳۹۰  
یک ساعت و نیم: ۵۸۰  
دو ساعت: ۷۰۰  
دو ساعت و نیم: ۸۵۰  
سه ساعت: ۹۷۰  
بعد از ۳ ساعت، نیم‌ساعت اضافی: ۱۳۰  
زیپ‌لاین: هر دور اضافی ۸۰  

⭕ با هر بار ورود، یک دور زیپ‌لاین رایگان
"""

TEXT_OFFERS = """✨ *تخفیف‌ها*

۱۵٪ برای خواهر یا برادر  
۲۰٪ گروهی (۵ تا ۱۰ نفر) — فقط با رزرو قبلی

🔥 با کارت وفاداری تخفیف‌های بیشتری دریافت کنید
"""

TEXT_SUB_PACK = """🎫 *پکیج‌های اشتراک*

۱۰ ساعته – ۲ ماه اعتبار – ۳,۵۰۰,۰۰۰  
۲۰ ساعته – ۳ ماه – ۶,۶۰۰,۰۰۰  
۳۰ ساعته – ۴ ماه – ۹,۰۰۰,۰۰۰
"""

TEXT_ADDRESS = """📍 *نشانی*
سعادت‌آباد، نرسیده به پل مدیریت، بعد از دانشگاه امام صادق (ع)  
ابتدای خیابان دیندار، خانه کودک نیلا

📌 *لوکیشن:*
https://maps.app.goo.gl/sRaPPYKGCewiEvYj9
"""

TEXT_CONTACT = """📞 *تماس با ما*

021-88385814  
09203910121  

📱 *رزرو تولد:*  
0935-9879255 (تماس یا واتساپ)
"""

TEXT_FACILITATOR = """
خدمات تسهیلگر اختصاصی در خانه بازی

🔹 رزرو این خدمت حداقل ۲۴ ساعت قبل از زمان مورد نظر الزامی است.
"""

TEXT_ABOUT = """🌱 *درباره ما*
خانه کودک نیلا
"""

TEXT_PANSION = """✨ *پانسیون خانه کودک نیلا*"""

# ------------------------- Menu -------------------------

from telegram import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    keyboard = [
        [
            InlineKeyboardButton("⏰ ساعت کاری", callback_data="hours"),
            InlineKeyboardButton("💰 نرخ‌نامه", callback_data="prices")
        ],
        [
            InlineKeyboardButton("🎁 تخفیف‌ها", callback_data="offers"),
            InlineKeyboardButton("🎫 پکیج اشتراک", callback_data="sub_pack")
        ],
        [
            InlineKeyboardButton("📍 نشانی", callback_data="address"),
            InlineKeyboardButton("📞 تماس با ما", callback_data="contact")
        ],
        [
            InlineKeyboardButton("👤 تسهیگر اختصاصی", callback_data="facilitator"),
            InlineKeyboardButton("👥 رزرو گروهی", callback_data="group")
        ],
        [
            InlineKeyboardButton("🏫 پانسیون نیلا", callback_data="pansion"),
            InlineKeyboardButton("📚 دوره‌های آموزشی", url="https://nilakids.ir/edu")
        ],
        [
            InlineKeyboardButton("🎂 پکیج تولد", url="https://nilakids.ir/birthday"),
            InlineKeyboardButton("☕ منوی کافه", url="https://nilakids.ir/cafe")
        ],
        [
            InlineKeyboardButton("ℹ️ درباره ما", callback_data="about")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# ------------------------- Multi-step Form -------------------------

STEP_DATE, STEP_COUNT, STEP_NAME, STEP_PHONE = range(4)

async def start_group_reserve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["reserve"] = {}
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("❌ لغو", callback_data="cancel_form")]])
    await query.message.reply_text("📅 لطفاً *روز و ساعت مراجعه* را وارد کنید:", parse_mode="Markdown", reply_markup=keyboard)
    return STEP_DATE

async def step_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["reserve"]["date"] = update.message.text
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("❌ لغو", callback_data="cancel_form")]])
    await update.message.reply_text("👥 چند نفر هستید؟", reply_markup=keyboard)
    return STEP_COUNT

async def step_count(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["reserve"]["count"] = update.message.text
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("❌ لغو", callback_data="cancel_form")]])
    await update.message.reply_text("👶 *نام یکی از بچه‌ها* را وارد کنید:", parse_mode="Markdown", reply_markup=keyboard)
    return STEP_NAME

async def step_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["reserve"]["child_name"] = update.message.text
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("❌ لغو", callback_data="cancel_form")]])
    await update.message.reply_text("📞 *شماره تماس* معتبر وارد کنید:", parse_mode="Markdown", reply_markup=keyboard)
    return STEP_PHONE

async def step_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = fa_to_en_digits(update.message.text.replace(" ", ""))
    if not re.match(r"09\d{9}$", phone):
        await update.message.reply_text("❌ شماره معتبر نیست! دوباره وارد کنید.")
        return STEP_PHONE

    context.user_data["reserve"]["phone"] = phone
    r = context.user_data["reserve"]

    GROUP_CHAT_ID = -5046297545
    text = (
        "📩 *درخواست رزرو گروهی جدید*\n\n"
        f"📅 روز و ساعت: {r['date']}\n"
        f"👥 تعداد: {r['count']}\n"
        f"👶 کودک: {r['child_name']}\n"
        f"📞 شماره: {r['phone']}\n"
        f"👤 کاربر: @{update.message.from_user.username} (ID: {update.message.from_user.id})"
    )

    await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=text, parse_mode="Markdown")
    await update.message.reply_text("🎉 رزرو با موفقیت ثبت شد.\nدر صورت تغییر برنامه لطفاً با شماره زیر تماس بگیرید:\n۰۲۱۸۸۳۸۵۸۱۴", reply_markup=main_menu())
    return ConversationHandler.END

async def cancel_form(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.pop("reserve", None)
    await query.message.reply_text("❌ رزرو لغو شد.", reply_markup=main_menu())
    return ConversationHandler.END

# ------------------------- Auto Reply -------------------------

async def text_auto_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    answers = {
        "آدرس": TEXT_ADDRESS, "کجاست": TEXT_ADDRESS, "لوکیشن": TEXT_ADDRESS,
        "قیمت": TEXT_PRICES, "نرخ": TEXT_PRICES, "هزینه": TEXT_PRICES,
        "بازید": TEXT_HOURS, "باز هستید": TEXT_HOURS, "ساعت کاری": TEXT_HOURS,
        "تخفیف": TEXT_OFFERS, "پانسیون": TEXT_PANSION,
    }
    for k in answers:
        if k in text:
            await update.message.reply_text(answers[k], parse_mode="Markdown", reply_markup=main_menu())
            return
    await update.message.reply_text("لطفاً از منو یکی از گزینه‌ها را انتخاب کنید 😊", reply_markup=main_menu())

# ------------------------- Start -------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام 👋 لطفاً یک گزینه را انتخاب کنید:", reply_markup=main_menu())

# ------------------------- Button Handler -------------------------

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "group":
        return await start_group_reserve(update, context)
    data_map = {
        "hours": TEXT_HOURS, "prices": TEXT_PRICES, "offers": TEXT_OFFERS,
        "sub_pack": TEXT_SUB_PACK, "address": TEXT_ADDRESS, "contact": TEXT_CONTACT,
        "facilitator": TEXT_FACILITATOR, "about": TEXT_ABOUT, "pansion": TEXT_PANSION,
    }
    await query.message.reply_text(data_map.get(query.data, "متن یافت نشد."), parse_mode="Markdown", reply_markup=main_menu())

# ------------------------- Flask + Webhook -------------------------

BOT_TOKEN = ""  # ← توکن را اینجا بگذار

app = Flask(__name__)

application = Application.builder().token(BOT_TOKEN).build()
application.add_handler(ConversationHandler(
    entry_points=[CallbackQueryHandler(start_group_reserve, pattern="group")],
    states={
        STEP_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, step_date)],
        STEP_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, step_count)],
        STEP_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, step_name)],
        STEP_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, step_phone)],
    },
    fallbacks=[CallbackQueryHandler(cancel_form, pattern="cancel_form")],
    per_message=False,
))
application.add_handler(CommandHandler("start", start))
application.add_handler(CallbackQueryHandler(button_handler))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_auto_reply))

@app.post("/webhook")
def webhook():
    data = request.get_json(force=True)
    update = Update.de_json(data, application.bot)
    asyncio.run(application.process_update(update))
    return "OK"

@app.get("/")
def home():
    return "Bot Running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
