import asyncio
import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import httpx
from asyncpg import Pool
from fastapi import FastAPI

from app.config import Settings
from app.schemas import ForecastRequest, SyncJobResponse, SyncPreloadRequest
from app.services.forecast import analyze_forecast, make_location_hash

SYNC_STATUS_QUEUED = "queued"
SYNC_STATUS_RUNNING = "running"
SYNC_STATUS_COMPLETED = "completed"
SYNC_STATUS_PARTIAL = "partial"
SYNC_STATUS_FAILED = "failed"


@dataclass(frozen=True)
class SyncQueueItem:
    job_id: UUID


async def create_sync_job(pool: Pool, payload: SyncPreloadRequest) -> SyncJobResponse:
    query = """
        INSERT INTO sync_jobs (
            user_id,
            status,
            fish_types,
            days,
            timezone,
            spot_ids,
            country_context,
            force_refresh,
            total_targets,
            processed_targets,
            success_targets,
            failed_targets
        )
        VALUES ($1, $2, $3::jsonb, $4, $5, $6::jsonb, $7, $8, 0, 0, 0, 0)
        RETURNING *
    """
    row = await pool.fetchrow(
        query,
        payload.user_id,
        SYNC_STATUS_QUEUED,
        json.dumps(payload.fish_types, ensure_ascii=False),
        payload.days,
        payload.timezone,
        json.dumps([str(item) for item in (payload.spot_ids or [])]),
        payload.country_context,
        payload.force_refresh,
    )
    return _row_to_job(row)


async def get_sync_job(pool: Pool, job_id: UUID) -> SyncJobResponse | None:
    row = await pool.fetchrow("SELECT * FROM sync_jobs WHERE id = $1", job_id)
    if not row:
        return None
    return _row_to_job(row)


async def list_sync_jobs(pool: Pool, user_id: UUID, limit: int = 20) -> list[SyncJobResponse]:
    query = """
        SELECT *
        FROM sync_jobs
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2
    """
    rows = await pool.fetch(query, user_id, limit)
    return [_row_to_job(row) for row in rows]


async def _set_job_running(pool: Pool, job_id: UUID) -> None:
    query = """
        UPDATE sync_jobs
        SET status = $2,
            started_at = COALESCE(started_at, NOW()),
            error = NULL
        WHERE id = $1
    """
    await pool.execute(query, job_id, SYNC_STATUS_RUNNING)


async def _set_job_total(pool: Pool, job_id: UUID, total_targets: int) -> None:
    query = """
        UPDATE sync_jobs
        SET total_targets = $2
        WHERE id = $1
    """
    await pool.execute(query, job_id, total_targets)


async def _increment_job_progress(pool: Pool, job_id: UUID, success: bool) -> None:
    query = """
        UPDATE sync_jobs
        SET
            processed_targets = processed_targets + 1,
            success_targets = success_targets + CASE WHEN $2 THEN 1 ELSE 0 END,
            failed_targets = failed_targets + CASE WHEN $2 THEN 0 ELSE 1 END
        WHERE id = $1
    """
    await pool.execute(query, job_id, success)


async def _finish_job(pool: Pool, job_id: UUID, status: str, error: str | None) -> None:
    query = """
        UPDATE sync_jobs
        SET status = $2,
            finished_at = NOW(),
            error = $3
        WHERE id = $1
    """
    await pool.execute(query, job_id, status, error)


async def _load_job_for_processing(pool: Pool, job_id: UUID) -> dict[str, Any] | None:
    row = await pool.fetchrow("SELECT * FROM sync_jobs WHERE id = $1", job_id)
    if not row:
        return None
    return dict(row)


async def _load_spots_for_sync(pool: Pool, user_id: UUID, spot_ids: list[UUID] | None) -> list[dict[str, Any]]:
    if spot_ids:
        query = """
            SELECT
                id,
                ST_Y(location::geometry) AS latitude,
                ST_X(location::geometry) AS longitude
            FROM fishing_spots
            WHERE user_id = $1 AND id = ANY($2::uuid[])
            ORDER BY created_at DESC
        """
        rows = await pool.fetch(query, user_id, spot_ids)
    else:
        query = """
            SELECT
                id,
                ST_Y(location::geometry) AS latitude,
                ST_X(location::geometry) AS longitude
            FROM fishing_spots
            WHERE user_id = $1
            ORDER BY created_at DESC
        """
        rows = await pool.fetch(query, user_id)
    return [dict(row) for row in rows]


def _build_targets(
    *,
    spots: list[dict[str, Any]],
    fish_types: list[str],
    grid_size_deg: float,
) -> list[dict[str, Any]]:
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for spot in spots:
        lat = float(spot["latitude"])
        lon = float(spot["longitude"])
        location_hash = make_location_hash(lat, lon, grid_size_deg)
        for fish in fish_types:
            fish_clean = fish.strip()
            if not fish_clean:
                continue
            key = (location_hash, fish_clean.lower())
            if key not in unique:
                unique[key] = {
                    "latitude": lat,
                    "longitude": lon,
                    "fish_type": fish_clean,
                }
    return list(unique.values())


async def process_sync_job(
    *,
    job_id: UUID,
    settings: Settings,
    db_pool: Pool,
    http_client: httpx.AsyncClient,
) -> None:
    job_row = await _load_job_for_processing(db_pool, job_id)
    if not job_row:
        return

    await _set_job_running(db_pool, job_id)

    fish_types_raw = job_row.get("fish_types")
    if isinstance(fish_types_raw, str):
        fish_types = [str(item) for item in json.loads(fish_types_raw)]
    elif isinstance(fish_types_raw, list):
        fish_types = [str(item) for item in fish_types_raw]
    else:
        fish_types = ["Щука"]

    spot_ids_raw = job_row.get("spot_ids")
    if isinstance(spot_ids_raw, str):
        spot_ids = [UUID(item) for item in json.loads(spot_ids_raw)]
    elif isinstance(spot_ids_raw, list):
        spot_ids = [UUID(str(item)) for item in spot_ids_raw]
    else:
        spot_ids = []

    country_context = str(job_row.get("country_context") or "Казахстан (степная зона)")
    spots = await _load_spots_for_sync(db_pool, job_row["user_id"], spot_ids or None)
    targets = _build_targets(
        spots=spots,
        fish_types=fish_types,
        grid_size_deg=settings.location_grid_size_deg,
    )
    await _set_job_total(db_pool, job_id, len(targets))

    if not targets:
        await _finish_job(db_pool, job_id, SYNC_STATUS_COMPLETED, None)
        return

    semaphore = asyncio.Semaphore(settings.sync_target_parallelism)
    error_lock = asyncio.Lock()
    errors: list[str] = []

    async def run_target(target: dict[str, Any]) -> None:
        nonlocal errors
        request = ForecastRequest(
            latitude=target["latitude"],
            longitude=target["longitude"],
            fish_type=target["fish_type"],
            timezone=str(job_row["timezone"]),
            days=int(job_row["days"]),
            country_context=country_context,
            force_refresh=bool(job_row["force_refresh"]),
        )

        success = False
        err_msg: str | None = None
        try:
            async with semaphore:
                await analyze_forecast(
                    request=request,
                    settings=settings,
                    db_pool=db_pool,
                    http_client=http_client,
                )
            success = True
        except Exception as exc:  # noqa: BLE001 - keep job alive for partial completion
            err_msg = str(exc)
        finally:
            await _increment_job_progress(db_pool, job_id, success)
            if err_msg:
                async with error_lock:
                    if len(errors) < 5:
                        errors.append(err_msg[:220])

    await asyncio.gather(*(run_target(target) for target in targets))

    job_after = await _load_job_for_processing(db_pool, job_id)
    if not job_after:
        return

    failed = int(job_after["failed_targets"] or 0)
    success = int(job_after["success_targets"] or 0)
    if failed == 0:
        status = SYNC_STATUS_COMPLETED
    elif success == 0:
        status = SYNC_STATUS_FAILED
    else:
        status = SYNC_STATUS_PARTIAL

    error_summary = "; ".join(errors) if errors else None
    await _finish_job(db_pool, job_id, status, error_summary)


async def sync_worker(app: FastAPI, worker_index: int) -> None:
    queue: asyncio.Queue[SyncQueueItem | None] = app.state.sync_queue
    while True:
        item = await queue.get()
        try:
            if item is None:
                return

            await process_sync_job(
                job_id=item.job_id,
                settings=app.state.settings,
                db_pool=app.state.db_pool,
                http_client=app.state.http_client,
            )
        except Exception as exc:  # noqa: BLE001 - worker must not crash
            await _finish_job(
                app.state.db_pool,
                item.job_id,
                SYNC_STATUS_FAILED,
                f"Worker {worker_index} error: {exc}",
            )
        finally:
            queue.task_done()


def _row_to_job(row: Any) -> SyncJobResponse:
    fish_types_raw = row["fish_types"]
    if isinstance(fish_types_raw, str):
        fish_types = [str(item) for item in json.loads(fish_types_raw)]
    elif isinstance(fish_types_raw, list):
        fish_types = [str(item) for item in fish_types_raw]
    else:
        fish_types = []

    spot_ids_raw = row["spot_ids"]
    if isinstance(spot_ids_raw, str):
        spot_ids = [UUID(item) for item in json.loads(spot_ids_raw)]
    elif isinstance(spot_ids_raw, list):
        spot_ids = [UUID(str(item)) for item in spot_ids_raw]
    else:
        spot_ids = []

    return SyncJobResponse(
        id=row["id"],
        user_id=row["user_id"],
        status=row["status"],
        fish_types=fish_types,
        days=row["days"],
        timezone=row["timezone"],
        spot_ids=spot_ids,
        country_context=row["country_context"],
        force_refresh=row["force_refresh"],
        total_targets=row["total_targets"],
        processed_targets=row["processed_targets"],
        success_targets=row["success_targets"],
        failed_targets=row["failed_targets"],
        created_at=row["created_at"],
        started_at=row["started_at"],
        finished_at=row["finished_at"],
        error=row["error"],
    )
