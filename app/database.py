import sqlite3
from pathlib import Path
from datetime import datetime


APP_DIR = Path.home() / "AppData" / "Local" / "OMNIX"
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = APP_DIR / "omnix.db"


class ChatDatabase:
    def __init__(self) -> None:
        self.connection = sqlite3.connect(DB_PATH)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self._initialize()

    def _initialize(self) -> None:
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL DEFAULT 'New chat',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
                        ON DELETE CASCADE
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    content TEXT NOT NULL,
                    added_at TEXT NOT NULL,
                    UNIQUE(source_path)
                )
            """)

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.connection.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    def create_conversation(self) -> int:
        now = self._now()
        with self.connection:
            cursor = self.connection.execute(
                "INSERT INTO conversations(title, created_at, updated_at) VALUES (?, ?, ?)",
                ("New chat", now, now),
            )
        return int(cursor.lastrowid)

    def list_conversations(self, search: str = ""):
        if search.strip():
            term = f"%{search.strip()}%"
            return self.connection.execute(
                "SELECT DISTINCT c.id, c.title, c.updated_at FROM conversations c "
                "LEFT JOIN messages m ON m.conversation_id = c.id "
                "WHERE c.title LIKE ? OR m.content LIKE ? "
                "ORDER BY c.updated_at DESC",
                (term, term),
            ).fetchall()
        return self.connection.execute(
            "SELECT id, title, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()

    def get_messages(self, conversation_id: int, limit: int | None = None):
        if limit and limit > 0:
            return self.connection.execute(
                "SELECT role, content FROM messages WHERE conversation_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (conversation_id, limit),
            ).fetchall()[::-1]
        return self.connection.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id",
            (conversation_id,),
        ).fetchall()

    def add_message(self, conversation_id: int, role: str, content: str) -> None:
        now = self._now()
        with self.connection:
            self.connection.execute(
                "INSERT INTO messages(conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (conversation_id, role, content, now),
            )
            row = self.connection.execute(
                "SELECT title FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if role == "user" and row and row["title"] == "New chat":
                title = " ".join(content.strip().split())[:42] or "New chat"
            else:
                title = row["title"] if row else "New chat"
            self.connection.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, now, conversation_id),
            )

    def rename_conversation(self, conversation_id: int, title: str) -> None:
        clean_title = " ".join(title.strip().split())[:60] or "New chat"
        with self.connection:
            self.connection.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (clean_title, self._now(), conversation_id),
            )

    def delete_conversation(self, conversation_id: int) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))

    def clear_conversation(self, conversation_id: int) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            self.connection.execute(
                "UPDATE conversations SET title = 'New chat', updated_at = ? WHERE id = ?",
                (self._now(), conversation_id),
            )

    def add_document(self, name: str, source_path: str, content: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO documents(name, source_path, content, added_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(source_path) DO UPDATE SET name=excluded.name, "
                "content=excluded.content, added_at=excluded.added_at",
                (name, source_path, content, self._now()),
            )

    def list_documents(self):
        return self.connection.execute(
            "SELECT id, name, source_path, added_at FROM documents ORDER BY added_at DESC"
        ).fetchall()

    def get_relevant_documents(self, query: str, limit: int = 3):
        words = {word.lower() for word in query.split() if len(word) > 3}
        if not words:
            return []
        rows = self.connection.execute(
            "SELECT id, name, content FROM documents"
        ).fetchall()
        scored = []
        for row in rows:
            text = row["content"]
            lowered = text.lower()
            score = sum(lowered.count(word) for word in words)
            if score:
                scored.append((score, row))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [row for _, row in scored[:limit]]

    def delete_document(self, document_id: int) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    def close(self) -> None:
        self.connection.close()
