# auth.py
import hashlib
import json
import os
from datetime import datetime
import streamlit as st

USERS_FILE = 'data/users.json'


def hash_password(password):
    salt = "school_dashboard_salt_2024"
    return hashlib.sha256((password + salt).encode()).hexdigest()


def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_users(users):
    os.makedirs('data', exist_ok=True)
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def register_user(username, password, email=None, full_name=None, role='user'):
    users = load_users()

    if username in users:
        return False, "Пользователь с таким именем уже существует"

    if email:
        for user_data in users.values():
            if user_data.get('email') == email:
                return False, "Этот email уже зарегистрирован"

    users[username] = {
        'password': hash_password(password),
        'email': email,
        'full_name': full_name or username,
        'role': role,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'last_login': None
    }

    save_users(users)
    return True, "Регистрация успешна! Теперь вы можете войти в систему."


def login_user(username, password):
    users = load_users()

    if username not in users:
        return False, "Неверное имя пользователя или пароль"

    if users[username]['password'] == hash_password(password):
        users[username]['last_login'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        save_users(users)

        st.session_state.user = {
            'username': username,
            'full_name': users[username].get('full_name', username),
            'role': users[username]['role'],
            'email': users[username].get('email', '')
        }
        st.session_state.authenticated = True
        return True, "Вход выполнен успешно!"

    return False, "Неверное имя пользователя или пароль"


def logout_user():
    if 'user' in st.session_state:
        del st.session_state.user
    if 'authenticated' in st.session_state:
        del st.session_state.authenticated


def is_authenticated():
    return st.session_state.get('authenticated', False)


def get_current_user():
    return st.session_state.get('user', None)


def get_all_users():
    users = load_users()
    for username in users:
        if 'password' in users[username]:
            del users[username]['password']
    return users


# ============= НОВАЯ ФУНКЦИЯ =============
def is_admin():
    """Проверка, является ли пользователь администратором"""
    user = get_current_user()
    return user and user.get('role') == 'admin'