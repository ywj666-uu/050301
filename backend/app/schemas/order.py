from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.db.models import OrderStatus


class OrderBase(BaseModel):
    book_id: int = Field(..., gt=0)


class OrderCreate(OrderBase):
    pass


class OrderResponse(BaseModel):
    id: int
    order_no: str
    buyer_id: int
    seller_id: int
    book_id: int
    price: float
    status: OrderStatus
    locker_id: Optional[int]
    pickup_code: Optional[str]
    seller_dropoff_code: Optional[str]
    seller_dropped_at: Optional[datetime]
    buyer_picked_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderDetailResponse(OrderResponse):
    book_title: Optional[str] = None
    book_cover: Optional[str] = None
    buyer_name: Optional[str] = None
    seller_name: Optional[str] = None
    locker_location: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class LockerAssignRequest(BaseModel):
    locker_id: int = Field(..., gt=0)
