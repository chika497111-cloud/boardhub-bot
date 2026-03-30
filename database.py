import aiosqlite
import hashlib
from datetime import datetime

DB_PATH = "boardhub.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                city TEXT NOT NULL,
                ad_type TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                phone TEXT,
                media TEXT,
                content_hash TEXT,
                status TEXT DEFAULT 'published',
                message_id INTEGER,
                created_at TEXT DEFAULT (datetime('now')),
                published_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_activity (
                user_id INTEGER PRIMARY KEY,
                last_ad_at TEXT,
                ad_count INTEGER DEFAULT 0,
                is_banned INTEGER DEFAULT 0
            )
        """)
        await db.commit()


def compute_hash(description: str) -> str:
    return hashlib.md5(description.lower().strip().encode()).hexdigest()


async def is_duplicate(content_hash: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id FROM ads WHERE content_hash = ? AND status != 'deleted'",
            (content_hash,),
        )
        return await cursor.fetchone() is not None


async def save_ad(user_id: int, username: str | None, city: str, ad_type: str,
                  category: str, description: str, phone: str,
                  media: str, content_hash: str, message_id: int | None = None) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO ads (user_id, username, city, ad_type, category, description,
                               phone, media, content_hash, message_id, published_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (user_id, username, city, ad_type, category, description,
             phone, media, content_hash, message_id),
        )
        await db.execute(
            """INSERT INTO user_activity (user_id, last_ad_at, ad_count)
               VALUES (?, datetime('now'), 1)
               ON CONFLICT(user_id) DO UPDATE SET
                   last_ad_at = datetime('now'),
                   ad_count = ad_count + 1""",
            (user_id,),
        )
        await db.commit()
        return cursor.lastrowid


async def get_ad(ad_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM ads WHERE id = ?", (ad_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_ad_status(ad_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE ads SET status = ? WHERE id = ?",
            (status, ad_id),
        )
        await db.commit()


async def delete_ad_message_id(ad_id: int) -> int | None:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT message_id FROM ads WHERE id = ?", (ad_id,)
        )
        row = await cursor.fetchone()
        if row:
            await db.execute(
                "UPDATE ads SET status = 'deleted' WHERE id = ?", (ad_id,)
            )
            await db.commit()
            return row[0]
        return None


async def check_cooldown(user_id: int, cooldown_seconds: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT last_ad_at FROM user_activity WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        if not row or not row[0]:
            return 0
        last = datetime.fromisoformat(row[0])
        diff = (datetime.utcnow() - last).total_seconds()
        if diff < cooldown_seconds:
            return int(cooldown_seconds - diff)
        return 0


async def is_user_banned(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT is_banned FROM user_activity WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        return bool(row and row[0])


async def set_user_ban(user_id: int, banned: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO user_activity (user_id, is_banned)
               VALUES (?, ?)
               ON CONFLICT(user_id) DO UPDATE SET is_banned = ?""",
            (user_id, int(banned), int(banned)),
        )
        await db.commit()


async def get_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM ads")
        total = (await cursor.fetchone())[0]
        cursor = await db.execute("SELECT COUNT(*) FROM ads WHERE status = 'published'")
        published = (await cursor.fetchone())[0]
        cursor = await db.execute("SELECT COUNT(*) FROM ads WHERE status = 'deleted'")
        deleted = (await cursor.fetchone())[0]
        cursor = await db.execute("SELECT COUNT(DISTINCT user_id) FROM ads")
        users = (await cursor.fetchone())[0]
        return {
            "total": total,
            "published": published,
            "deleted": deleted,
            "users": users,
        }
