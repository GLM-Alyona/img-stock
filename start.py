#!/usr/bin/env python3
"""
Скрипт запуска для Timeweb Cloud Python App
"""

import uvicorn
import sys
import os

# Добавляем текущую папку в Python path
sys.path.insert(0, os.getcwd())

if __name__ == "__main__":
    print("🚀 Запуск приложения...")
    print(f"📁 Текущая папка: {os.getcwd()}")
    print(f"🐍 Python path: {sys.path}")
    
    # Получаем порт из переменных окружения (Timeweb Cloud)
    port = int(os.getenv("PORT", 8000))
    print(f"🌐 Порт: {port}")
    
    try:
        # Запуск на всех интерфейсах для Timeweb Cloud
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=port,
            reload=False,  # В продакшене отключаем reload
            log_level="info"
        )
    except Exception as e:
        print(f"❌ Ошибка запуска: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
