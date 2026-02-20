from asyncpg import Pool

from app.schemas import UserCreate, UserResponse


async def create_or_get_user(pool: Pool, payload: UserCreate) -> UserResponse:
    query = """
        INSERT INTO users (email, subscription_level)
        VALUES ($1, $2)
        ON CONFLICT (email)
        DO UPDATE SET subscription_level = EXCLUDED.subscription_level
        RETURNING id, email, subscription_level, created_at
    """
    row = await pool.fetchrow(query, payload.email.lower(), payload.subscription_level)
    return UserResponse(**dict(row))


async def get_user_by_email(pool: Pool, email: str) -> UserResponse | None:
    query = """
        SELECT id, email, subscription_level, created_at
        FROM users
        WHERE email = $1
    """
    row = await pool.fetchrow(query, email.lower())
    if not row:
        return None
    return UserResponse(**dict(row))

