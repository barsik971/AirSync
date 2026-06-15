import os
import logging
import asyncio
from flask import Flask, request, jsonify, send_from_directory
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command
import psutil
import subprocess
import sqlite3
import secrets
from datetime import datetime

# -------------------- Ініціалізація --------------------
logging.basicConfig(level=logging.INFO)

# Конфігурація (буде встановлена через змінні середовища на Render)
API_TOKEN = os.environ.get("BOT_TOKEN", "8933444795:AAGMTwfCrOPehvkIKkA0aoT_IT9UX93XeJs")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://your-app.onrender.com")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///airsync.db")

# Flask
app = Flask(__name__, static_folder='../webapp')
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", secrets.token_hex(32))

# Aiogram бот
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# База даних SQLite (для прикладу, в продакшені — PostgreSQL)
conn = sqlite3.connect('airsync.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''CREATE TABLE IF NOT EXISTS users
                  (user_id INTEGER PRIMARY KEY, username TEXT, plan TEXT DEFAULT 'free', created_at TEXT)''')
cursor.execute('''CREATE TABLE IF NOT EXISTS devices
                  (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, device_name TEXT, device_type TEXT,
                   auth_token TEXT UNIQUE, last_online TEXT, status TEXT)''')
conn.commit()

# -------------------- Flask маршрути --------------------
@app.route('/')
def index():
    return send_from_directory('../webapp', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('../webapp', path)

# API для Mini App
@app.route('/api/register', methods=['POST'])
def register_user():
    data = request.get_json()
    user_id = data.get('user_id')
    username = data.get('username')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    cursor.execute("INSERT OR IGNORE INTO users (user_id, username, created_at) VALUES (?, ?, ?)",
                   (user_id, username, datetime.now().isoformat()))
    conn.commit()
    return jsonify({'status': 'ok'})

@app.route('/api/devices', methods=['GET'])
def get_devices():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify([])
    cursor.execute("SELECT device_name, device_type, last_online, status FROM devices WHERE user_id=?", (user_id,))
    devices = [{'name': r[0], 'type': r[1], 'last_online': r[2], 'status': r[3]} for r in cursor.fetchall()]
    return jsonify(devices)

@app.route('/api/clipboard', methods=['GET', 'POST'])
def clipboard():
    # Спрощено: зберігаємо останній буфер у пам'яті (для продакшену — Redis)
    global last_clipboard
    if request.method == 'GET':
        return jsonify({'text': last_clipboard.get('text', '')})
    else:
        data = request.get_json()
        last_clipboard['text'] = data.get('text', '')
        return jsonify({'status': 'ok'})

# -------------------- Telegram бот (webhook) --------------------
@app.route('/webhook', methods=['POST'])
async def webhook():
    update = types.Update.model_validate(request.get_json(force=True))
    await dp.feed_webhook_update(bot, update)
    return 'ok'

@dp.message(Command("start"))
async def send_welcome(message: types.Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✨ Open AirSync", web_app=WebAppInfo(url=WEBAPP_URL))]
        ]
    )
    await message.answer(
        "🌬️ <b>AirSync</b> — ваш повітряний місток між Mac, Windows та iPhone.\n"
        "Натисніть кнопку, щоб відкрити панель керування.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )

# -------------------- Запуск --------------------
async def set_webhook():
    await bot.set_webhook(f"{WEBAPP_URL}/webhook")

if __name__ == '__main__':
    # Встановлюємо вебхук при старті
    import asyncio
    asyncio.run(set_webhook())
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))