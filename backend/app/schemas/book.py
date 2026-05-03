from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.db.models import BookCondition


class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    isbn: Optional[str] = Field(None, max_length=20)
    edition: Optional[str] = Field(None, max_length=50)
    author: Optional[str] = Field(None, max_length=100)
    publisher: Optional[str] = Field(None, max_length=100)
    publish_date: Optional[str] = Field(None, max_length=20)
    original_price: Optional[float] = Field(None, gt=0)
    condition: BookCondition = BookCondition.GOOD
    description: Optional[str] = Field(None, max_length=2000)
    images: Optional[List[str]] = Field(None)
    cover_image: Optional[str] = Field(None, max_length=500)


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    isbn: Optional[str] = Field(None, max_length=20)
    edition: Optional[str] = Field(None, max_length=50)
    author: Optional[str] = Field(None, max_length=100)
    publisher: Optional[str] = Field(None, max_length=100)
    publish_date: Optional[str] = Field(None, max_length=20)
    original_price: Optional[float] = Field(None, gt=0)
    current_price: Optional[float] = Field(None, gt=0)
    condition: Optional[BookCondition] = None
    description: Optional[str] = Field(None, max_length=2000)
    images: Optional[List[str]] = Field(None)
    cover_image: Optional[str] = Field(None, max_length=500)
    is_available: Optional[bool] = None


class BookResponse(BookBase):
    id: int
    owner_id: int
    current_price: Optional[float]
    is_available: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BookMatchResponse(BookResponse):
    match_score: float
    match_reason: str


class OCRBookInfo(BaseModel):
    title: Optional[str] = None
    isbn: Optional[str] = None
    edition: Optional[str] = None
    author: Optional[str] = None
    publisher: Optional[str] = None
    confidence: float = 0.0
