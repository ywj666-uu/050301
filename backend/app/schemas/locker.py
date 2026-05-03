from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class LockerBase(BaseModel):
    locker_no: str = Field(..., min_length=1, max_length=50)
    location: str = Field(..., min_length=1, max_length=200)
    building: Optional[str] = Field(None, max_length=100)
    total_boxes: int = Field(50, gt=0)
    available_boxes: int = Field(50, ge=0)


class LockerCreate(LockerBase):
    pass


class LockerUpdate(BaseModel):
    location: Optional[str] = Field(None, min_length=1, max_length=200)
    building: Optional[str] = Field(None, max_length=100)
    total_boxes: Optional[int] = Field(None, gt=0)
    available_boxes: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class LockerResponse(LockerBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class LockerOperationResponse(BaseModel):
    success: bool
    message: str
    operation_type: str
    box_number: Optional[str] = None
    verification_code: Optional[str] = None
    expires_at: Optional[datetime] = None


class LockerStatusResponse(BaseModel):
    locker_id: int
    locker_no: str
    location: str
    total_boxes: int
    available_boxes: int
    status: str
