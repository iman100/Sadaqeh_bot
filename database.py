import sqlite3
from datetime import datetime

DB_NAME = "/data/sadaqah.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    
    # جدول کاربرا
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        frequency TEXT NOT NULL,
        day_of_month INTEGER NOT NULL,
        is_active INTEGER DEFAULT 1,
        joined_at TEXT NOT NULL
    )
    """)
    
    # جدول پرداخت‌ها
    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        paid_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )
    """)
    
    # تنظیمات (شماره کارت، لینک پرداخت)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    
    # مقادیر پیش‌فرض
    cur.execute("INSERT OR IGNORE INTO settings VALUES ('card_number', '6037-9911-2345-6789')")
    cur.execute("INSERT OR IGNORE INTO settings VALUES ('payment_link', 'https://example.com/pay')")
    
    conn.commit()
    conn.close()

def add_user(user_id, username, first_name, frequency, day):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
    INSERT OR REPLACE INTO users 
    (user_id, username, first_name, frequency, day_of_month, is_active, joined_at)
    VALUES (?, ?, ?, ?, ?, 1, ?)
    """, (user_id, username, first_name, frequency, day, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cur.fetchone()
    conn.close()
    return user

def get_all_users():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users WHERE is_active = 1")
    users = [row[0] for row in cur.fetchall()]
    conn.close()
    return users

def count_users():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
    count = cur.fetchone()[0]
    conn.close()
    return count

def add_payment(user_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("INSERT INTO payments (user_id, paid_at) VALUES (?, ?)",
                (user_id, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_setting(key):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

def set_setting(key, value):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()