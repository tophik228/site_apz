import auth


# Создаем администратора при первом запуске
def init_admin():
    users = auth.load_users()

    if not users:  # Если нет пользователей, создаем администратора
        success, message = auth.register_user(
            'admin',
            'admin123',  # Рекомендуется изменить при первом входе
            email='admin@school.ru',
            role='admin'
        )
        if success:
            print("✅ Администратор создан: admin / admin123")
        else:
            print(f"❌ Ошибка: {message}")


if __name__ == "__main__":
    init_admin()