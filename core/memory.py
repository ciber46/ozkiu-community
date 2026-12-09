# Copyright (C) 2026 Jesus Nava
# SPDX-License-Identifier: AGPL-3.0-only

"""Local SQLite memory, adapted from the original OZKIU core."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "memory" / "ozkiu.db"

class Memory:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else DB
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        # Create the file with private permissions before SQLite opens it.
        try:
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
        with self.connection() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(person, content)
            )""")

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def remember(self, person, content):
        with self.connection() as conn:
            conn.execute("INSERT OR IGNORE INTO memories (person, content) VALUES (?, ?)", (person, content))

    def recall(self, person):
        with self.connection() as conn:
            rows = conn.execute("SELECT content FROM memories WHERE person = ? ORDER BY id DESC", (person,)).fetchall()
        return [row[0] for row in rows]

    def forget(self, person, content):
        with self.connection() as conn:
            cursor = conn.execute("DELETE FROM memories WHERE person = ? AND content = ?", (person, content))
            return cursor.rowcount > 0
