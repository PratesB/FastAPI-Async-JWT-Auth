from jose import jwt
import uuid
from datetime import datetime, timezone, timedelta
from api.core.config import ACCESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY, ALGORITHM, REFRESH_TOKEN_EXPIRE_DAYS
from api.db.redis import Redis


def create_access_token(user_id:int):

    jti = str(uuid.uuid4())
    expire_time = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": str(user_id),
        "exp": expire_time,
        "type": "access",
        "jti": jti
    }

    return jwt.encode(payload, SECRET_KEY, ALGORITHM)



async def create_refresh_token(user_id: int, redis_client: Redis):
    jti = str(uuid.uuid4())
    expire_time = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    payload = {
        "sub": str(user_id),
        "exp": expire_time,
        "type": "refresh",
        "jti": jti
    }

    refresh_jwt_token = jwt.encode(payload, SECRET_KEY, ALGORITHM)

    token_expires_in_seconds = REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    await redis_client.setex(f"refresh_token:{jti}", token_expires_in_seconds, user_id)
    return refresh_jwt_token



async def is_token_blacklisted(jti:str, redis_client: Redis) -> bool:
    key = f"blacklist:{jti}"
    is_blacklisted = await redis_client.exists(key)
    return bool(is_blacklisted)



async def revoke_access_tokens(user_id: int, redis_client: Redis):
    old_access_jtis = await redis_client.smembers(f"user_access_jtis:{user_id}")
    for jti in old_access_jtis:
        if isinstance(jti, bytes):
            jti = jti.decode("utf-8")
        await redis_client.setex(f"blacklist:{jti}", ACCESS_TOKEN_EXPIRE_MINUTES * 60, "revoked")
    await redis_client.delete(f"user_access_jtis:{user_id}")