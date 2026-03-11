# Handles system-level endpoints

from fastapi import APIRouter, Depends, status, HTTPException
from api.core.auth import get_current_user
from api.models.users import User
from api.schemas.users import UserOutSchema


router = APIRouter(prefix="/system", tags=["system"], dependencies=[Depends(get_current_user)])


@router.get("/", response_model = UserOutSchema, status_code=status.HTTP_200_OK)
async def system_status(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/admin", response_model= UserOutSchema, status_code=status.HTTP_200_OK)
async def get_admin_info(current_user: User = Depends(get_current_user)):
    if not current_user.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required")
    return current_user