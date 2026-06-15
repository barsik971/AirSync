from flask import Flask, jsonify, send_from_directory
import psutil
import subprocess
import os

app = Flask(__name__, static_folder='webapp')

# Віддаємо головну сторінку
@app.route('/')
def index():
    return send_from_directory('webapp', 'index.html')

# Дозволяємо доступ до будь-яких файлів із webapp (CSS, JS)
@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('webapp', path)

# API для отримання даних про Mac
@app.route('/api/device')
def device_info():
    # Заряд батареї
    battery = psutil.sensors_battery()
    if battery:
        percent = battery.percent
        plugged = battery.power_plugged
    else:
        percent = 100
        plugged = True  # для десктопа

    # Завантаження CPU (1-секундна вибірка)
    cpu = psutil.cpu_percent(interval=0.5)

    # Перевірка, чи активний Wi‑Fi (спрощено)
    try:
        # Команда для macOS: перевіряємо, чи є мережевий інтерфейс en0 (Wi-Fi) активним
        result = subprocess.run(['ifconfig', 'en0'], capture_output=True, text=True)
        wifi_active = 'status: active' in result.stdout
    except:
        wifi_active = False

    return jsonify({
        'battery': percent,
        'plugged': plugged,
        'cpu': cpu,
        'wifi': wifi_active
    })

if __name__ == '__main__':
    # Запускаємо на порту 8080 (як і раніше)
    app.run(host='0.0.0.0', port=8080, debug=False)