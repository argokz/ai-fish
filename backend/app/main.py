import asyncio
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api import router
from app.config import get_settings
from app.db import close_db, connect_db
from app.services.sync import sync_worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings

    timeout = httpx.Timeout(settings.http_timeout_seconds)
    limits = httpx.Limits(max_connections=120, max_keepalive_connections=40)
    app.state.http_client = httpx.AsyncClient(timeout=timeout, limits=limits)
    app.state.db_pool = await connect_db(settings)
    app.state.sync_queue = asyncio.Queue(maxsize=settings.sync_queue_size)
    app.state.sync_workers = [
        asyncio.create_task(sync_worker(app, worker_index=i))
        for i in range(settings.sync_workers)
    ]
    try:
        yield
    finally:
        for _ in app.state.sync_workers:
            await app.state.sync_queue.put(None)
        await asyncio.gather(*app.state.sync_workers, return_exceptions=True)
        await app.state.http_client.aclose()
        await close_db(app.state.db_pool)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan, debug=settings.app_debug)
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
