from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.db.models import DriftLockerType


class DriftLockerBase(BaseModel):
    locker_no: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    locker_type: DriftLockerType
    building: Optional[str] = Field(None, max_length=100)
    floor: Optional[int] = Field(None, ge=1)
    location_detail: Optional[str] = Field(None, max_length=200)
    total_boxes: int = Field(50, gt=0)
    available_boxes: int = Field(50, ge=0)
    business_hours: Optional[str] = Field(None, max_length=200)
    contact_phone: Optional[str] = Field(None, max_length=20)


class DriftLockerCreate(DriftLockerBase):
    pass


class DriftLockerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    locker_type: Optional[DriftLockerType] = None
    building: Optional[str] = Field(None, max_length=100)
    floor: Optional[int] = Field(None, ge=1)
    location_detail: Optional[str] = Field(None, max_length=200)
    total_boxes: Optional[int] = Field(None, gt=0)
    available_boxes: Optional[int] = Field(None, ge=0)
    business_hours: Optional[str] = Field(None, max_length=200)
    contact_phone: Optional[str] = Field(None, max_length=20)
    is_active: Optional[bool] = None


class DriftLockerResponse(DriftLockerBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DeliveryClusterBase(BaseModel):
    cluster_name: str = Field(..., min_length=1, max_length=100)
    cluster_type: DriftLockerType
    building: Optional[str] = Field(None, max_length=100)
    preferred_locker_id: Optional[int] = Field(None, gt=0)
    radius_meters: int = Field(500, ge=100)


class DeliveryClusterCreate(DeliveryClusterBase):
    pass


class DeliveryClusterUpdate(BaseModel):
    cluster_name: Optional[str] = Field(None, min_length=1, max_length=100)
    cluster_type: Optional[DriftLockerType] = None
    building: Optional[str] = Field(None, max_length=100)
    preferred_locker_id: Optional[int] = Field(None, gt=0)
    radius_meters: Optional[int] = Field(None, ge=100)
    is_active: Optional[bool] = None


class DeliveryClusterResponse(DeliveryClusterBase):
    id: int
    preferred_locker_name: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserDeliveryPreferenceBase(BaseModel):
    cluster_id: Optional[int] = Field(None, gt=0)
    preferred_locker_id: Optional[int] = Field(None, gt=0)
    preferred_building: Optional[str] = Field(None, max_length=100)
    preferred_floor: Optional[int] = Field(None, ge=1)
    contact_phone: Optional[str] = Field(None, max_length=20)


class UserDeliveryPreferenceCreate(UserDeliveryPreferenceBase):
    pass


class UserDeliveryPreferenceUpdate(BaseModel):
    cluster_id: Optional[int] = Field(None, gt=0)
    preferred_locker_id: Optional[int] = Field(None, gt=0)
    preferred_building: Optional[str] = Field(None, max_length=100)
    preferred_floor: Optional[int] = Field(None, ge=1)
    contact_phone: Optional[str] = Field(None, max_length=20)
    is_available_for_delivery: Optional[bool] = None


class UserDeliveryPreferenceResponse(UserDeliveryPreferenceBase):
    id: int
    user_id: int
    is_available_for_delivery: bool
    cluster_name: Optional[str] = None
    preferred_locker_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DeliveryClusterResult(BaseModel):
    cluster_id: int
    cluster_name: str
    cluster_type: str
    building: Optional[str]
    preferred_locker_id: Optional[int]
    preferred_locker_name: Optional[str]
    users_count: int
    orders_count: int


class LockerAssignmentResult(BaseModel):
    success: bool
    locker_id: Optional[int]
    locker_name: Optional[str]
    locker_no: Optional[str]
    box_number: Optional[str]
    verification_code: Optional[str]
    message: str
