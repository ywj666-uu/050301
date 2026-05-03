from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.db.models import BookListStatus, BookCondition


class BookListItemBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    isbn: Optional[str] = Field(None, max_length=20)
    author: Optional[str] = Field(None, max_length=100)
    publisher: Optional[str] = Field(None, max_length=100)
    edition: Optional[str] = Field(None, max_length=50)
    original_price: Optional[float] = Field(None, gt=0)
    current_price: Optional[float] = Field(None, gt=0)
    condition: BookCondition = BookCondition.GOOD
    book_id: Optional[int] = Field(None, gt=0)
    sort_order: int = Field(0, ge=0)


class BookListItemCreate(BookListItemBase):
    pass


class BookListItemUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    isbn: Optional[str] = Field(None, max_length=20)
    author: Optional[str] = Field(None, max_length=100)
    publisher: Optional[str] = Field(None, max_length=100)
    edition: Optional[str] = Field(None, max_length=50)
    original_price: Optional[float] = Field(None, gt=0)
    current_price: Optional[float] = Field(None, gt=0)
    condition: Optional[BookCondition] = None
    sort_order: Optional[int] = Field(None, ge=0)


class BookListItemResponse(BookListItemBase):
    id: int
    book_list_id: int
    is_reserved: bool
    reserved_by_id: Optional[int]
    reserved_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class BookListBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    major: Optional[str] = Field(None, max_length=100)
    target_grades: Optional[str] = Field(None, max_length=100)
    is_blind_box: bool = False
    blind_box_price: Optional[float] = Field(None, gt=0)
    min_books_count: int = Field(3, ge=1)
    max_books_count: int = Field(10, ge=1)
    is_graduate_season: bool = False
    expires_at: Optional[datetime] = None


class BookListCreate(BookListBase):
    items: List[BookListItemCreate] = Field(..., min_length=1)


class BookListUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    major: Optional[str] = Field(None, max_length=100)
    target_grades: Optional[str] = Field(None, max_length=100)
    is_blind_box: Optional[bool] = None
    blind_box_price: Optional[float] = Field(None, gt=0)
    min_books_count: Optional[int] = Field(None, ge=1)
    max_books_count: Optional[int] = Field(None, ge=1)
    expires_at: Optional[datetime] = None
    status: Optional[BookListStatus] = None


class BookListResponse(BookListBase):
    id: int
    owner_id: int
    owner_name: Optional[str] = None
    owner_major: Optional[str] = None
    owner_grade: Optional[int] = None
    status: BookListStatus
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    items: List[BookListItemResponse] = []
    total_original_price: float = 0.0
    total_current_price: float = 0.0
    books_count: int = 0

    class Config:
        from_attributes = True


class BookListPublishRequest(BaseModel):
    book_list_id: int = Field(..., gt=0)


class BlindBoxCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    major: Optional[str] = Field(None, max_length=100)
    target_grades: Optional[str] = Field(None, max_length=100)
    blind_box_price: float = Field(..., gt=0)
    min_books_count: int = Field(3, ge=1)
    max_books_count: int = Field(10, ge=1)
    items: List[BookListItemCreate] = Field(..., min_length=1)
    expires_at: Optional[datetime] = None


class BlindBoxPurchaseRequest(BaseModel):
    book_list_id: int = Field(..., gt=0)
    contact_phone: Optional[str] = Field(None, max_length=20)
    preferred_locker_id: Optional[int] = Field(None, gt=0)


class BlindBoxOrderResponse(BaseModel):
    id: int
    order_no: str
    buyer_id: int
    book_list_id: int
    book_list_title: Optional[str] = None
    total_price: float
    actual_books_count: Optional[int]
    status: str
    locker_id: Optional[int]
    locker_name: Optional[str] = None
    pickup_code: Optional[str]
    items: List[dict] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class GraduateSeasonRecommendRequest(BaseModel):
    major: Optional[str] = Field(None, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=6)
    limit: int = Field(10, ge=1, le=50)
