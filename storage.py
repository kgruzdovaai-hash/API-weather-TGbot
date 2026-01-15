import json
import os
from datetime import datetime

# Файл для хранения пользовательских данных
USER_DATA_FILE = "User_Data.json"

def load_user_data():
    """Загружает пользовательские данные из JSON-файла"""
    try:
        with open(USER_DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        # Если файл не существует, создаем его с пустой структурой
        default_data = {
            "users": {},
            "subscriptions": {},
            "last_updated": datetime.utcnow().isoformat()
        }
        save_user_data(default_data)
        return default_data
    except json.JSONDecodeError:
        # Если файл поврежден, создаем новый с пустой структурой
        default_data = {
            "users": {},
            "subscriptions": {},
            "last_updated": datetime.utcnow().isoformat()
        }
        save_user_data(default_data)
        return default_data

def save_user_data(data):
    """Сохраняет пользовательские данные в JSON-файл"""
    data["last_updated"] = datetime.utcnow().isoformat()
    with open(USER_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# Загружаем пользовательские данные при старте
user_data_storage = load_user_data()

def get_user_data(chat_id):
    """Получает данные пользователя по chat_id"""
    return user_data_storage["users"].get(str(chat_id), {})

def set_user_data(chat_id, data):
    """Устанавливает данные пользователя по chat_id"""
    user_data_storage["users"][str(chat_id)] = data
    save_user_data(user_data_storage)

def del_user_data(chat_id):
    """Удаляет данные пользователя по chat_id"""
    if str(chat_id) in user_data_storage["users"]:
        del user_data_storage["users"][str(chat_id)]
        save_user_data(user_data_storage)

def is_subscribed(chat_id):
    """Проверяет, подписан ли пользователь на уведомления"""
    return str(chat_id) in user_data_storage["subscriptions"]

def subscribe_user(chat_id):
    """Добавляет пользователя в список подписчиков"""
    user_data_storage["subscriptions"][str(chat_id)] = True
    save_user_data(user_data_storage)

def unsubscribe_user(chat_id):
    """Убирает пользователя из списка подписчиков"""
    if str(chat_id) in user_data_storage["subscriptions"]:
        del user_data_storage["subscriptions"][str(chat_id)]
        save_user_data(user_data_storage)