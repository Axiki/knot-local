"""Persistent text history. No networking or audio persistence."""
import json
import os
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path
from datetime import datetime, timezone

MAX_TEXT = 100_000

def default_path():
    override = os.getenv("KNOT_LOCAL_DATA")
    if override:
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    return base / "Knot Local" / "history.sqlite3"

def clean(text):
    """Conservative whitespace-only cleanup; never translates, drops words or invents words."""
    return "\n".join(re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines()).strip()

def _normal(text):
    return unicodedata.normalize("NFKC", text).casefold()

class History:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else default_path()
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(self.path)
        if os.name == "posix":
            self.path.chmod(0o600)
        self.db.row_factory = sqlite3.Row
        self.db.create_function("fold", 1, _normal, deterministic=True)
        self.db.executescript("""
          PRAGMA secure_delete=ON;
          CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK(kind IN ('voice','clipboard','note')),
            raw TEXT NOT NULL,
            edited TEXT NOT NULL,
            created TEXT NOT NULL
          );
        """)

    def close(self):
        self.db.close()

    def add(self, kind, raw):
        if kind not in {"voice","clipboard","note"}:
            raise ValueError("Unknown entry type")
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Empty text is not saved")
        if len(raw) > MAX_TEXT:
            raise ValueError("Entry exceeds the 100,000 character limit")
        edited = clean(raw) if kind == "voice" else raw
        with self.db:
            cur = self.db.execute("INSERT INTO entries(kind,raw,edited,created) VALUES(?,?,?,?)",
                                  (kind, raw, edited, datetime.now(timezone.utc).isoformat()))
        return cur.lastrowid

    def get(self, entry_id):
        row = self.db.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone()
        if row is None:
            raise KeyError(entry_id)
        return dict(row)

    def edit(self, entry_id, text):
        if not text.strip() or len(text)>MAX_TEXT:
            raise ValueError("Edited text must contain 1–100,000 characters")
        self.get(entry_id)
        with self.db:
            self.db.execute("UPDATE entries SET edited=? WHERE id=?", (text, entry_id))

    def search(self, query="", kind=None, limit=100):
        if kind not in {None,"voice","clipboard","note"}:
            raise ValueError("Unknown entry type")
        if not 1 <= limit <= 10000:
            raise ValueError("Limit must be 1–10000")
        q = _normal(query.strip())
        rows = self.db.execute("""SELECT * FROM entries
          WHERE (? IS NULL OR kind=?) AND (instr(fold(raw),?) OR instr(fold(edited),?) OR ?='')
          ORDER BY id DESC LIMIT ?""", (kind,kind,q,q,q,limit))
        return [dict(r) for r in rows]

    def delete(self, entry_id):
        with self.db:
            self.db.execute("DELETE FROM entries WHERE id=?", (entry_id,))

    def clear(self):
        with self.db:
            self.db.execute("DELETE FROM entries")
        self.db.execute("VACUUM")

    def export(self, path):
        rows = [dict(r) for r in self.db.execute("SELECT * FROM entries ORDER BY id")]
        # Exclusive creation prevents accidental overwrites.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump({"format":1, "entries": rows}, out, ensure_ascii=False, indent=2)
