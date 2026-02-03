import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# ================= CONFIG =================
BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_CHAT_ID_RAW = os.getenv("OWNER_CHAT_ID")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set in environment variables")

if not OWNER_CHAT_ID_RAW:
    raise RuntimeError("OWNER_CHAT_ID is not set in environment variables")

OWNER_CHAT_ID = int(OWNER_CHAT_ID_RAW)

# ================= STORAGE =================
user_orders = {}

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_orders[user_id] = {"step": "glass"}

    keyboard = [
        [InlineKeyboardButton("Clear", callback_data="glass_Clear")],
        [InlineKeyboardButton("Tinted", callback_data="glass_Tinted")],
        [InlineKeyboardButton("Frosted", callback_data="glass_Frosted")],
        [InlineKeyboardButton("Reflective", callback_data="glass_Reflective")],
        [InlineKeyboardButton("Toughened", callback_data="glass_Toughened")],
        [InlineKeyboardButton("Laminated", callback_data="glass_Laminated")]
    ]

    await update.message.reply_text(
        "🪟 *Welcome to Aryan Glass House*\n\n"
        "Please select glass type:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ================= GLASS TYPE =================
async def glass_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    glass = query.data.replace("glass_", "")
    user_id = query.from_user.id

    user_orders[user_id] = {
        "glass": glass,
        "step": "width"
    }

    await query.message.reply_text(
        f"🪟 *Selected Glass:* {glass}\n\n"
        "📏 Enter *WIDTH* in **millimeters (mm)**\n"
        "Example: `900`",
        parse_mode="Markdown"
    )

# ================= TEXT HANDLER =================
async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    text = update.message.text.strip()

    if user_id not in user_orders:
        return

    step = user_orders[user_id]["step"]

    if step == "done":
        return

    # WIDTH
    if step == "width":
        if not text.isdigit():
            await update.message.reply_text("❌ Please enter width in numbers (mm)")
            return

        user_orders[user_id]["width_mm"] = int(text)
        user_orders[user_id]["step"] = "height"

        await update.message.reply_text(
            "📐 Enter *HEIGHT* in **millimeters (mm)**\n"
            "Example: `1200`",
            parse_mode="Markdown"
        )

    # HEIGHT
    elif step == "height":
        if not text.isdigit():
            await update.message.reply_text("❌ Please enter height in numbers (mm)")
            return

        user_orders[user_id]["height_mm"] = int(text)
        user_orders[user_id]["step"] = "thickness"

        keyboard = [
            [
                InlineKeyboardButton("4 mm", callback_data="thick_4mm"),
                InlineKeyboardButton("5 mm", callback_data="thick_5mm"),
                InlineKeyboardButton("6 mm", callback_data="thick_6mm")
            ],
            [
                InlineKeyboardButton("8 mm", callback_data="thick_8mm"),
                InlineKeyboardButton("10 mm", callback_data="thick_10mm"),
                InlineKeyboardButton("12 mm", callback_data="thick_12mm")
            ]
        ]

        await update.message.reply_text(
            "📐 Select glass thickness:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ================= THICKNESS =================
async def thickness_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    order = user_orders[user_id]

    if order["step"] != "thickness":
        return

    thickness = query.data.replace("thick_", "")
    order["thickness"] = thickness
    order["step"] = "done"

    # ---- Calculations ----
    w_mm = order["width_mm"]
    h_mm = order["height_mm"]

    w_ft = round(w_mm / 304.8, 2)
    h_ft = round(h_mm / 304.8, 2)
    area_sqft = round((w_mm * h_mm) / (304.8 * 304.8), 2)

    user = query.from_user
    username = f"@{user.username}" if user.username else "Not set"

    # ---- USER MESSAGE ----
    await query.message.reply_text(
        "✅ *Order Placed*\n\n"
        f"*Glass:* {order['glass']}\n"
        f"*Size:* {w_mm} mm × {h_mm} mm "
        f"({w_ft} ft × {h_ft} ft)\n"
        f"*Thickness:* {thickness}\n"
        f"*Area:* {area_sqft} sq.ft\n\n"
        "Our team will contact you shortly for order confirmation.",
        parse_mode="Markdown"
    )

    # ---- OWNER GROUP MESSAGE ----
    owner_message = (
        "📦 *NEW GLASS ORDER*\n\n"
        f"👤 Customer: {user.full_name}\n"
        f"🔗 Username: {username}\n"
        f"🆔 User ID: {user.id}\n\n"
        f"🪟 Glass: {order['glass']}\n"
        f"📏 Size: {w_mm} mm × {h_mm} mm\n"
        f"📐 Thickness: {thickness}\n"
        f"📦 Area: {area_sqft} sq.ft"
    )

    try:
        await context.bot.send_message(
            chat_id=OWNER_CHAT_ID,
            text=owner_message,
            parse_mode="Markdown"
        )
        print("✅ Order sent to owner group")
    except Exception as e:
        print("❌ Failed to send order to owner group:", e)

# ================= MAIN =================
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(glass_type, pattern="^glass_"))
    app.add_handler(CallbackQueryHandler(thickness_handler, pattern="^thick_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("🤖 Glass Order Bot running (Railway ready)...")
    app.run_polling()

if __name__ == "__main__":
    main()
