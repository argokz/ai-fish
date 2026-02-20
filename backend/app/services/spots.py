from uuid import UUID

from asyncpg import Pool

from app.schemas import FishingSpotCreate, FishingSpotResponse


async def create_spot(pool: Pool, payload: FishingSpotCreate) -> FishingSpotResponse:
    query = """
        INSERT INTO fishing_spots (
            user_id,
            name,
            location,
            description,
            category,
            is_private
        )
        VALUES (
            $1,
            $2,
            ST_SetSRID(ST_MakePoint($3, $4), 4326)::geography,
            $5,
            $6,
            $7
        )
        RETURNING
            id,
            user_id,
            name,
            ST_Y(location::geometry) AS latitude,
            ST_X(location::geometry) AS longitude,
            description,
            category,
            is_private,
            created_at
    """
    row = await pool.fetchrow(
        query,
        payload.user_id,
        payload.name,
        payload.longitude,
        payload.latitude,
        payload.description,
        payload.category.value,
        payload.is_private,
    )
    return FishingSpotResponse(**dict(row))


async def list_spots(pool: Pool, user_id: UUID) -> list[FishingSpotResponse]:
    query = """
        SELECT
            id,
            user_id,
            name,
            ST_Y(location::geometry) AS latitude,
            ST_X(location::geometry) AS longitude,
            description,
            category,
            is_private,
            created_at
        FROM fishing_spots
        WHERE user_id = $1
        ORDER BY created_at DESC
    """
    rows = await pool.fetch(query, user_id)
    return [FishingSpotResponse(**dict(row)) for row in rows]


async def delete_spot(pool: Pool, spot_id: UUID, user_id: UUID) -> bool:
    query = """
        DELETE FROM fishing_spots
        WHERE id = $1 AND user_id = $2
    """
    status = await pool.execute(query, spot_id, user_id)
    return status.endswith("1")

