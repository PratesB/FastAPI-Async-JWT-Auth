# Handles all user-related endpoints (register, login, update, delete, refresh tokens).

from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from sqlalchemy.ext.asyncio import AsyncSession
from api.schemas.users import UserSchema, UserOutSchema, LoginSchema, UpdateUserSchema
from api.models.users import User
from api.db.session import get_session
from api.core.hashing import pwd_hasher
from sqlalchemy import select
from api.db.redis import Redis, get_redis_client
from api.core.auth import authenticate_user, get_current_user
from api.core.jwt import create_access_token, create_refresh_token, revoke_access_tokens
from jose import jwt, JWTError
from api.core.config import SECRET_KEY, ALGORITHM, IS_PRODUCTION, REFRESH_TOKEN_EXPIRE_DAYS, ACCESS_TOKEN_EXPIRE_MINUTES
import time


router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserOutSchema, status_code=status.HTTP_201_CREATED)
async def register(
    user_schema: UserSchema, 
    session: AsyncSession = Depends(get_session)
):
    
    result = await session.execute(select(User).filter(User.email==user_schema.email))
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This email is already used.")
    

    hashed_password = pwd_hasher.hash(user_schema.password)
    new_user = User(user_schema.name, user_schema.email, hashed_password, user_schema.admin)
    session.add(new_user)
    await session.commit()
    return new_user



@router.post("/login", status_code=status.HTTP_200_OK, response_model=dict)
async def login(
    login_schema:LoginSchema,
    response: Response,
    session: AsyncSession = Depends(get_session),
    redis_client: Redis = Depends(get_redis_client)
):
    
    user = await authenticate_user(login_schema.email, login_schema.password, session)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User not registred or invalid credentials.")
    
    access_token = create_access_token(user.id)
    refresh_token = await create_refresh_token(user.id, redis_client)

    access_payload = jwt.decode(access_token, SECRET_KEY, algorithms=[ALGORITHM])
    access_jti = access_payload["jti"]
    token_expires_in = int(access_payload["exp"] - time.time())

    await redis_client.sadd(f"user_access_jtis:{user.id}", access_jti)
    await redis_client.expire(f"user_access_jtis:{user.id}", token_expires_in)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        secure=IS_PRODUCTION,
        httponly=True,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )

    return{
        "token_type": "Bearer",
        "access_token": access_token,
        "user": UserOutSchema.model_validate(user)
    }


@router.post("/refresh")
async def refresh_token(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="refresh_token"),
    redis_client: Redis = Depends(get_redis_client)
):
    
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token not provided")


    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
    
    token_type = payload.get("type")
    user_id = payload.get("sub")
    old_refresh_jti = payload.get("jti")

    if token_type != "refresh" or not user_id or not old_refresh_jti:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token payload")


    stored_refresh_token = await redis_client.get(f"refresh_token:{old_refresh_jti}")
    if not stored_refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or expired")


    await redis_client.delete(f"refresh_token:{old_refresh_jti}")
    await revoke_access_tokens(user_id, redis_client)
    
    
    new_access_token = create_access_token(user_id)
    new_refresh_token = await create_refresh_token(user_id, redis_client)

    
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=IS_PRODUCTION,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )

   
    new_payload = jwt.decode(new_access_token, SECRET_KEY, algorithms=[ALGORITHM])
    new_access_jti = new_payload["jti"]

    await redis_client.sadd(f"user_access_jtis:{user_id}", new_access_jti)
    await redis_client.expire(f"user_access_jtis:{user_id}", ACCESS_TOKEN_EXPIRE_MINUTES * 60)

    return {
        "token_type": "Bearer",
        "access_token": new_access_token        
    }
    


@router.put("/", response_model=UserOutSchema, status_code=status.HTTP_200_OK)
async def update_user(
    response: Response,
    update_data: UpdateUserSchema, 
    session: AsyncSession = Depends(get_session), 
    current_user: User = Depends(get_current_user),
    refresh_token: str = Cookie(None),
    redis_client: Redis = Depends(get_redis_client)
):

  
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Refresh token not found in cookie")
    
    
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        old_refresh_jti = payload["jti"]
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
    
    
    update_dict = update_data.model_dump(exclude_unset=True)

  
    if "password" in update_dict:
        update_dict["password"] = pwd_hasher.hash(update_dict["password"])


    if "email" in update_dict and update_dict["email"] != current_user.email:
        result = await session.execute(select(User).where(User.email == update_dict["email"]))
        existing_user = result.scalars().first()
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This email is already in use.")


    for key, value in update_dict.items():
        setattr(current_user, key, value)
    
    try:
        await session.commit()
        await session.refresh(current_user)
    except Exception as e:
        await session.rollback()
        if "unique constraint" in str(e).lower() and "email" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This email is already in use.")
        raise


    user_id = current_user.id

    await revoke_access_tokens(user_id, redis_client)
    await redis_client.delete(f"refresh_token:{old_refresh_jti}")

   
    new_access_token = create_access_token(user_id)
    new_refresh_token = await create_refresh_token(user_id, redis_client)

   
    new_payload = jwt.decode(new_access_token, SECRET_KEY, algorithms=[ALGORITHM])
    new_jti = new_payload["jti"]
    await redis_client.sadd(f"user_access_jtis:{user_id}", new_jti)
    await redis_client.expire(f"user_access_jtis:{user_id}", ACCESS_TOKEN_EXPIRE_MINUTES * 60)


    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        secure=IS_PRODUCTION,  
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )

    return current_user



@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    current_user: User = Depends(get_current_user),
    refresh_token: str | None = Cookie(default=None),
    redis_client: Redis = Depends(get_redis_client)
):
    
    await revoke_access_tokens(current_user.id, redis_client)

    if refresh_token:
        try:
            payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
            refresh_jti = payload.get("jti")

            if refresh_jti:
                await redis_client.delete(f"refresh_token:{refresh_jti}")

        except JWTError:
            pass

    response.delete_cookie("refresh_token")

    return Response(status_code=status.HTTP_204_NO_CONTENT)
            


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    response: Response,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
    refresh_token: str | None = Cookie(default=None),
    redis_client: Redis = Depends(get_redis_client)
):


    await session.delete(current_user)
    await session.commit()


    await revoke_access_tokens(current_user.id, redis_client)


    if refresh_token:
        try:
            payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
            refresh_jti = payload.get("jti")

            if refresh_jti:
                await redis_client.delete(f"refresh_token:{refresh_jti}")

        except JWTError:
            pass


    response.delete_cookie("refresh_token")

    return Response(status_code=status.HTTP_204_NO_CONTENT)

    