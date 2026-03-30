import aiosqlite

DB_PATH = "portfolio.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS portfolio (
            asset TEXT PRIMARY KEY,
            quantity REAL,
            avg_price REAL
        )
        """)
        await db.commit()