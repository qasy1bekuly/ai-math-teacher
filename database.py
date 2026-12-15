import os
import sqlite3
import time
import threading
from datetime import date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import github_backup

DATABASE_PATH = os.path.join(os.path.dirname(__file__), "math_teacher.db")

_last_backup_time = 0


def _schedule_backup():
    """Дерекқор өзгергенде GitHub-қа backup жасау (5 секундтан жиі емес)."""
    global _last_backup_time
    now = time.time()
    if now - _last_backup_time < 5:
        return
    _last_backup_time = now
    threading.Thread(target=github_backup.backup_db, daemon=True).start()


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            grade INTEGER NOT NULL DEFAULT 5,
            points INTEGER NOT NULL DEFAULT 0,
            streak INTEGER DEFAULT 0,
            last_active TEXT,
            adaptive_level INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            equation TEXT NOT NULL,
            type TEXT NOT NULL,
            result TEXT NOT NULL,
            steps TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS class_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            grade INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            equations TEXT NOT NULL,
            grade INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS homework_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            homework_id INTEGER,
            user_id INTEGER,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "streak" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN streak INTEGER DEFAULT 0")
    if "last_active" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN last_active TEXT")
    if "adaptive_level" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN adaptive_level INTEGER DEFAULT 1")
    admin = conn.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
    if not admin:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, grade) VALUES (?, ?, 'admin', 0)",
            ("Qobylandy", generate_password_hash("0429")),
        )
    conn.commit()
    conn.close()


def create_user(username, password, role="student", grade=5):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, grade) VALUES (?, ?, ?, ?)",
            (username, generate_password_hash(password), role, grade),
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "Бұл логин бос емес"
    finally:
        conn.close()
        _schedule_backup()


def get_user(username):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(uid):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def verify_user(username, password):
    user = get_user(username)
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


def get_all_students():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, username, grade, points, streak, adaptive_level FROM users WHERE role='student' ORDER BY grade, username"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_user(uid):
    conn = get_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (uid,))
    conn.commit()
    conn.close()
    _schedule_backup()


def save_history(user_id, equation, problem_type, result, steps):
    conn = get_connection()
    conn.execute(
        "INSERT INTO history (user_id, equation, type, result, steps) VALUES (?, ?, ?, ?, ?)",
        (user_id, equation, problem_type, str(result), str(steps)),
    )
    conn.execute("UPDATE users SET points = points + 1 WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    _schedule_backup()


def get_user_history(user_id, limit=50):
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, equation, type, result, timestamp FROM history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_history(limit=100):
    conn = get_connection()
    rows = conn.execute(
        """SELECT h.id, h.equation, h.type, h.result, h.timestamp, u.username, u.grade
           FROM history h JOIN users u ON h.user_id = u.id ORDER BY h.id DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_user_history(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM history WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    _schedule_backup()


def save_test(user_id, score, total):
    conn = get_connection()
    conn.execute("INSERT INTO tests (user_id, score, total) VALUES (?, ?, ?)", (user_id, score, total))
    conn.commit()
    conn.close()
    _schedule_backup()


def get_user_test_stats(user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT COUNT(*), AVG(score * 100.0 / total) FROM tests WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return {"count": row[0] or 0, "avg_score": round(row[1] or 0, 1)}


def get_all_stats():
    conn = get_connection()
    total_students = conn.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0]
    total_solved = conn.execute("SELECT COUNT(*) FROM history").fetchone()[0]
    total_tests = conn.execute("SELECT COUNT(*) FROM tests").fetchone()[0]
    conn.close()
    return {"total_students": total_students, "total_solved": total_solved, "total_tests": total_tests}


def check_achievements(user_id):
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM history WHERE user_id = ?", (user_id,)).fetchone()[0]
    conn.close()
    unlocked = []
    if count >= 1: unlocked.append("🎯 Бірінші қадам")
    if count >= 10: unlocked.append("🔥 Белсенді оқушы")
    if count >= 50: unlocked.append("🏆 Математик")
    if count >= 100: unlocked.append("👑 Шебер")
    return count, unlocked


def get_user_level(points):
    return (points // 10) + 1


def get_level_progress(points):
    return points % 10, 10


def update_streak(user_id):
    conn = get_connection()
    row = conn.execute("SELECT streak, last_active FROM users WHERE id=?", (user_id,)).fetchone()
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    streak = (row["streak"] or 0) if row else 0
    last = row["last_active"] if row else None
    if last == today:
        pass
    elif last == yesterday:
        streak += 1
    else:
        streak = 1
    conn.execute("UPDATE users SET streak=?, last_active=? WHERE id=?", (streak, today, user_id))
    conn.commit()
    conn.close()
    _schedule_backup()
    return streak


def get_adaptive_level(user_id):
    conn = get_connection()
    row = conn.execute("SELECT adaptive_level FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return (row["adaptive_level"] or 1) if row else 1


def set_adaptive_level(user_id, level):
    conn = get_connection()
    conn.execute("UPDATE users SET adaptive_level=? WHERE id=?", (level, user_id))
    conn.commit()
    conn.close()
    _schedule_backup()


def update_adaptive_after_test(user_id, score, total):
    if total == 0:
        return get_adaptive_level(user_id)
    level = get_adaptive_level(user_id)
    pct = score / total
    if pct >= 0.8:
        level = min(3, level + 1)
    elif pct < 0.4:
        level = max(1, level - 1)
    set_adaptive_level(user_id, level)
    return level


def create_class_code(code, grade):
    conn = get_connection()
    try:
        conn.execute("INSERT INTO class_codes (code, grade) VALUES (?, ?)", (code.upper(), grade))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()
        _schedule_backup()


def get_class_by_code(code):
    conn = get_connection()
    row = conn.execute("SELECT * FROM class_codes WHERE code=?", (code.upper(),)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_class_codes():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM class_codes ORDER BY grade").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_class_code(cid):
    conn = get_connection()
    conn.execute("DELETE FROM class_codes WHERE id=?", (cid,))
    conn.commit()
    conn.close()
    _schedule_backup()


def set_user_grade(user_id, grade):
    conn = get_connection()
    conn.execute("UPDATE users SET grade=? WHERE id=?", (grade, user_id))
    conn.commit()
    conn.close()
    _schedule_backup()


def create_homework(title, equations, grade):
    conn = get_connection()
    conn.execute("INSERT INTO homework (title, equations, grade) VALUES (?, ?, ?)",
                 (title, equations, grade))
    conn.commit()
    conn.close()
    _schedule_backup()


def get_homework_for_grade(grade):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM homework WHERE grade=? ORDER BY id DESC", (grade,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_homework():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM homework ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_homework(hid):
    conn = get_connection()
    conn.execute("DELETE FROM homework WHERE id=?", (hid,))
    conn.commit()
    conn.close()
    _schedule_backup()


def mark_homework_submitted(homework_id, user_id):
    conn = get_connection()
    exists = conn.execute(
        "SELECT id FROM homework_submissions WHERE homework_id=? AND user_id=?",
        (homework_id, user_id),
    ).fetchone()
    if not exists:
        conn.execute("INSERT INTO homework_submissions (homework_id, user_id) VALUES (?, ?)",
                     (homework_id, user_id))
        conn.commit()
    conn.close()
    _schedule_backup()


def is_homework_submitted(homework_id, user_id):
    conn = get_connection()
    exists = conn.execute(
        "SELECT id FROM homework_submissions WHERE homework_id=? AND user_id=?",
        (homework_id, user_id),
    ).fetchone()
    conn.close()
    return bool(exists)


def get_homework_submissions_count(homework_id):
    conn = get_connection()
    cnt = conn.execute("SELECT COUNT(*) FROM homework_submissions WHERE homework_id=?",
                       (homework_id,)).fetchone()[0]
    conn.close()
    return cnt


def get_analytics_by_type():
    conn = get_connection()
    rows = conn.execute(
        "SELECT type, COUNT(*) as cnt FROM history GROUP BY type ORDER BY cnt DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_weekly_activity():
    conn = get_connection()
    rows = conn.execute(
        "SELECT DATE(timestamp) as day, COUNT(*) as cnt FROM history GROUP BY DATE(timestamp) ORDER BY day DESC LIMIT 7"
    ).fetchall()
    conn.close()
    return list(reversed([dict(r) for r in rows]))