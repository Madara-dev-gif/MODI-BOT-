import os
import random
import asyncio
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from openai import OpenAI

# ------------------------------
# Config / Env
# ------------------------------
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
OPENAI_KEY = os.environ.get("OPENAI_KEY")

if not TELEGRAM_TOKEN or not OPENAI_KEY:
    raise RuntimeError("Set TELEGRAM_TOKEN and OPENAI_KEY environment variables before running.")

client = OpenAI(api_key=OPENAI_KEY)

# ------------------------------
# Simple in-memory user mode store
# ------------------------------
USER_MODE = {}  # user_id -> mode ("normal","roast","dark","anime")

# ------------------------------
# Memes & stickers
# ------------------------------
NORMAL_MEMES = [
    "https://i.imgur.com/YH2Pz2O.jpeg",
    "https://i.imgur.com/9QiVnVw.jpeg",
]

PREMIUM_MEMES = [
    "https://i.imgur.com/MdL0KnW.jpeg",
    "https://i.imgur.com/kUu8EUI.jpeg",
]

STICKERS = [
    "CAACAgUAAxkBAAIBJWQ1F6F3W9X8zJOVgAAEjvzluRHx8AACQgAD5v8hFpHPrVwHH0YqGwQ"
]

# ------------------------------
# Safety fallback lines
# ------------------------------
NORMAL_LINES = [
    "Mitron… accha bola aapne. 😌",
]
ROAST_LINES = [
    "Mitron… thoda dhyaan do, message dekh kar server bhi confuse ho gaya. 😂",
]
DARK_LINES = [
    "Mitron… kuch cheezein bas silence me hi achhi lagti hain. 🌚",
]
ANIME_LINES = [
    "Modi-ji anime mode activated! ⚡🔥",
]

# ------------------------------
# Persona selector
# ------------------------------
def make_system_prompt(mode: str) -> str:
    base = (
        "You are a humorous parody of an Indian political-leader-style persona. "
        "Keep replies safe, Hinglish, short, punchy. No violence, self-harm, or explicit content."
    )
    if mode == "roast":
        base += " Light roasting allowed, no abuse."
    elif mode == "dark":
        base += " Dark sarcasm allowed, but safe."
    elif mode == "anime":
        base += " Add anime references, shonen-style energy."
    return base

# ------------------------------
# OpenAI call
# ------------------------------
async def call_openai(system_prompt: str, user_text: str) -> str:
    def sync_call():
        return client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
            max_tokens=200
        )

    try:
        resp = await asyncio.to_thread(sync_call)
        ch = resp.choices[0]
        if hasattr(ch, "message"):
            return ch.message.content
    except:
        pass
    return ""

# ------------------------------
# Main reply generator
# ------------------------------
async def get_reply(text: str, mode: str) -> str:
    sys = make_system_prompt(mode)
    ai = await call_openai(sys, text)

    if ai:
        return ai.strip()

    if mode == "anime": return random.choice(ANIME_LINES)
    if mode == "roast": return random.choice(ROAST_LINES)
    if mode == "dark": return random.choice(DARK_LINES)
    return random.choice(NORMAL_LINES)

# ------------------------------
# Telegram Handlers
# ------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    USER_MODE[update.effective_user.id] = "normal"
    await update.message.reply_text("Namaste Mitron! Parody Modi Bot Ready 🇮🇳🤖")

async def meme(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_photo(random.choice(NORMAL_MEMES))

async def premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_photo(random.choice(PREMIUM_MEMES))

async def sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_sticker(random.choice(STICKERS))

async def set_mode(update, mode):
    USER_MODE[update.effective_user.id] = mode
    await update.message.reply_text(f"Mode set to {mode.upper()}")

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    mode = USER_MODE.get(uid, "normal")
    text = update.message.text
    reply = await get_reply(text, mode)
    await update.message.reply_text(reply)

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("meme", meme))
    app.add_handler(CommandHandler("premium", premium))
    app.add_handler(CommandHandler("sticker", sticker))

    app.add_handler(CommandHandler("normal", lambda u,c: set_mode(u,"normal")))
    app.add_handler(CommandHandler("roast", lambda u,c: set_mode(u,"roast")))
    app.add_handler(CommandHandler("dark", lambda u,c: set_mode(u,"dark")))
    app.add_handler(CommandHandler("anime", lambda u,c: set_mode(u,"anime")))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

    print("Bot running on Fly.io…")
    app.run_polling()

if __name__ == "__main__":
    main()