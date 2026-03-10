# Creates a Redis client and handles async Redis connections.

from redis.asyncio import Redis
from redis.exceptions import ConnectionError
from fastapi import HTTPException, status
from api.core.config import REDIS_HOST, REDIS_PORT, REDIS_DB


async def get_redis_client() -> Redis:
    try:
        client = Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            decode_responses=True
        )
        await client.ping()
        return client
    except ConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to connect to Redis."
        )
    


