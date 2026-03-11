# Responsible for user authentication

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from api.models.users import User
from api.core.hashing import pwd_hasher

from fastapi import Request, Depends, HTTPException, status
from api.db.redis import Redis, get_redis_client
from jose import jwt, JWTError
from api.core.config import SECRET_KEY, ALGORITHM
from api.core.jwt import is_token_blacklisted
from api.db.session import get_session


async def authenticate_user(
        email:str,
        password: str,
        session: AsyncSession
):
    
    result = await session.execute(select(User).filter(User.email==email))
    user_db = result.scalars().first()

    if not user_db:
        return False
    
    if not pwd_hasher.verify(password, user_db.password):
        return False
    
    return user_db



async def get_current_user(
        request: Request, 
        session: AsyncSession = Depends(get_session),
        redis_client: Redis = Depends(get_redis_client)
):
    
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")
    

    token = auth_header.split(" ")[1]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

        jti = payload.get("jti")
        user_id = payload.get("sub")
        if not jti or not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
        
        if await is_token_blacklisted(jti, redis_client):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")
        
        
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalars().first()
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
        return user
    
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")