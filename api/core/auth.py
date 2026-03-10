# Responsible for user authentication

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from api.models.users import User
from api.core.hashing import pwd_hasher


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