import asyncio
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from app.schemas import (
    FishingSpotCreate,
    FishingSpotResponse,
    ForecastRequest,
    ForecastResponse,
    HealthResponse,
    SyncJobResponse,
    SyncPreloadRequest,
    UserCreate,
    UserResponse,
)
from app.services.forecast import analyze_forecast
from app.services.spots import create_spot, delete_spot, list_spots
from app.services.sync import SyncQueueItem, create_sync_job, get_sync_job, list_sync_jobs
from app.services.users import create_or_get_user, get_user_by_email
from app.services.weather import WeatherServiceError

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    db_status = "ok"
    try:
        async with request.app.state.db_pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
    except Exception:  # noqa: BLE001 - health endpoint should not leak internals
        db_status = "error"
    return HealthResponse(status="ok", db=db_status)


@router.post("/v1/forecast/analyze", response_model=ForecastResponse)
async def forecast_analyze(request_data: ForecastRequest, request: Request) -> ForecastResponse:
    try:
        return await analyze_forecast(
            request=request_data,
            settings=request.app.state.settings,
            db_pool=request.app.state.db_pool,
            http_client=request.app.state.http_client,
        )
    except WeatherServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - generic fallback for API consistency
        raise HTTPException(status_code=500, detail=f"Forecast failed: {exc}") from exc


@router.post("/v1/users", response_model=UserResponse)
async def create_user(payload: UserCreate, request: Request) -> UserResponse:
    try:
        return await create_or_get_user(request.app.state.db_pool, payload)
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"Create user failed: {exc}") from exc


@router.get("/v1/users/by-email", response_model=UserResponse)
async def get_user(email: str, request: Request) -> UserResponse:
    try:
        user = await get_user_by_email(request.app.state.db_pool, email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"Get user failed: {exc}") from exc


@router.post("/v1/spots", response_model=FishingSpotResponse)
async def create_fishing_spot(payload: FishingSpotCreate, request: Request) -> FishingSpotResponse:
    try:
        return await create_spot(request.app.state.db_pool, payload)
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"Create spot failed: {exc}") from exc


@router.get("/v1/spots", response_model=list[FishingSpotResponse])
async def get_fishing_spots(user_id: UUID, request: Request) -> list[FishingSpotResponse]:
    try:
        return await list_spots(request.app.state.db_pool, user_id)
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"List spots failed: {exc}") from exc


@router.delete("/v1/spots/{spot_id}")
async def remove_fishing_spot(spot_id: UUID, user_id: UUID, request: Request) -> dict[str, bool]:
    try:
        deleted = await delete_spot(request.app.state.db_pool, spot_id, user_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Spot not found")
        return {"deleted": True}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"Delete spot failed: {exc}") from exc


@router.post("/v1/sync/preload", response_model=SyncJobResponse, status_code=202)
async def start_preload_sync(payload: SyncPreloadRequest, request: Request) -> SyncJobResponse:
    try:
        job = await create_sync_job(request.app.state.db_pool, payload)
        request.app.state.sync_queue.put_nowait(SyncQueueItem(job_id=job.id))
        return job
    except asyncio.QueueFull as exc:
        raise HTTPException(status_code=503, detail="Sync queue is full, retry later") from exc
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"Start sync failed: {exc}") from exc


@router.get("/v1/sync/jobs/{job_id}", response_model=SyncJobResponse)
async def get_preload_sync_job(job_id: UUID, request: Request) -> SyncJobResponse:
    try:
        job = await get_sync_job(request.app.state.db_pool, job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Sync job not found")
        return job
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"Get sync job failed: {exc}") from exc


@router.get("/v1/sync/jobs", response_model=list[SyncJobResponse])
async def list_preload_sync_jobs(user_id: UUID, request: Request, limit: int = 20) -> list[SyncJobResponse]:
    try:
        safe_limit = max(1, min(limit, 100))
        return await list_sync_jobs(request.app.state.db_pool, user_id, safe_limit)
    except Exception as exc:  # noqa: BLE001 - consistent API error contract
        raise HTTPException(status_code=500, detail=f"List sync jobs failed: {exc}") from exc
