from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.db.models import PushNotificationType


class PushNotificationBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    content: str = Field(..., min_length=1, max_length=500)
    notification_type: PushNotificationType
    related_type: Optional[str] = Field(None, max_length=50)
    related_id: Optional[int] = Field(None, gt=0)


class PushNotificationCreate(PushNotificationBase):
    user_id: int = Field(..., gt=0)


class PushNotificationBatchCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    content: str = Field(..., min_length=1, max_length=500)
    notification_type: PushNotificationType
    user_ids: List[int] = Field(..., min_length=1)
    related_type: Optional[str] = Field(None, max_length=50)
    related_id: Optional[int] = Field(None, gt=0)


class PushNotificationTargetedCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    content: str = Field(..., min_length=1, max_length=500)
    notification_type: PushNotificationType
    major: Optional[str] = Field(None, max_length=100)
    min_grade: Optional[int] = Field(None, ge=1, le=6)
    max_grade: Optional[int] = Field(None, ge=1, le=6)
    exclude_grades: Optional[List[int]] = Field(None)
    related_type: Optional[str] = Field(None, max_length=50)
    related_id: Optional[int] = Field(None, gt=0)


class PushNotificationResponse(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    title: str
    content: str
    notification_type: PushNotificationType
    related_type: Optional[str]
    related_id: Optional[int]
    is_read: bool
    read_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class PushNotificationStats(BaseModel):
    total_count: int
    unread_count: int
    read_count: int
    by_type: List[dict] = []


class PushNotificationResult(BaseModel):
    success: bool
    created_count: int
    failed_count: int
    target_users_count: int
    message: str
