# Handles all user-related endpoints (register, login, update, delete, refresh tokens).


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from api.schemas.users import UserSchema, UserOutSchema, LoginSchema
from api.models.users import User
from api.db.session import get_session
from api.core.hashing import pwd_hasher
from sqlalchemy import select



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