import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

# 支持 PostgreSQL (线上) 和 SQLite (本地)
DATABASE_URL = os.environ.get('DATABASE_URL')
USE_POSTGRES = DATABASE_URL is not None

if USE_POSTGRES:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    
    def get_db():
        conn = psycopg2.connect(DATABASE_URL, sslmode='require')
        conn.cursor_factory = RealDictCursor
        return conn
else:
    DATABASE = os.path.join(os.path.dirname(__file__), 'diary.db')
    
    def get_db():
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    if USE_POSTGRES:
        # PostgreSQL 语法
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS diaries (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                mood TEXT DEFAULT 'neutral',
                weather TEXT DEFAULT 'sunny',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
    else:
        # SQLite 语法
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS diaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                mood TEXT DEFAULT 'neutral',
                weather TEXT DEFAULT 'sunny',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
    
    conn.commit()
    conn.close()

class User:
    def __init__(self, id, username, password_hash, created_at):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.created_at = created_at
    
    @staticmethod
    def get(user_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = %s' if USE_POSTGRES else 'SELECT * FROM users WHERE id = ?', 
                      (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(row['id'], row['username'], row['password_hash'], row['created_at'])
        return None
    
    @staticmethod
    def get_by_username(username):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = %s' if USE_POSTGRES else 'SELECT * FROM users WHERE username = ?', 
                      (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(row['id'], row['username'], row['password_hash'], row['created_at'])
        return None
    
    @staticmethod
    def create(username, password):
        password_hash = generate_password_hash(password)
        conn = get_db()
        cursor = conn.cursor()
        try:
            if USE_POSTGRES:
                cursor.execute('INSERT INTO users (username, password_hash) VALUES (%s, %s) RETURNING id', 
                             (username, password_hash))
                user_id = cursor.fetchone()['id']
            else:
                cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', 
                             (username, password_hash))
                user_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return User(user_id, username, password_hash, datetime.now())
        except Exception:
            conn.close()
            return None
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    @property
    def is_authenticated(self):
        return True
    
    @property
    def is_active(self):
        return True
    
    @property
    def is_anonymous(self):
        return False
    
    def get_id(self):
        return str(self.id)

class Diary:
    @staticmethod
    def create(user_id, title, content, mood='neutral', weather='sunny'):
        conn = get_db()
        cursor = conn.cursor()
        if USE_POSTGRES:
            cursor.execute('''
                INSERT INTO diaries (user_id, title, content, mood, weather)
                VALUES (%s, %s, %s, %s, %s) RETURNING id
            ''', (user_id, title, content, mood, weather))
            diary_id = cursor.fetchone()['id']
        else:
            cursor.execute('''
                INSERT INTO diaries (user_id, title, content, mood, weather)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, title, content, mood, weather))
            diary_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return diary_id
    
    @staticmethod
    def get_by_id(diary_id, user_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM diaries WHERE id = %s AND user_id = %s' if USE_POSTGRES else 'SELECT * FROM diaries WHERE id = ? AND user_id = ?', 
                      (diary_id, user_id))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_all_by_user(user_id, limit=20, offset=0):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM diaries WHERE user_id = %s 
            ORDER BY created_at DESC LIMIT %s OFFSET %s
        ''' if USE_POSTGRES else '''
            SELECT * FROM diaries WHERE user_id = ? 
            ORDER BY created_at DESC LIMIT ? OFFSET ?
        ''', (user_id, limit, offset))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def count_by_user(user_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM diaries WHERE user_id = %s' if USE_POSTGRES else 'SELECT COUNT(*) as count FROM diaries WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        conn.close()
        return result['count']
    
    @staticmethod
    def update(diary_id, user_id, title, content, mood, weather):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE diaries SET title = %s, content = %s, mood = %s, weather = %s, 
            updated_at = CURRENT_TIMESTAMP 
            WHERE id = %s AND user_id = %s
        ''' if USE_POSTGRES else '''
            UPDATE diaries SET title = ?, content = ?, mood = ?, weather = ?, 
            updated_at = CURRENT_TIMESTAMP 
            WHERE id = ? AND user_id = ?
        ''', (title, content, mood, weather, diary_id, user_id))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0
    
    @staticmethod
    def delete(diary_id, user_id):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM diaries WHERE id = %s AND user_id = %s' if USE_POSTGRES else 'DELETE FROM diaries WHERE id = ? AND user_id = ?', 
                      (diary_id, user_id))
        conn.commit()
        affected = cursor.rowcount
        conn.close()
        return affected > 0