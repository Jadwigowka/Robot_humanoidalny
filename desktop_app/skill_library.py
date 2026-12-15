"""Lokalna biblioteka demonstracji umiejętności; zapis nie uruchamia silników."""
import json
import re
import sqlite3
from pathlib import Path
from threading import RLock

_NAME = re.compile(r"^[a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ _-]{1,60}$")
_ALLOWED_ACTIONS = {"motor_position", "emotion", "gaze", "wait"}


class SkillLibrary:
    def __init__(self, database_path=None):
        path = Path(database_path or Path.home() / ".robot_humanoidalny" / "skills.sqlite3")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.lock = RLock()
        with self.db:
            self.db.execute("""CREATE TABLE IF NOT EXISTS skills (
                name TEXT PRIMARY KEY, description TEXT NOT NULL,
                steps TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )""")

    @staticmethod
    def validate_steps(steps):
        if not isinstance(steps, list) or not steps or len(steps) > 200:
            raise ValueError("Demonstracja musi mieć od 1 do 200 kroków.")
        for step in steps:
            if not isinstance(step, dict) or step.get("action") not in _ALLOWED_ACTIONS:
                raise ValueError("Demonstracja zawiera nieobsługiwaną akcję.")
            if step["action"] == "motor_position":
                if not isinstance(step.get("target"), int) or not 1 <= step["target"] <= 4:
                    raise ValueError("Nieprawidłowy identyfikator huba.")
                if not isinstance(step.get("motor"), int) or not 0 <= step["motor"] <= 3:
                    raise ValueError("Nieprawidłowy identyfikator silnika.")
                if not isinstance(step.get("angle"), (int, float)) or not -180 <= step["angle"] <= 180:
                    raise ValueError("Kąt musi mieścić się w zakresie -180..180.")
            if step["action"] == "wait" and not 0 <= float(step.get("seconds", -1)) <= 30:
                raise ValueError("Czas oczekiwania musi wynosić 0–30 sekund.")
        return steps

    def save(self, name, steps, description=""):
        if not isinstance(name, str) or not _NAME.fullmatch(name.strip()):
            raise ValueError("Nazwa umiejętności jest nieprawidłowa.")
        if not isinstance(description, str) or len(description) > 500:
            raise ValueError("Opis jest zbyt długi.")
        validated = self.validate_steps(steps)
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO skills(name,description,steps) VALUES(?,?,?)",
                            (name.strip(), description, json.dumps(validated, ensure_ascii=False)))
        return {"name": name.strip(), "step_count": len(validated), "executable": False}

    def list(self):
        with self.lock:
            rows = self.db.execute("SELECT name,description,steps,created_at FROM skills ORDER BY name").fetchall()
        return [{"name": n, "description": d, "steps": json.loads(s), "created_at": c}
                for n, d, s, c in rows]

    def close(self):
        self.db.close()
