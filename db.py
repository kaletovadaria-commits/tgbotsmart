import sqlite3

DB_NAME = "database.db"

def get_connection():
    """Возвращает соединение с базой данных."""
    return sqlite3.connect(DB_NAME)

def init_db():
    """Создаёт таблицы, если их нет."""
    conn = get_connection()
    cur = conn.cursor()

    # Таблица пользователей
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT
    )
    """)

    # Таблица результатов тестов
    cur.execute("""
    CREATE TABLE IF NOT EXISTS test_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        block TEXT,
        score INTEGER,
        total INTEGER
    )
    """)

    # Таблица идей бизнеса
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ideas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        idea_text TEXT
    )
    """)

    conn.commit()
    conn.close()

def add_user(user_id, username, first_name):
    """Добавляет пользователя в базу, если его ещё нет."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    INSERT OR IGNORE INTO users (user_id, username, first_name)
    VALUES (?, ?, ?)
    """, (user_id, username, first_name))
    conn.commit()
    conn.close()

def save_test_result(user_id, block, score, total):
    """Сохраняет результат теста."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO test_results (user_id, block, score, total)
    VALUES (?, ?, ?, ?)
    """, (user_id, block, score, total))
    conn.commit()
    conn.close()

def save_idea(user_id, idea_text):
    """Сохраняет ответы пользователя на идеи бизнеса."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO ideas (user_id, idea_text)
    VALUES (?, ?)
    """, (user_id, idea_text))
    conn.commit()
    conn.close()
