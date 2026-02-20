CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE,
    subscription_level VARCHAR(16) NOT NULL DEFAULT 'Free',
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fishing_spots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    location GEOGRAPHY(Point, 4326) NOT NULL,
    description TEXT,
    category VARCHAR(32),
    is_private BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_fishing_spots_user_id
    ON fishing_spots (user_id);

CREATE INDEX IF NOT EXISTS idx_fishing_spots_location
    ON fishing_spots USING GIST (location);

CREATE TABLE IF NOT EXISTS forecast_cache (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_hash VARCHAR(64) NOT NULL,
    target_fish VARCHAR(64) NOT NULL,
    forecast_date DATE NOT NULL,
    time_slot VARCHAR(16) NOT NULL,
    bite_score INT NOT NULL CHECK (bite_score BETWEEN 0 AND 10),
    ai_explanation TEXT NOT NULL,
    best_hours JSONB NOT NULL DEFAULT '[]'::jsonb,
    provider VARCHAR(32) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMP NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_forecast_cache_target
    ON forecast_cache (location_hash, target_fish, forecast_date, time_slot);

CREATE INDEX IF NOT EXISTS idx_forecast_cache_lookup
    ON forecast_cache (location_hash, target_fish, forecast_date, expires_at);

CREATE TABLE IF NOT EXISTS sync_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(16) NOT NULL,
    fish_types JSONB NOT NULL DEFAULT '[]'::jsonb,
    days INT NOT NULL CHECK (days BETWEEN 1 AND 3),
    timezone VARCHAR(64) NOT NULL DEFAULT 'auto',
    spot_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    country_context TEXT NOT NULL DEFAULT 'Казахстан (степная зона)',
    force_refresh BOOLEAN NOT NULL DEFAULT FALSE,
    total_targets INT NOT NULL DEFAULT 0,
    processed_targets INT NOT NULL DEFAULT 0,
    success_targets INT NOT NULL DEFAULT 0,
    failed_targets INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    error TEXT
);

ALTER TABLE sync_jobs
    ADD COLUMN IF NOT EXISTS spot_ids JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE sync_jobs
    ADD COLUMN IF NOT EXISTS country_context TEXT NOT NULL DEFAULT 'Казахстан (степная зона)';

CREATE INDEX IF NOT EXISTS idx_sync_jobs_user_created
    ON sync_jobs (user_id, created_at DESC);
