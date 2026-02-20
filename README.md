# AI Fishing Assistant

FastAPI backend for fishing bite forecast with weather analysis, AI-ready architecture, and offline-friendly caching.

## What is implemented

- FastAPI backend (`/backend`) running on port `8010`.
- PostgreSQL + PostGIS schema for users, fishing spots and forecast cache.
- Weather ingestion from **Open-Meteo** (free API).
- Smart bite forecast endpoint with:
  - location hash bucketing (~5 km),
  - 3 time slots per day (morning/day/evening),
  - cache-first strategy in PostgreSQL,
  - fallback rules analyzer (fully free),
  - optional Gemini/OpenAI analyzers (if keys are configured).
- Background Sync Service for offline prep:
  - enqueue preload job for user's saved spots,
  - deduplicate targets by location hash + fish type,
  - process in workers with queue and progress counters.
- Performance defaults for weak internet and high load:
  - shared async HTTP client with keep-alive pool,
  - retries + short timeouts,
  - gzip responses,
  - bounded parallel analysis.

## Stack

- Backend: Python + FastAPI + asyncpg
- DB: PostgreSQL + PostGIS
- Weather API: Open-Meteo (free)
- AI:
  - default: rules engine (free, no API key),
  - optional: Gemini (`ANALYSIS_PROVIDER=gemini`) or OpenAI (`ANALYSIS_PROVIDER=openai`).

## Quick start (Docker)

```bash
docker compose up --build
```

Services:

- API: `http://localhost:8010`
- PostgreSQL/PostGIS: `localhost:5440`  
  user: `postgres`  
  password: `Danil228`  
  db: `fish_ai`

## Frontend (Flutter)

```bash
cd frontend
flutter pub get
flutter run --dart-define=API_BASE_URL=http://localhost:8010
```

Android emulator:

```bash
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8010
```

## Quick start (local Python)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload
```

> Ensure PostgreSQL is available at `localhost:5440` with the credentials above.

## API

### Health

```bash
curl http://localhost:8010/health
```

### Bite forecast

```bash
curl -X POST http://localhost:8010/v1/forecast/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 51.1694,
    "longitude": 71.4491,
    "fish_type": "Щука",
    "timezone": "Asia/Almaty",
    "days": 3
  }'
```

Response includes score `0..10`, color (`green/yellow/red`), summary and best hours for each slot.

### Fishing spots (PostGIS)

Create user (required before creating spots):

```bash
curl -X POST http://localhost:8010/v1/users \
  -H "Content-Type: application/json" \
  -d '{
    "email": "angler@example.com",
    "subscription_level": "Pro"
  }'
```

Create spot:

```bash
curl -X POST http://localhost:8010/v1/spots \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "11111111-1111-1111-1111-111111111111",
    "name": "Коряжник у берега",
    "latitude": 51.17,
    "longitude": 71.45,
    "description": "Работает вечером",
    "category": "Коряжник",
    "is_private": true
  }'
```

List spots:

```bash
curl "http://localhost:8010/v1/spots?user_id=11111111-1111-1111-1111-111111111111"
```

Delete spot:

```bash
curl -X DELETE \
  "http://localhost:8010/v1/spots/{spot_id}?user_id=11111111-1111-1111-1111-111111111111"
```

### Offline preload sync (background)

Start preload job:

```bash
curl -X POST http://localhost:8010/v1/sync/preload \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "11111111-1111-1111-1111-111111111111",
    "fish_types": ["Щука", "Судак"],
    "days": 3,
    "timezone": "Asia/Almaty",
    "force_refresh": false
  }'
```

Get one job status:

```bash
curl "http://localhost:8010/v1/sync/jobs/{job_id}"
```

List jobs for user:

```bash
curl "http://localhost:8010/v1/sync/jobs?user_id=11111111-1111-1111-1111-111111111111&limit=20"
```

Status flow: `queued -> running -> completed|partial|failed`.

## Project layout

```text
backend/
  app/
    api.py
    config.py
    db.py
    main.py
    models.py
    schemas.py
    services/
      analyzer.py
      cache.py
      forecast.py
      sync.py
      users.py
      weather.py
      spots.py
  sql/init.sql
docker-compose.yml
```

## Notes for Flutter offline mode

- Before trip, request 3-day forecast for all saved points and store responses in local DB (`sqflite`/`hive`).
- Use map tile preloading for selected bounding boxes.
- Read-only offline mode should prefer local forecast cache and show last sync timestamp.
- Sync deltas only (new/updated points) to reduce traffic on weak networks.
