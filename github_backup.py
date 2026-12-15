import os
import base64
import requests
from datetime import datetime

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "qasy1bekuly/ai-math-teacher")
DB_PATH = os.path.join(os.path.dirname(__file__), "math_teacher.db")


def restore_db():
    """Іске қосылғанда GitHub-тан соңғы дерекқорды жүктеп алу."""
    if not GITHUB_TOKEN:
        print("⚠️ GITHUB_TOKEN орнатылмаған — restore өткізілді")
        return False
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/math_teacher.db"
        headers = {"Authorization": f"token {GITHUB_TOKEN}"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            data = r.json()
            content = base64.b64decode(data["content"])
            with open(DB_PATH, "wb") as f:
                f.write(content)
            print(f"✅ DB restored from GitHub ({len(content)} bytes)")
            return True
        print(f"Restore: backup not found ({r.status_code})")
        return False
    except Exception as e:
        print(f"Restore error: {e}")
        return False


def backup_db():
    """Дерекқорды GitHub-қа сақтау."""
    if not GITHUB_TOKEN:
        return False
    try:
        if not os.path.exists(DB_PATH):
            return False
        with open(DB_PATH, "rb") as f:
            content = base64.b64encode(f.read()).decode()

        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/math_teacher.db"
        headers = {"Authorization": f"token {GITHUB_TOKEN}"}

        # Бар файлдың SHA-сын алу (жаңарту үшін қажет)
        r = requests.get(url, headers=headers, timeout=15)
        sha = r.json().get("sha") if r.status_code == 200 else None

        payload = {
            "message": f"Auto-backup {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "content": content,
        }
        if sha:
            payload["sha"] = sha

        r = requests.put(url, headers=headers, json=payload, timeout=20)
        if r.status_code in (200, 201):
            print("✅ DB backed up to GitHub")
            return True
        print(f"Backup failed: {r.status_code} {r.text[:200]}")
        return False
    except Exception as e:
        print(f"Backup error: {e}")
        return False