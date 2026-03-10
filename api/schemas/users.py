# Defines Pydantic schemas for request validation and response serialization for users.

from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional


class UserSchema(BaseModel):
    name: str
    email: EmailStr
    password: str
    admin: Optional[bool] = False

    model_config = ConfigDict(from_attributes=True)


class UserOutSchema(BaseModel):
    id: str
    name: str
    email: str
    admin: bool

    model_config = ConfigDict(from_attributes=True)


class LoginSchema(BaseModel):
    email: EmailStr
    password: str

    model_config = ConfigDict(from_attributes=True)



class UpdateUserSchema(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    admin: Optional[bool] = None

    model_config = ConfigDict(from_attributes=True)