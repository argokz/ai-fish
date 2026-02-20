from pathlib import Path

import asyncpg
from asyncpg import Pool

from app.config import Settings


async def connect_db(settings: Settings) -> Pool:
    pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=1,
        max_size=20,
        command_timeout=30,
    )
    await ensure_schema(pool)
    return pool


async def close_db(pool: Pool) -> None:
    await pool.close()


async def ensure_schema(pool: Pool) -> None:
    sql_path = Path(__file__).resolve().parents[1] / "sql" / "init.sql"
    if not sql_path.exists():
        return

    schema_sql = sql_path.read_text(encoding="utf-8")
    async with pool.acquire() as conn:
        await conn.execute(schema_sql)

