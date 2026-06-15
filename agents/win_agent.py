import requests
import time
import subprocess
import platform
import sys
import os
import psutil

# -------------------- НАЛАШТУВАННЯ --------------------
SERVER_URL = "https://your-app.onrender.com"  # Замінити на свій сервер
USER_ID = input("Введіть ваш Telegram User ID: ")
DEVICE_AUTH_TOKEN = input("Введіть токен пристрою (отримайте в боті): ")


# -------------------- ФУНКЦІЇ --------------------
def get_clipboard_text():
    """Отримати текст із буфера обміну Windows (через PowerShell)"""
    try:
        output = subprocess.check_output(
            ['powershell', '-command', 'Get-Clipboard'],
            timeout=2
        ).decode('utf-8', errors='replace').strip()
        return output[:5000]  # обмежуємо довжину
    except:
        return ""


def set_clipboard_text(text):
    """Вставити текст у буфер обміну Windows"""
    try:
        # Екрануємо лапки для PowerShell
        safe_text = text.replace('"', '`"')
        subprocess.run(
            ['powershell', '-command', f'Set-Clipboard -Value "{safe_text}"'],
            timeout=2, capture_output=True
        )
        return True
    except:
        return False


def get_system_status():
    """Отримати базовий статус системи"""
    cpu = psutil.cpu_percent(interval=0.5)
    battery = psutil.sensors_battery()
    if battery:
        battery_percent = battery.percent
        is_charging = battery.power_plugged
    else:
        battery_percent = None
        is_charging = False

    # Перевірка мережі (спрощено)
    try:
        subprocess.check_output(['ping', '-n', '1', '8.8.8.8'], timeout=2)
        network_online = True
    except:
        network_online = False

    return {
        'cpu': cpu,
        'battery': battery_percent,
        'charging': is_charging,
        'network': network_online
    }


def register_device():
    """Зареєструвати цей ПК на сервері AirSync"""
    try:
        resp = requests.post(f"{SERVER_URL}/api/register_device", json={
            'user_id': USER_ID,
            'device_name': platform.node(),
            'device_type': 'windows',
            'auth_token': DEVICE_AUTH_TOKEN
        }, timeout=5)
        if resp.status_code == 200:
            print("✅ Пристрій успішно зареєстровано на сервері")
            return True
        else:
            print(f"❌ Помилка реєстрації: {resp.text}")
            return False
    except Exception as e:
        print(f"❌ Не вдалося з'єднатися з сервером: {e}")
        return False


def send_clipboard(text):
    """Відправити буфер обміну на сервер"""
    try:
        requests.post(f"{SERVER_URL}/api/clipboard", json={
            'user_id': USER_ID,
            'text': text,
            'device': platform.node()
        }, timeout=3)
    except:
        pass  # мовчки ігноруємо, якщо сервер недоступний


def send_status(status):
    """Відправити системний статус на сервер"""
    try:
        requests.post(f"{SERVER_URL}/api/device_status", json={
            'user_id': USER_ID,
            'device': platform.node(),
            **status
        }, timeout=3)
    except:
        pass


def check_remote_clipboard():
    """Отримати команду від сервера (наприклад, вставити текст у буфер)"""
    try:
        resp = requests.get(f"{SERVER_URL}/api/pending_clipboard?user_id={USER_ID}", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            if data.get('text'):
                print(f"📥 Отримано текст від сервера: {data['text'][:30]}...")
                set_clipboard_text(data['text'])
                # Підтверджуємо виконання
                requests.post(f"{SERVER_URL}/api/clipboard_done", json={'user_id': USER_ID}, timeout=3)
    except:
        pass


# -------------------- ГОЛОВНИЙ ЦИКЛ --------------------
if __name__ == '__main__':
    print("🖥️  AirSync Windows Agent v0.1")
    print(f"   Комп'ютер: {platform.node()}")

    if not register_device():
        print("Перевірте правильність токена та з'єднання з сервером.")
        sys.exit(1)

    last_clipboard = ""
    last_status_time = 0

    print("🚀 Агент запущено. Працює у фоновому режимі (Ctrl+C для зупинки)")
    try:
        while True:
            # 1. Отримуємо локальний буфер
            current_clipboard = get_clipboard_text()
            if current_clipboard and current_clipboard != last_clipboard:
                send_clipboard(current_clipboard)
                last_clipboard = current_clipboard

            # 2. Кожні 5 секунд відправляємо статус
            if time.time() - last_status_time > 5:
                status = get_system_status()
                send_status(status)
                last_status_time = time.time()

            # 3. Перевіряємо, чи сервер хоче щось вставити в наш буфер
            check_remote_clipboard()

            time.sleep(2)
    except KeyboardInterrupt:
        print("👋 Агент зупинено.")