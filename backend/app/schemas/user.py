from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    major: Optional[str] = Field(None, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=6)
    avatar: Optional[str] = Field(None, max_length=500)


class UserCreate(UserBase):
    openid: str = Field(..., min_length=1, max_length=100)
    student_id: Optional[str] = Field(None, max_length=20)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    major: Optional[str] = Field(None, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=6)
    avatar: Optional[str] = Field(None, max_length=500)
    student_id: Optional[str] = Field(None, max_length=20)


class UserResponse(UserBase):
    id: int
    openid: str
    student_id: Optional[str]
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    code: str = Field(..., description="微信登录code")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
