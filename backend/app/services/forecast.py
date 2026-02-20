import asyncio
import hashlib
import json
from datetime import date, datetime

import httpx
from asyncpg import Pool

from app.config import Settings
from app.schemas import ForecastRequest, ForecastResponse, SlotForecast
from app.services.analyzer import build_analyzer
from app.services.cache import get_cached_forecast, upsert_forecast_rows
from app.services.weather import build_slot_weather, fetch_open_meteo_forecast


def make_location_hash(latitude: float, longitude: float, grid_size_deg: float) -> str:
    lat_bucket = round(latitude / grid_size_deg) * grid_size_deg
    lon_bucket = round(longitude / grid_size_deg) * grid_size_deg
    raw = f"{lat_bucket:.4f}:{lon_bucket:.4f}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def score_to_color(score: int) -> str:
    if score >= 7:
        return "green"
    if score >= 4:
        return "yellow"
    return "red"


def _rows_to_response(
    rows: list,
    location_hash: str,
    fish_type: str,
    days: int,
) -> ForecastResponse:
    slots: list[SlotForecast] = []
    for row in rows:
        best_hours_raw = row["best_hours"]
        if isinstance(best_hours_raw, str):
            try:
                best_hours = json.loads(best_hours_raw)
            except Exception:  # noqa: BLE001 - broken cache entry fallback
                best_hours = []
        elif isinstance(best_hours_raw, list):
            best_hours = best_hours_raw
        else:
            best_hours = []

        slots.append(
            SlotForecast(
                date=row["forecast_date"],
                slot=row["time_slot"],
                score=row["bite_score"],
                color=score_to_color(row["bite_score"]),
                summary=row["ai_explanation"],
                best_hours=best_hours,
                provider=row["provider"],
                generated_at=row["created_at"],
            )
        )
    return ForecastResponse(
        source="cache",
        location_hash=location_hash,
        fish_type=fish_type,
        days=days,
        slots=slots,
    )


async def analyze_forecast(
    *,
    request: ForecastRequest,
    settings: Settings,
    db_pool: Pool,
    http_client: httpx.AsyncClient,
) -> ForecastResponse:
    location_hash = make_location_hash(
        latitude=request.latitude,
        longitude=request.longitude,
        grid_size_deg=settings.location_grid_size_deg,
    )
    today = date.today()

    cached_rows = await get_cached_forecast(
        pool=db_pool,
        location_hash=location_hash,
        fish_type=request.fish_type,
        days=request.days,
        start_date=today,
    )
    if cached_rows and not request.force_refresh:
        return _rows_to_response(
            rows=cached_rows,
            location_hash=location_hash,
            fish_type=request.fish_type,
            days=request.days,
        )

    try:
        payload = await fetch_open_meteo_forecast(
            client=http_client,
            settings=settings,
            latitude=request.latitude,
            longitude=request.longitude,
            timezone=request.timezone,
            days=request.days,
        )
    except Exception:
        if cached_rows:
            return _rows_to_response(
                rows=cached_rows,
                location_hash=location_hash,
                fish_type=request.fish_type,
                days=request.days,
            )
        raise

    weather_slots = build_slot_weather(payload, days=request.days)
    if not weather_slots:
        if cached_rows:
            return _rows_to_response(
                rows=cached_rows,
                location_hash=location_hash,
                fish_type=request.fish_type,
                days=request.days,
            )
        raise RuntimeError("No slot weather data available for requested horizon")

    analyzer = build_analyzer(http_client, settings)
    semaphore = asyncio.Semaphore(settings.max_parallel_analysis)

    async def run_one(slot_weather):
        async with semaphore:
            analysis = await analyzer.analyze(
                slot_weather=slot_weather,
                fish_type=request.fish_type,
                context=request.country_context,
            )
            return SlotForecast(
                date=slot_weather.date,
                slot=slot_weather.slot,
                score=analysis.score,
                color=score_to_color(analysis.score),
                summary=analysis.summary,
                best_hours=analysis.best_hours,
                provider=analysis.provider,
                generated_at=datetime.utcnow(),
            )

    fresh_slots = list(await asyncio.gather(*(run_one(slot_weather) for slot_weather in weather_slots)))

    await upsert_forecast_rows(
        pool=db_pool,
        location_hash=location_hash,
        fish_type=request.fish_type,
        forecasts=fresh_slots,
        cache_ttl_hours=settings.cache_ttl_hours,
    )

    return ForecastResponse(
        source="fresh",
        location_hash=location_hash,
        fish_type=request.fish_type,
        days=request.days,
        slots=fresh_slots,
    )
