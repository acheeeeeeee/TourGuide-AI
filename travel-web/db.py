import hashlib
import hmac
import os
import sqlite3
import json
import secrets
from datetime import datetime
from contextlib import closing

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'traveldata.db')


def _hash_password(password):
    password = str(password)
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        bytes.fromhex(salt),
        200_000,
    ).hex()
    return f'pbkdf2_sha256${salt}${digest}'


def _verify_password(password, stored):
    try:
        algorithm, salt, expected = str(stored).split('$', 2)
        if algorithm != 'pbkdf2_sha256':
            return False
        actual = hashlib.pbkdf2_hmac(
            'sha256',
            str(password).encode('utf-8'),
            bytes.fromhex(salt),
            200_000,
        ).hex()
        return hmac.compare_digest(actual, expected)
    except (TypeError, ValueError):
        return False

def init_db():
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        #用户表user
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            );
        """
        )
        #旅行表trip
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trip (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                destination TEXT,
                days INTEGER,
                preference TEXT,
                budget REAL,
                month INTEGER,
                companion TEXT,
                notes TEXT,
                raw_plan TEXT,
                photos_json TEXT,
                style TEXT DEFAULT 'magazine',
                journal_html TEXT,
                created_at TEXT
            );
        """
        )
        conn.commit()

def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

#注册用户
def add_user(name, password):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO user (name, password)
                VALUES(?, ?)
            """, (name, _hash_password(password)))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

#用户登录
def check_user(name, password):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, password FROM user WHERE name = ?", (name,))
        user = cursor.fetchone()
        if user and _verify_password(password, user["password"]):
            return user["id"]
        else:
            return -1

#保存第一页用户输入的旅行信息
def save_basic_trip(user_id, destination, days, preference, budget, month, companion, notes):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        created_at = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO trip (user_id, destination, days, preference, budget, month, companion, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, destination, days, preference, budget, month, companion, notes, created_at))
        trip_id = cursor.lastrowid
        conn.commit()
        return trip_id

#在数据库增加和修改数据
def update_trip(trip_id, **kwargs):
    if not kwargs:
        return True
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        fields = []
        values = []
        for key, value in kwargs.items():
            if value is not None:
                fields.append(f"{key} = ?")
                values.append(value)
        values.append(trip_id)
        sql = f"UPDATE trip SET {','.join(fields)} WHERE id = ?"  
        cursor.execute(sql, values)
        conn.commit()
        return True

#按照时间顺序获得某个用户的全部旅行计划
def get_user_trip(user_id):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM trip WHERE user_id = ? ORDER BY created_at DESC",(user_id,))
        trip = cursor.fetchall()
        return trip

# 显式保存一条行程记录到数据库（供"保存行程"按钮使用）
def save_trip_record(user_id, destination, days, budget, month, companion, preference, notes, raw_plan):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        created_at = datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO trip (user_id, destination, days, preference, budget, month, companion, notes, raw_plan, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, destination, days, preference, budget, month, companion, notes, raw_plan, created_at))
        trip_id = cursor.lastrowid
        conn.commit()
        return trip_id

# 更新手账内容到已有的行程记录（根据 trip_id）
def save_journal_to_trip(trip_id, journal_json_str):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE trip SET photos_json = ? WHERE id = ?", (journal_json_str, trip_id))
        conn.commit()
        return True

# 获取用户所有已保存的行程（含手账信息），按时间倒序
def get_user_saved_trips(user_id):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, user_id, destination, days, preference, budget, month, companion, notes,
                   raw_plan, photos_json, style, journal_html, created_at
            FROM trip
            WHERE user_id = ? AND raw_plan IS NOT NULL AND raw_plan != ''
            ORDER BY created_at DESC
        """, (user_id,))
        rows = cursor.fetchall()
        result = []
        for row in rows:
            result.append({
                "id": row["id"],
                "user_id": row["user_id"],
                "destination": row["destination"],
                "days": row["days"],
                "preference": row["preference"],
                "budget": row["budget"],
                "month": row["month"],
                "companion": row["companion"],
                "notes": row["notes"],
                "raw_plan": row["raw_plan"],
                "photos_json": row["photos_json"],
                "style": row["style"],
                "journal_html": row["journal_html"],
                "created_at": row["created_at"],
            })
        return result

# 删除一条行程记录（只能删除自己的行程）
def delete_trip(trip_id, user_id):
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM trip WHERE id = ? AND user_id = ?", (trip_id, user_id))
        deleted = cursor.rowcount
        conn.commit()
        return deleted > 0

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
