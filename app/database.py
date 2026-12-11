import os
import aiosqlite
class Database:
    def __init__(self,path): self.path=path
    async def init(self):
        os.makedirs(os.path.dirname(self.path) or '.',exist_ok=True)
        async with aiosqlite.connect(self.path) as db:
            await db.execute('''CREATE TABLE IF NOT EXISTS destinations(chat_id INTEGER PRIMARY KEY,chat_type TEXT NOT NULL,title TEXT NOT NULL,city TEXT NOT NULL,lat REAL NOT NULL,lon REAL NOT NULL,active INTEGER NOT NULL DEFAULT 1,added_by INTEGER)'''); await db.commit()
    async def save(self,chat_id,chat_type,title,city,lat,lon,added_by=None):
        async with aiosqlite.connect(self.path) as db:
            await db.execute('''INSERT INTO destinations(chat_id,chat_type,title,city,lat,lon,active,added_by) VALUES(?,?,?,?,?,?,1,?) ON CONFLICT(chat_id) DO UPDATE SET chat_type=excluded.chat_type,title=excluded.title,city=excluded.city,lat=excluded.lat,lon=excluded.lon,active=1,added_by=excluded.added_by''',(chat_id,chat_type,title,city,lat,lon,added_by)); await db.commit()
    async def get(self,chat_id):
        async with aiosqlite.connect(self.path) as db:
            db.row_factory=aiosqlite.Row
            cur=await db.execute('SELECT * FROM destinations WHERE chat_id=?',(chat_id,))
            row=await cur.fetchone()
            return dict(row) if row else None
    async def active(self,chat_id,value):
        async with aiosqlite.connect(self.path) as db: await db.execute('UPDATE destinations SET active=? WHERE chat_id=?',(int(value),chat_id)); await db.commit()
    async def list(self,only_active=False):
        async with aiosqlite.connect(self.path) as db:
            db.row_factory=aiosqlite.Row; cur=await db.execute('SELECT * FROM destinations'+(' WHERE active=1' if only_active else '')); return [dict(x) for x in await cur.fetchall()]
