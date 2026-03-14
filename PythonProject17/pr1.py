# app.py
import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import plotly.express as px
import json
import os
import shutil
import auth
from calendar import monthrange

# Настройка страницы
st.set_page_config(
    page_title="Школьный дашборд",
    page_icon="🏫",
    layout="wide"
)


# Функции для работы с данными
def load_classes():
    """Загрузка данных о классах"""
    if os.path.exists('data/classes.json'):
        with open('data/classes.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            return {str(k): v for k, v in data.items()}
    return {str(i): [] for i in range(1, 12)}


def save_classes(classes):
    """Сохранение данных о классах"""
    os.makedirs('data', exist_ok=True)
    with open('data/classes.json', 'w', encoding='utf-8') as f:
        json.dump(classes, f, ensure_ascii=False, indent=2)


def load_events():
    """Загрузка событий"""
    if os.path.exists('data/events.json'):
        with open('data/events.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_events(events):
    """Сохранение событий"""
    os.makedirs('data', exist_ok=True)
    with open('data/events.json', 'w', encoding='utf-8') as f:
        json.dump(events, f, ensure_ascii=False, indent=2)


def load_school_year():
    """Загрузка информации об учебном годе"""
    if os.path.exists('data/school_year.json'):
        with open('data/school_year.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        'current_year': datetime.now().year,
        'last_update': None,
        'graduates': [],
        'quarter_reminders': {}
    }


def save_school_year(school_year):
    """Сохранение информации об учебном годе"""
    os.makedirs('data', exist_ok=True)
    with open('data/school_year.json', 'w', encoding='utf-8') as f:
        json.dump(school_year, f, ensure_ascii=False, indent=2)


# ============= ИСПРАВЛЕННАЯ ИНИЦИАЛИЗАЦИЯ =============
def init_session_state():
    """Инициализация всех переменных сессии"""

    # Инициализация классов
    if 'classes' not in st.session_state:
        st.session_state.classes = load_classes()

    # Инициализация событий
    if 'events' not in st.session_state:
        st.session_state.events = load_events()

    # Инициализация учебного года
    if 'school_year' not in st.session_state:
        st.session_state.school_year = load_school_year()

    # Инициализация страницы
    if 'page' not in st.session_state:
        st.session_state.page = "Главная"

    # Инициализация напоминаний
    if 'reminder_shown' not in st.session_state:
        st.session_state.reminder_shown = False


# Вызываем инициализацию в самом начале
init_session_state()


# ============= ФУНКЦИИ ДЛЯ КВАРТАЛЬНЫХ НАПОМИНАНИЙ =============

def get_current_quarter():
    """Определение текущего квартала"""
    today = date.today()
    month = today.month

    if 1 <= month <= 3:
        return 1, "I квартал (январь-март)"
    elif 4 <= month <= 6:
        return 2, "II квартал (апрель-июнь)"
    elif 7 <= month <= 9:
        return 3, "III квартал (июль-сентябрь)"
    else:
        return 4, "IV квартал (октябрь-декабрь)"


def get_quarter_dates(quarter, year):
    """Получение дат начала и конца квартала"""
    if quarter == 1:
        start = date(year, 1, 1)
        end = date(year, 3, 31)
    elif quarter == 2:
        start = date(year, 4, 1)
        end = date(year, 6, 30)
    elif quarter == 3:
        start = date(year, 7, 1)
        end = date(year, 9, 30)
    else:
        start = date(year, 10, 1)
        end = date(year, 12, 31)

    return start, end


def check_quarter_reminder():
    """Проверка, нужно ли показать напоминание о заполнении учеников"""
    today = date.today()
    current_quarter, quarter_name = get_current_quarter()

    # Ключ для хранения информации о напоминании
    reminder_key = f"quarter_{current_quarter}_{today.year}"

    # Получаем сохраненные напоминания (с проверкой существования)
    school_year = st.session_state.school_year

    # Убеждаемся, что quarter_reminders существует
    if 'quarter_reminders' not in school_year:
        school_year['quarter_reminders'] = {}

    reminders = school_year['quarter_reminders']

    # Проверяем, показывали ли уже напоминание в этом квартале
    if reminder_key not in reminders:
        # Проверяем, не слишком ли рано в квартале (первые 5 дней)
        quarter_start, _ = get_quarter_dates(current_quarter, today.year)
        days_passed = (today - quarter_start).days

        # Показываем напоминание после 5-го дня квартала
        if days_passed >= 5:
            return True, quarter_name, reminder_key

    return False, quarter_name, reminder_key


def mark_reminder_shown(reminder_key):
    """Отметить, что напоминание было показано"""
    school_year = st.session_state.school_year

    if 'quarter_reminders' not in school_year:
        school_year['quarter_reminders'] = {}

    school_year['quarter_reminders'][reminder_key] = {
        'shown_date': date.today().strftime('%Y-%m-%d'),
        'acknowledged': False
    }

    save_school_year(school_year)
    st.session_state.reminder_shown = True


def mark_reminder_acknowledged(reminder_key):
    """Отметить, что пользователь подтвердил напоминание"""
    school_year = st.session_state.school_year

    if reminder_key in school_year.get('quarter_reminders', {}):
        school_year['quarter_reminders'][reminder_key]['acknowledged'] = True
        school_year['quarter_reminders'][reminder_key]['acknowledged_date'] = date.today().strftime('%Y-%m-%d')
        save_school_year(school_year)
        st.session_state.reminder_shown = True


def get_class_fill_stats():
    """Получение статистики заполненности классов"""
    stats = {}
    total_possible = 11 * 30  # Максимум 30 учеников в классе (примерно)
    total_current = 0

    for class_num in range(1, 12):
        class_key = str(class_num)
        students = st.session_state.classes.get(class_key, [])
        count = len(students)
        total_current += count

        if count == 0:
            status = "🔴 Пусто"
        elif count < 15:
            status = "🟡 Мало"
        elif count < 25:
            status = "🟢 Норма"
        else:
            status = "✅ Полный"

        stats[class_num] = {
            'count': count,
            'status': status
        }

    fill_percentage = (total_current / total_possible) * 100 if total_possible > 0 else 0

    return stats, fill_percentage


def get_classes_needing_attention():
    """Получение списка классов, требующих внимания"""
    attention_classes = []

    for class_num in range(1, 12):
        class_key = str(class_num)
        students = st.session_state.classes.get(class_key, [])

        if len(students) < 10:
            attention_classes.append({
                'class': class_num,
                'students': len(students),
                'reason': 'Мало учеников'
            })
        elif len(students) == 0:
            attention_classes.append({
                'class': class_num,
                'students': 0,
                'reason': 'Нет учеников'
            })

    return attention_classes


# ============= ФУНКЦИЯ ДЛЯ ОТОБРАЖЕНИЯ НАПОМИНАНИЙ =============

def show_quarter_reminder():
    """Отображение квартального напоминания"""
    need_reminder, quarter_name, reminder_key = check_quarter_reminder()

    if need_reminder and not st.session_state.reminder_shown:
        reminder_container = st.container()

        with reminder_container:
            st.markdown("""
            <style>
            .quarter-reminder {
                background-color: #f0f8ff;
                padding: 20px;
                border-radius: 10px;
                border-left: 5px solid #4CAF50;
                margin-bottom: 20px;
            }
            </style>
            """, unsafe_allow_html=True)

            with st.expander("📅 КВАРТАЛЬНОЕ НАПОМИНАНИЕ", expanded=True):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"### 🌟 Начался {quarter_name}!")
                    st.markdown("""
                    Уважаемые коллеги! Наступил новый квартал. 
                    Пожалуйста, проверьте и обновите информацию об учениках:

                    - ✅ Проверьте списочный состав классов
                    - 📝 Добавьте новых учеников
                    - 🎓 Отметьте выбывших
                    - 📊 Актуализируйте данные
                    """)

                    stats, fill_percentage = get_class_fill_stats()
                    st.progress(fill_percentage / 100, text=f"Общая заполненность: {fill_percentage:.1f}%")

                    attention = get_classes_needing_attention()
                    if attention:
                        st.warning("⚠️ Классы, требующие внимания:")
                        for item in attention:
                            st.markdown(f"  • {item['class']} класс: {item['reason']} ({item['students']} уч.)")

                with col2:
                    st.markdown("### Действия:")

                    if st.button("✅ Перейти к заполнению", key="go_to_fill", use_container_width=True):
                        st.session_state.page = "Управление классами"
                        mark_reminder_shown(reminder_key)
                        st.rerun()

                    if st.button("⏰ Напомнить позже", key="remind_later", use_container_width=True):
                        mark_reminder_shown(reminder_key)
                        st.info("Напомним завтра!")
                        st.rerun()

                    if st.button("✓ Я всё проверил", key="acknowledge", use_container_width=True):
                        mark_reminder_acknowledged(reminder_key)
                        st.success("Спасибо! Напомним в следующем квартале.")
                        st.rerun()

        return True

    return False


def show_quarter_statistics():
    """Отображение статистики по кварталам"""
    st.subheader("📊 Статистика по кварталам")

    school_year = st.session_state.school_year
    reminders = school_year.get('quarter_reminders', {})

    if reminders:
        data = []
        for key, info in reminders.items():
            parts = key.split('_')
            if len(parts) == 3:
                quarter = parts[1]
                year = parts[2]

                quarter_names = {'1': 'I', '2': 'II', '3': 'III', '4': 'IV'}
                quarter_display = f"{quarter_names.get(quarter, quarter)} квартал {year}"

                data.append({
                    'Квартал': quarter_display,
                    'Дата напоминания': info.get('shown_date', ''),
                    'Подтверждено': '✅' if info.get('acknowledged') else '⏳',
                    'Дата подтверждения': info.get('acknowledged_date', '—')
                })

        if data:
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Нет данных о квартальных напоминаниях")


# ============= ФУНКЦИИ АВТОРИЗАЦИИ =============

def show_auth_page():
    """Страница входа и регистрации"""
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("<h1 style='text-align: center;'>🏫 Школьный дашборд</h1>", unsafe_allow_html=True)
        st.markdown("---")

        auth_choice = st.radio(
            "Выберите действие:",
            ["🔑 Вход в систему", "📝 Регистрация"],
            horizontal=True
        )

        if auth_choice == "🔑 Вход в систему":
            st.subheader("Вход в систему")

            with st.form(key="login_form"):
                username = st.text_input("Имя пользователя")
                password = st.text_input("Пароль", type="password")

                if st.form_submit_button("Войти", use_container_width=True):
                    if username and password:
                        success, message = auth.login_user(username, password)
                        if success:
                            st.success(message)
                            st.balloons()
                            st.rerun()
                        else:
                            st.error(message)
                    else:
                        st.warning("Заполните все поля")

        else:
            st.subheader("Регистрация")

            with st.form(key="registration_form"):
                new_username = st.text_input("Имя пользователя*")
                full_name = st.text_input("ФИО*")
                new_password = st.text_input("Пароль*", type="password")
                confirm_password = st.text_input("Подтвердите пароль*", type="password")
                email = st.text_input("Email")

                st.info("Нажимая кнопку, вы соглашаетесь на обработку данных")

                if st.form_submit_button("Зарегистрироваться", use_container_width=True):
                    errors = []

                    if not new_username or len(new_username) < 3:
                        errors.append("Логин должен быть минимум 3 символа")
                    if not full_name:
                        errors.append("Введите ФИО")
                    if not new_password or len(new_password) < 6:
                        errors.append("Пароль должен быть минимум 6 символов")
                    if new_password != confirm_password:
                        errors.append("Пароли не совпадают")
                    if email and '@' not in email:
                        errors.append("Некорректный email")

                    if errors:
                        for error in errors:
                            st.error(f"❌ {error}")
                    else:
                        success, message = auth.register_user(
                            username=new_username,
                            password=new_password,
                            email=email if email else None,
                            full_name=full_name,
                            role='user'
                        )

                        if success:
                            st.success(message)
                            st.balloons()
                            st.info("✅ Теперь войдите в систему")
                        else:
                            st.error(f"❌ {message}")


def show_main_content():
    """Основной дашборд"""
    user = auth.get_current_user()

    col1, col2, col3 = st.columns([5, 3, 2])

    with col1:
        st.title("🏫 Школьный дашборд")

    with col2:
        st.markdown(f"**👤 {user['full_name']}**")
        current_quarter, quarter_name = get_current_quarter()
        st.markdown(f"*{quarter_name}*")

    with col3:
        if st.button("🚪 Выйти"):
            auth.logout_user()
            st.rerun()

    st.markdown("---")

    # Показываем квартальное напоминание
    show_quarter_reminder()

    # Навигация
    st.sidebar.title("Навигация")

    menu_items = ["Главная", "Управление классами", "Управление событиями",
                  "Статистика", "Архив выпускников", "Настройки"]

    if auth.is_admin():
        menu_items.append("Админ панель")
        menu_items.append("📅 Квартальные отчеты")

    selected_page = st.sidebar.radio("Выберите раздел:", menu_items, index=menu_items.index(st.session_state.page))
    st.session_state.page = selected_page

    st.sidebar.markdown("---")

    stats, fill_percentage = get_class_fill_stats()
    st.sidebar.progress(fill_percentage / 100, text=f"Заполнено: {fill_percentage:.1f}%")

    with st.sidebar.expander("📊 Статус классов"):
        for class_num in range(1, 12):
            st.markdown(f"{class_num} класс: {stats[class_num]['status']} ({stats[class_num]['count']} уч.)")

    if selected_page == "Главная":
        show_main_page()
    elif selected_page == "Управление классами":
        show_classes_page()
    elif selected_page == "Управление событиями":
        show_events_page()
    elif selected_page == "Статистика":
        show_statistics_page()
    elif selected_page == "Архив выпускников":
        show_graduates_page()
    elif selected_page == "Настройки":
        show_settings_page()
    elif selected_page == "Админ панель":
        show_admin_page()
    elif selected_page == "📅 Квартальные отчеты":
        show_quarter_reports_page()


def show_main_page():
    """Главная страница"""
    st.subheader("📊 Общая статистика")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_students = sum(len(students) for students in st.session_state.classes.values())
        st.metric("Всего учеников", total_students)

    with col2:
        total_events = len(st.session_state.events)
        st.metric("Мероприятий", total_events)

    with col3:
        current_quarter, quarter_name = get_current_quarter()
        st.metric("Текущий квартал", f"{current_quarter}")

    with col4:
        st.metric("Учебный год",
                  f"{st.session_state.school_year['current_year']}-{st.session_state.school_year['current_year'] + 1}")

    st.subheader("📈 Заполненность классов")

    data = []
    for i in range(1, 12):
        students = st.session_state.classes.get(str(i), [])
        data.append({"Класс": i, "Учеников": len(students)})

    df = pd.DataFrame(data)

    if df['Учеников'].sum() > 0:
        fig = px.bar(df, x='Класс', y='Учеников',
                     title='Количество учеников по классам',
                     color='Учеников',
                     color_continuous_scale='Viridis')

        fig.add_hline(y=20, line_dash="dash", line_color="red",
                      annotation_text="Целевой показатель")

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Нет данных об учениках")


def show_classes_page():
    """Страница управления классами"""
    st.subheader("👥 Управление классами")

    with st.expander("➕ Добавить ученика", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            class_num = st.selectbox("Класс", [str(i) for i in range(1, 12)])
        with col2:
            student_name = st.text_input("ФИО ученика")

        if st.button("Добавить", use_container_width=True):
            if student_name:
                st.session_state.classes[class_num].append(student_name)
                save_classes(st.session_state.classes)
                st.success(f"✅ Ученик добавлен в {class_num} класс")
                st.rerun()

    tabs = st.tabs([f"{i} класс" for i in range(1, 12)])

    for i, tab in enumerate(tabs, 1):
        with tab:
            students = st.session_state.classes.get(str(i), [])
            if students:
                for idx, student in enumerate(students, 1):
                    col1, col2, col3 = st.columns([1, 8, 1])
                    with col1:
                        st.write(idx)
                    with col2:
                        st.write(student)
                    with col3:
                        if st.button("🗑️", key=f"del_{i}_{idx}"):
                            st.session_state.classes[str(i)].remove(student)
                            save_classes(st.session_state.classes)
                            st.rerun()
            else:
                st.info(f"В {i} классе нет учеников")


def show_events_page():
    """Страница управления событиями"""
    st.subheader("📅 Управление событиями")

    with st.form("add_event"):
        title = st.text_input("Название события")
        date_event = st.date_input("Дата")

        if st.form_submit_button("Добавить"):
            if title:
                new_event = {
                    'title': title,
                    'date': date_event.strftime('%Y-%m-%d')
                }
                st.session_state.events.append(new_event)
                save_events(st.session_state.events)
                st.success("✅ Событие добавлено")
                st.rerun()

    if st.session_state.events:
        for i, event in enumerate(st.session_state.events):
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.write(f"**{event['title']}**")
            with col2:
                st.write(event['date'])
            with col3:
                if st.button("🗑️", key=f"del_event_{i}"):
                    st.session_state.events.pop(i)
                    save_events(st.session_state.events)
                    st.rerun()
    else:
        st.info("Нет событий")


def show_statistics_page():
    """Страница статистики"""
    st.subheader("📊 Статистика")

    col1, col2 = st.columns(2)

    with col1:
        st.write("### 👥 По классам")

        data = []
        for i in range(1, 12):
            students = st.session_state.classes.get(str(i), [])
            data.append({
                "Класс": i,
                "Учеников": len(students)
            })

        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)

    with col2:
        st.write("### 📅 По мероприятиям")

        if st.session_state.events:
            months = {}
            for event in st.session_state.events:
                month = datetime.strptime(event['date'], '%Y-%m-%d').strftime('%B')
                months[month] = months.get(month, 0) + 1

            df_months = pd.DataFrame({
                'Месяц': list(months.keys()),
                'Событий': list(months.values())
            })

            fig = px.bar(df_months, x='Месяц', y='Событий')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Нет данных о мероприятиях")

    st.subheader("📅 Квартальная статистика заполнения")
    show_quarter_statistics()


def show_graduates_page():
    """Страница архива выпускников"""
    st.subheader("🎓 Архив выпускников")

    graduates_file = 'data/graduates.json'

    if os.path.exists(graduates_file):
        with open(graduates_file, 'r', encoding='utf-8') as f:
            all_graduates = json.load(f)

        if all_graduates:
            years = [g['year'] for g in all_graduates]
            selected_year = st.selectbox("Год выпуска", sorted(years, reverse=True))

            for grad in all_graduates:
                if grad['year'] == selected_year:
                    st.write(f"### Выпуск {selected_year} года")
                    df = pd.DataFrame({
                        "№": range(1, len(grad['students']) + 1),
                        "ФИО": grad['students']
                    })
                    st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("Архив пуст")
    else:
        st.info("Архив выпускников пока пуст")


def show_settings_page():
    """Страница настроек"""
    st.subheader("⚙️ Настройки")

    st.write("### Учебный год")
    st.metric("Текущий год",
              f"{st.session_state.school_year['current_year']}-{st.session_state.school_year['current_year'] + 1}")

    st.write("### Квартальные напоминания")
    show_quarter_statistics()

    if auth.is_admin():
        if st.button("🔄 Сбросить все напоминания"):
            st.session_state.school_year['quarter_reminders'] = {}
            save_school_year(st.session_state.school_year)
            st.success("История напоминаний очищена")
            st.rerun()


def show_admin_page():
    """Панель администратора"""
    st.subheader("👑 Панель администратора")

    users = auth.get_all_users()

    if users:
        data = []
        for username, info in users.items():
            data.append({
                "Логин": username,
                "ФИО": info.get('full_name', ''),
                "Роль": info['role']
            })

        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)


def show_quarter_reports_page():
    """Страница квартальных отчетов для администратора"""
    st.subheader("📅 Квартальные отчеты")

    school_year = st.session_state.school_year
    reminders = school_year.get('quarter_reminders', {})

    col1, col2, col3 = st.columns(3)

    with col1:
        total_quarters = len(reminders)
        st.metric("Всего кварталов", total_quarters)

    with col2:
        acknowledged = sum(1 for r in reminders.values() if r.get('acknowledged'))
        st.metric("Подтверждено", acknowledged)

    with col3:
        completion = (acknowledged / total_quarters * 100) if total_quarters > 0 else 0
        st.metric("Процент подтверждения", f"{completion:.1f}%")

    st.subheader("Детальный отчет по кварталам")

    if reminders:
        report_data = []
        for key, info in reminders.items():
            parts = key.split('_')
            if len(parts) == 3:
                quarter = parts[1]
                year = parts[2]

                quarter_names = {'1': 'I', '2': 'II', '3': 'III', '4': 'IV'}
                quarter_display = f"{quarter_names.get(quarter, quarter)} квартал {year}"

                report_data.append({
                    'Квартал': quarter_display,
                    'Дата напоминания': info.get('shown_date', ''),
                    'Статус': '✅ Подтверждено' if info.get('acknowledged') else '⏳ Ожидает',
                    'Дата подтверждения': info.get('acknowledged_date', '—')
                })

        df = pd.DataFrame(report_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        if st.button("📥 Экспортировать отчет"):
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="Скачать CSV",
                data=csv,
                file_name=f"quarter_report_{date.today()}.csv",
                mime="text/csv"
            )
    else:
        st.info("Нет данных о квартальных напоминаниях")


# Главная функция
def main():
    """Точка входа"""

    if not auth.is_authenticated():
        show_auth_page()
    else:
        show_main_content()


if __name__ == "__main__":
    main()