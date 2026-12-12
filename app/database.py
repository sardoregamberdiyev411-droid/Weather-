import os
import time

import aiosqlite


class Database:
    def __init__(self, path):
        self.path = path

    async def init(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """CREATE TABLE IF NOT EXISTS destinations(
                    chat_id INTEGER PRIMARY KEY,
                    chat_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    city TEXT NOT NULL,
                    lat REAL NOT NULL,
                    lon REAL NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    added_by INTEGER
                )"""
            )
            await db.execute(
                """CREATE TABLE IF NOT EXISTS processed_updates(
                    update_id INTEGER PRIMARY KEY,
                    processed_at INTEGER NOT NULL
                )"""
            )
            await db.commit()

    async def claim_update(self, update_id):
        """Atomically claim a Telegram update; return False for duplicates."""
        now = int(time.time())
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "DELETE FROM processed_updates WHERE processed_at < ?",
                (now - 7 * 24 * 60 * 60,),
            )
            cursor = await db.execute(
                """INSERT OR IGNORE INTO processed_updates(update_id, processed_at)
                   VALUES(?, ?)""",
                (update_id, now),
            )
            await db.commit()
            return cursor.rowcount == 1

    async def release_update(self, update_id):
        """Allow Telegram to retry an update if its handler failed."""
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "DELETE FROM processed_updates WHERE update_id = ?",
                (update_id,),
            )
            await db.commit()

    async def save(
        self, chat_id, chat_type, title, city, lat, lon, added_by=None
    ):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """INSERT INTO destinations(
                    chat_id, chat_type, title, city, lat, lon, active, added_by
                ) VALUES(?,?,?,?,?,?,1,?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    chat_type=excluded.chat_type,
                    title=excluded.title,
                    city=excluded.city,
                    lat=excluded.lat,
                    lon=excluded.lon,
                    active=1,
                    added_by=excluded.added_by""",
                (chat_id, chat_type, title, city, lat, lon, added_by),
            )
            await db.commit()

    async def get(self, chat_id):
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT * FROM destinations WHERE chat_id=?", (chat_id,)
            )
            row = await cur.fetchone()
            return dict(row) if row else None

    async def active(self, chat_id, value):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE destinations SET active=? WHERE chat_id=?",
                (int(value), chat_id),
            )
            await db.commit()

    async def list(self, only_active=False):
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            query = "SELECT * FROM destinations"
            if only_active:
                query += " WHERE active=1"
            cur = await db.execute(query)
            return [dict(row) for row in await cur.fetchall()]
