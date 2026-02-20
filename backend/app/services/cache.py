import json
from datetime import date, datetime, timedelta

from asyncpg import Pool, Record

from app.schemas import SlotForecast, TimeSlot

SLOTS_ORDER: tuple[TimeSlot, ...] = (
    TimeSlot.MORNING,
    TimeSlot.DAY,
    TimeSlot.EVENING,
)


def _expected_slot_keys(days: int, start_date: date) -> set[tuple[date, str]]:
    keys: set[tuple[date, str]] = set()
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        for slot in SLOTS_ORDER:
            keys.add((day, slot.value))
    return keys


async def get_cached_forecast(
    pool: Pool,
    location_hash: str,
    fish_type: str,
    days: int,
    start_date: date,
) -> list[Record]:
    end_date = start_date + timedelta(days=days - 1)
    query = """
        SELECT
            forecast_date,
            time_slot,
            bite_score,
            ai_explanation,
            best_hours,
            provider,
            created_at
        FROM forecast_cache
        WHERE location_hash = $1
          AND target_fish = $2
          AND forecast_date >= $3
          AND forecast_date <= $4
          AND expires_at > NOW()
        ORDER BY forecast_date, time_slot
    """

    rows = await pool.fetch(query, location_hash, fish_type.lower(), start_date, end_date)
    if not rows:
        return []

    expected = _expected_slot_keys(days, start_date)
    got = {(row["forecast_date"], row["time_slot"]) for row in rows}
    if expected.issubset(got):
        return rows
    return []


async def upsert_forecast_rows(
    pool: Pool,
    location_hash: str,
    fish_type: str,
    forecasts: list[SlotForecast],
    cache_ttl_hours: int,
) -> None:
    query = """
        INSERT INTO forecast_cache (
            location_hash,
            target_fish,
            forecast_date,
            time_slot,
            bite_score,
            ai_explanation,
            best_hours,
            provider,
            created_at,
            expires_at
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10)
        ON CONFLICT (location_hash, target_fish, forecast_date, time_slot)
        DO UPDATE SET
            bite_score = EXCLUDED.bite_score,
            ai_explanation = EXCLUDED.ai_explanation,
            best_hours = EXCLUDED.best_hours,
            provider = EXCLUDED.provider,
            created_at = EXCLUDED.created_at,
            expires_at = EXCLUDED.expires_at
    """

    created_at = datetime.utcnow()
    expires_at = created_at + timedelta(hours=cache_ttl_hours)
    fish_lower = fish_type.lower()

    payload = [
        (
            location_hash,
            fish_lower,
            item.date,
            item.slot.value,
            item.score,
            item.summary,
            json.dumps(item.best_hours, ensure_ascii=False),
            item.provider,
            created_at,
            expires_at,
        )
        for item in forecasts
    ]

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.executemany(query, payload)

