import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)

# ==================== SOZLAMALAR ====================
BOT_TOKEN = "8699612451:AAGTpHSxPBZS5PKGFycsldWpjs0Q_-3QtRg"

# Savdo tarixini saqlash (oddiy ro'yxat - haqiqiy loyihada DB ishlatiladi)
trade_history = []

# Risk kalkulyator holatlari
RISK_BALANCE, RISK_PERCENT, RISK_ENTRY, RISK_STOP = range(4)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# ==================== /start BUYRUG'I ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("📊 Risk Kalkulyator", callback_data="risk"),
            InlineKeyboardButton("📜 Savdo Tarixi", callback_data="tarix"),
        ],
        [
            InlineKeyboardButton("📡 Signal Yuborish", callback_data="signal"),
            InlineKeyboardButton("ℹ️ Yordam", callback_data="yordam"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "👋 *Assalomu alaykum!*\n\n"
        "🤖 *Trading Bot* ga xush kelibsiz!\n\n"
        "Quyidagi funksiyalardan birini tanlang:",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )

# ==================== INLINE TUGMALAR ====================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "risk":
        await query.message.reply_text(
            "📊 *Risk Kalkulyator*\n\n"
            "/risk buyrug'ini yuboring va hisoblashni boshlang.",
            parse_mode="Markdown"
        )
    elif query.data == "tarix":
        await show_history(query.message, context)
    elif query.data == "signal":
        await query.message.reply_text(
            "📡 *Signal Yuborish*\n\n"
            "Signal yuborish uchun quyidagi formatdan foydalaning:\n\n"
            "`/signal BTCUSDT BUY 65000 63000 68000`\n\n"
            "Format: `/signal JUFT YO'NALISH KIRISH STOP TARGET`",
            parse_mode="Markdown"
        )
    elif query.data == "yordam":
        await query.message.reply_text(
            "ℹ️ *Yordam*\n\n"
            "📌 Buyruqlar ro'yxati:\n\n"
            "/start — Asosiy menyu\n"
            "/risk — Risk kalkulyator\n"
            "/tarix — Savdo tarixi\n"
            "/signal — Signal yuborish\n"
            "/help — Yordam\n\n"
            "🔗 Muammo bo'lsa admin bilan bog'laning.",
            parse_mode="Markdown"
        )

# ==================== RISK KALKULYATOR ====================
async def risk_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📊 *Risk Kalkulyator*\n\n"
        "💰 Hisobingiz balansini kiriting (USDT):\n\n"
        "Misol: `1000`",
        parse_mode="Markdown"
    )
    return RISK_BALANCE

async def risk_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        balance = float(update.message.text)
        context.user_data['balance'] = balance
        await update.message.reply_text(
            f"✅ Balans: *{balance} USDT*\n\n"
            "📉 Necha foiz risk qilmoqchisiz? (1-5 tavsiya)\n\n"
            "Misol: `2`",
            parse_mode="Markdown"
        )
        return RISK_PERCENT
    except ValueError:
        await update.message.reply_text("❌ Iltimos, faqat raqam kiriting!")
        return RISK_BALANCE

async def risk_percent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        percent = float(update.message.text)
        context.user_data['percent'] = percent
        await update.message.reply_text(
            f"✅ Risk: *{percent}%*\n\n"
            "📈 Kirish narxini kiriting:\n\n"
            "Misol: `65000`",
            parse_mode="Markdown"
        )
        return RISK_ENTRY
    except ValueError:
        await update.message.reply_text("❌ Iltimos, faqat raqam kiriting!")
        return RISK_PERCENT

async def risk_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        entry = float(update.message.text)
        context.user_data['entry'] = entry
        await update.message.reply_text(
            f"✅ Kirish: *{entry}*\n\n"
            "🛑 Stop Loss narxini kiriting:\n\n"
            "Misol: `63000`",
            parse_mode="Markdown"
        )
        return RISK_STOP
    except ValueError:
        await update.message.reply_text("❌ Iltimos, faqat raqam kiriting!")
        return RISK_ENTRY

async def risk_stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        stop = float(update.message.text)
        balance = context.user_data['balance']
        percent = context.user_data['percent']
        entry = context.user_data['entry']

        risk_amount = balance * (percent / 100)
        price_diff = abs(entry - stop)

        if price_diff == 0:
            await update.message.reply_text("❌ Kirish va Stop Loss narxlari bir xil bo'lmasligi kerak!")
            return ConversationHandler.END

        position_size = risk_amount / price_diff
        stop_percent = (price_diff / entry) * 100

        await update.message.reply_text(
            f"📊 *Risk Hisob-kitobi*\n\n"
            f"💰 Balans: `{balance} USDT`\n"
            f"⚠️ Risk: `{percent}%` = `{risk_amount:.2f} USDT`\n"
            f"📈 Kirish: `{entry}`\n"
            f"🛑 Stop Loss: `{stop}` ({stop_percent:.2f}%)\n\n"
            f"📦 *Pozitsiya hajmi: {position_size:.4f}*\n\n"
            f"✅ Bu savdoda maksimal zarar: `{risk_amount:.2f} USDT`",
            parse_mode="Markdown"
        )
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text("❌ Iltimos, faqat raqam kiriting!")
        return RISK_STOP

async def risk_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Risk kalkulyator bekor qilindi.")
    return ConversationHandler.END

# ==================== SAVDO TARIXI ====================
async def show_history(message, context):
    if not trade_history:
        await message.reply_text(
            "📜 *Savdo Tarixi*\n\n"
            "Hozircha hech qanday savdo yo'q.\n\n"
            "Signal yuborish uchun:\n"
            "`/signal BTCUSDT BUY 65000 63000 68000`",
            parse_mode="Markdown"
        )
        return

    history_text = "📜 *Savdo Tarixi*\n\n"
    for i, trade in enumerate(trade_history[-10:], 1):
        emoji = "🟢" if trade['direction'] == "BUY" else "🔴"
        history_text += (
            f"{i}. {emoji} *{trade['pair']}* {trade['direction']}\n"
            f"   📈 Kirish: `{trade['entry']}`\n"
            f"   🛑 Stop: `{trade['stop']}`\n"
            f"   🎯 Target: `{trade['target']}`\n\n"
        )

    await message.reply_text(history_text, parse_mode="Markdown")

async def tarix_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_history(update.message, context)

# ==================== SIGNAL ====================
async def signal_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args

    if len(args) < 5:
        await update.message.reply_text(
            "📡 *Signal Yuborish*\n\n"
            "Format: `/signal JUFT YO'NALISH KIRISH STOP TARGET`\n\n"
            "Misol:\n"
            "`/signal BTCUSDT BUY 65000 63000 68000`\n"
            "`/signal ETHUSDT SELL 3500 3600 3200`",
            parse_mode="Markdown"
        )
        return

    pair = args[0].upper()
    direction = args[1].upper()
    entry = args[2]
    stop = args[3]
    target = args[4]

    if direction not in ["BUY", "SELL"]:
        await update.message.reply_text("❌ Yo'nalish faqat BUY yoki SELL bo'lishi kerak!")
        return

    # Tarixga saqlash
    trade_history.append({
        'pair': pair,
        'direction': direction,
        'entry': entry,
        'stop': stop,
        'target': target
    })

    emoji = "🟢" if direction == "BUY" else "🔴"
    rr_ratio = ""
    try:
        e, s, t = float(entry), float(stop), float(target)
        risk = abs(e - s)
        reward = abs(t - e)
        if risk > 0:
            rr_ratio = f"\n📐 Risk/Reward: `1:{reward/risk:.2f}`"
    except:
        pass

    await update.message.reply_text(
        f"📡 *YANGI SIGNAL* {emoji}\n\n"
        f"💎 Juft: *{pair}*\n"
        f"{'🟢 LONG (BUY)' if direction == 'BUY' else '🔴 SHORT (SELL)'}\n\n"
        f"📈 Kirish: `{entry}`\n"
        f"🛑 Stop Loss: `{stop}`\n"
        f"🎯 Take Profit: `{target}`"
        f"{rr_ratio}\n\n"
        f"⚠️ _Har doim risk menejmentni unutmang!_",
        parse_mode="Markdown"
    )

# ==================== YORDAM ====================
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ *Yordam — Buyruqlar Ro'yxati*\n\n"
        "🏠 /start — Asosiy menyu\n"
        "📊 /risk — Risk kalkulyator\n"
        "📜 /tarix — Savdo tarixi\n"
        "📡 /signal — Signal yuborish\n"
        "ℹ️ /help — Yordam\n\n"
        "📡 *Signal formati:*\n"
        "`/signal BTCUSDT BUY 65000 63000 68000`",
        parse_mode="Markdown"
    )

# ==================== BOTNI ISHGA TUSHIRISH ====================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Risk kalkulyator conversation handler
    risk_handler = ConversationHandler(
        entry_points=[CommandHandler("risk", risk_start)],
        states={
            RISK_BALANCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, risk_balance)],
            RISK_PERCENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, risk_percent)],
            RISK_ENTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, risk_entry)],
            RISK_STOP: [MessageHandler(filters.TEXT & ~filters.COMMAND, risk_stop)],
        },
        fallbacks=[CommandHandler("cancel", risk_cancel)]
    )

    # Handlerlarni qo'shish
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("tarix", tarix_command))
    app.add_handler(CommandHandler("signal", signal_command))
    app.add_handler(risk_handler)
    app.add_handler(CallbackQueryHandler(button_handler))

    print("🤖 Bot ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
