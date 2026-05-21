"""SQLite 存储模块：去重检查 + 推送记录持久化"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pushed_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    feed_url TEXT NOT NULL,
    title TEXT NOT NULL,
    link TEXT NOT NULL,
    summary TEXT DEFAULT '',
    published_at TEXT DEFAULT '',
    matched_keywords TEXT DEFAULT '[]',
    pushed_at TEXT DEFAULT (datetime('now', 'localtime')),
    status TEXT DEFAULT 'sent'
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_link ON pushed_entries(link);
CREATE INDEX IF NOT EXISTS idx_source_name ON pushed_entries(source_name);
CREATE INDEX IF NOT EXISTS idx_pushed_at ON pushed_entries(pushed_at);
"""


class NewsStorage:
    def __init__(self, db_path: str = "data/news_push.db"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.executescript(SCHEMA_SQL)

    def is_pushed(self, link: str) -> bool:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM pushed_entries WHERE link = ?", (link,)
            ).fetchone()
            return row is not None

    def mark_pushed(
        self,
        source_name: str,
        feed_url: str,
        title: str,
        link: str,
        summary: str = "",
        published_at: str = "",
        matched_keywords: Optional[List[str]] = None,
        status: str = "sent",
    ):
        keywords_json = json.dumps(matched_keywords or [], ensure_ascii=False)
        with self._get_conn() as conn:
            conn.execute(
                """INSERT INTO pushed_entries
                   (source_name, feed_url, title, link, summary, published_at, matched_keywords, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (source_name, feed_url, title, link, summary, published_at, keywords_json, status),
            )

    def get_recent(self, limit: int = 50, source_name: Optional[str] = None) -> List[dict]:
        with self._get_conn() as conn:
            if source_name:
                rows = conn.execute(
                    "SELECT * FROM pushed_entries WHERE source_name = ? ORDER BY pushed_at DESC LIMIT ?",
                    (source_name, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM pushed_entries ORDER BY pushed_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def get_stats(self) -> dict:
        with self._get_conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM pushed_entries").fetchone()[0]
            today = datetime.now().strftime("%Y-%m-%d")
            today_count = conn.execute(
                "SELECT COUNT(*) FROM pushed_entries WHERE date(pushed_at) = ?", (today,)
            ).fetchone()[0]
            by_source = conn.execute(
                "SELECT source_name, COUNT(*) as cnt FROM pushed_entries GROUP BY source_name ORDER BY cnt DESC"
            ).fetchall()
            return {
                "total": total,
                "today": today_count,
                "by_source": [dict(r) for r in by_source],
            }
