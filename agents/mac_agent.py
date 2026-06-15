import requests
import time
import subprocess
import platform
import sys

SERVER_URL = "https://your-app.onrender.com"  # змінити на свій
USER_ID = input("Введіть ваш Telegram User ID: ")
AUTH_TOKEN = input("Введіть токен пристрою (з бота): ")

# Реєстрація пристрою
requests.post(f"{SERVER_URL}/api/register_device", json={
    "user_id": USER_ID,
    "device_name": platform.node(),
    "device_type": "mac",
    "auth_token": AUTH_TOKEN
})

while True:
    # Отримуємо локальний буфер
    try:
        clipboard = subprocess.check_output(['pbpaste']).decode('utf-8').strip()
        requests.post(f"{SERVER_URL}/api/clipboard", json={
            "user_id": USER_ID,
            "text": clipboard
        })
    except: pass

    time.sleep(2)