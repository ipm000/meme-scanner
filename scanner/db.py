"""SQLite database for storing discovered tokens."""
import aiosqlite
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "tokens.db")


async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    return db


async def init_db():
    db = await get_db()
    await db.execute("""
        CREATE TABLE IF NOT EXISTS tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chain TEXT NOT NULL,
            pool_address TEXT NOT NULL UNIQUE,
            token_address TEXT,
            name TEXT,
            symbol TEXT,
            price_usd REAL,
            fdv_usd REAL,
            volume_h1 REAL DEFAULT 0,
            volume_h24 REAL DEFAULT 0,
            buys_h1 INTEGER DEFAULT 0,
            sells_h1 INTEGER DEFAULT 0,
            buys_h24 INTEGER DEFAULT 0,
            sells_h24 INTEGER DEFAULT 0,
            price_change_h1 REAL DEFAULT 0,
            price_change_h24 REAL DEFAULT 0,
            liquidity_usd REAL DEFAULT 0,
            risk_score INTEGER DEFAULT 0,
            risk_label TEXT DEFAULT 'unknown',
            social_links TEXT,
            created_at TEXT,
            discovered_at TEXT DEFAULT (datetime('now')),
            last_updated TEXT DEFAULT (datetime('now')),
            flagged INTEGER DEFAULT 0
        )
    """)
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_discovered ON tokens(discovered_at DESC)
    """)
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_chain ON tokens(chain)
    """)
    await db.execute("""
        CREATE INDEX IF NOT EXISTS idx_risk ON tokens(risk_score)
    """)
    await db.commit()
    await db.close()


async def upsert_token(data: dict):
    db = await get_db()
    await db.execute("""
        INSERT INTO tokens (chain, pool_address, token_address, name, symbol,
            price_usd, fdv_usd, volume_h1, volume_h24, buys_h1, sells_h1,
            buys_h24, sells_h24, price_change_h1, price_change_h24,
            liquidity_usd, risk_score, risk_label, social_links, created_at, last_updated)
        VALUES (:chain, :pool_address, :token_address, :name, :symbol,
            :price_usd, :fdv_usd, :volume_h1, :volume_h24, :buys_h1, :sells_h1,
            :buys_h24, :sells_h24, :price_change_h1, :price_change_h24,
            :liquidity_usd, :risk_score, :risk_label, :social_links, :created_at, datetime('now'))
        ON CONFLICT(pool_address) DO UPDATE SET
            price_usd=excluded.price_usd,
            fdv_usd=excluded.fdv_usd,
            volume_h1=excluded.volume_h1,
            volume_h24=excluded.volume_h24,
            buys_h1=excluded.buys_h1,
            sells_h1=excluded.sells_h1,
            buys_h24=excluded.buys_h24,
            sells_h24=excluded.sells_h24,
            price_change_h1=excluded.price_change_h1,
            price_change_h24=excluded.price_change_h24,
            liquidity_usd=excluded.liquidity_usd,
            risk_score=excluded.risk_score,
            risk_label=excluded.risk_label,
            social_links=excluded.social_links,
            last_updated=datetime('now')
    """, data)
    await db.commit()
    await db.close()


async def get_tokens(chain=None, limit=50, offset=0, sort_by="discovered_at", flagged_only=False):
    db = await get_db()
    query = "SELECT * FROM tokens WHERE 1=1"
    params = []
    if chain:
        query += " AND chain = ?"
        params.append(chain)
    if flagged_only:
        query += " AND flagged = 1"
    query += f" ORDER BY {sort_by} DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()
    await db.close()
    return [dict(r) for r in rows]


async def toggle_flag(pool_address: int, flagged: int):
    db = await get_db()
    await db.execute("UPDATE tokens SET flagged = ? WHERE pool_address = ?", (flagged, pool_address))
    await db.commit()
    await db.close()


async def get_stats():
    db = await get_db()
    stats = {}
    for chain in ["solana", "base", "ethereum", "bsc"]:
        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM tokens WHERE chain = ?", (chain,)
        )
        row = await cursor.fetchone()
        stats[chain] = row["cnt"] if row else 0
    cursor = await db.execute("SELECT COUNT(*) as cnt FROM tokens")
    row = await cursor.fetchone()
    stats["total"] = row["cnt"] if row else 0
    await db.close()
    return stats
