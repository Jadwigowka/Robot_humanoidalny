"""Lokalna pamięć robota oparta na SQLite.

Baza pozostaje na komputerze. Do Gemini przekazywany jest tylko kontekst
potrzebny do odpowiedzi, tak samo jak treść bieżącej rozmowy.
"""

import sqlite3
from pathlib import Path
from threading import RLock


class RobotMemory:
    """Przechowuje krótką historię rozmów i jawnie zapisane fakty."""

    def __init__(self, database_path=None):
        if database_path is None:
            database_path = Path.home() / ".robot_humanoidalny" / "robot_memory.sqlite3"

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = RLock()
        self.connection = sqlite3.connect(
            str(self.database_path),
            check_same_thread=False
        )
        self.connection.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self):
        with self.lock, self.connection:
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def add_message(self, role, content):
        """Zapisuje wiadomość i ogranicza historię do 300 wpisów."""
        if role not in ("user", "assistant") or not content:
            return

        with self.lock, self.connection:
            self.connection.execute(
                "INSERT INTO messages (role, content) VALUES (?, ?)",
                (role, str(content)[:6000])
            )
            self.connection.execute(
                """
                DELETE FROM messages
                WHERE id NOT IN (
                    SELECT id FROM messages ORDER BY id DESC LIMIT 300
                )
                """
            )

    def add_fact(self, content, category="użytkownik"):
        """Zapisuje fakt tylko wtedy, gdy nie jest pusty."""
        content = str(content).strip()
        if not content:
            return False

        with self.lock, self.connection:
            cursor = self.connection.execute(
                "INSERT OR IGNORE INTO facts (category, content) VALUES (?, ?)",
                (str(category)[:80], content[:1000])
            )
            return cursor.rowcount > 0

    def get_facts(self, limit=30):
        with self.lock:
            rows = self.connection.execute(
                "SELECT category, content FROM facts ORDER BY id DESC LIMIT ?",
                (int(limit),)
            ).fetchall()
        return rows

    def get_recent_messages(self, limit=8):
        with self.lock:
            rows = self.connection.execute(
                "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
                (int(limit),)
            ).fetchall()
        return list(reversed(rows))

    def build_context(self, max_chars=3500):
        """Buduje krótki kontekst pamięci dla modelu językowego."""
        sections = []
        facts = self.get_facts()
        messages = self.get_recent_messages()

        if facts:
            sections.append("ZAPISANE INFORMACJE:")
            sections.extend(f"- {category}: {content}" for category, content in facts)

        if messages:
            sections.append("OSTATNIE ROZMOWY:")
            for role, content in messages:
                label = "Użytkownik" if role == "user" else "Robot"
                sections.append(f"{label}: {content}")

        return "\n".join(sections)[-max_chars:]

    def summary(self):
        facts = self.get_facts(limit=100)
        messages = self.get_recent_messages(limit=10)
        return {"facts": facts, "recent_messages": messages}

    def clear_messages(self):
        """Czyści historię rozmów, ale pozostawia zapisane fakty."""
        with self.lock, self.connection:
            self.connection.execute("DELETE FROM messages")

    def close(self):
        with self.lock:
            self.connection.close()
