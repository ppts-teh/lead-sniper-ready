#!/usr/bin/env python3
"""
Создание .env файла с рабочим ключом DaData API
"""

import os

# Ваш рабочий API-ключ DaData
DADATA_API_KEY = "83fc65ecfb49cf0d0373fd2a025ac9b50f5415ab"

# Содержимое .env файла
env_content = f"""# Ключ API DaData для поиска ИНН (получен на dadata.ru)
DADATA_API_KEY={DADATA_API_KEY}

# Настройки HH API (опционально)
HH_API_DELAY=1.2
HH_API_PER_PAGE=100
HH_API_TIMEOUT=20
"""

# Создаём файл
try:
    with open('.env', 'w', encoding='utf-8') as f:
        f.write(env_content)
    
    print("✅ Файл .env успешно создан")
    print(f"📁 Расположение: {os.path.abspath('.env')}")
    print(f"🔑 Ключ DaData: {DADATA_API_KEY[:10]}...{DADATA_API_KEY[-10:]}")
    print("\n📋 Содержимое файла:")
    print("-" * 40)
    print(env_content)
    print("-" * 40)
    
    # Проверяем права доступа
    import stat
    os.chmod('.env', stat.S_IRUSR | stat.S_IWUSR)  # Только владелец
    print("🔒 Права доступа установлены: 600 (только владелец)")
    
except Exception as e:
    print(f"❌ Ошибка создания файла: {e}")

# Инструкция
print("\n🚀 Для запуска пайплайна выполните:")
print("   python final_pipeline_env.py")
