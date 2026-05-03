from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ISBNCourseMappingBase(BaseModel):
    isbn: str = Field(..., min_length=10, max_length=20)
    book_title: Optional[str] = Field(None, max_length=200)
    course_id: int = Field(..., gt=0)
    mapping_confidence: float = Field(1.0, ge=0, le=1)


class ISBNCourseMappingCreate(ISBNCourseMappingBase):
    pass


class ISBNCourseMappingUpdate(BaseModel):
    book_title: Optional[str] = Field(None, max_length=200)
    course_id: Optional[int] = Field(None, gt=0)
    mapping_confidence: Optional[float] = Field(None, ge=0, le=1)
    is_manual: Optional[bool] = None


class ISBNCourseMappingResponse(BaseModel):
    id: int
    isbn: str
    book_title: Optional[str]
    course_id: int
    course_name: Optional[str] = None
    course_code: Optional[str] = None
    mapping_confidence: float
    is_manual: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CourseMappingResult(BaseModel):
    isbn: str
    book_title: Optional[str]
    matched_courses: List[dict] = []
    is_matched: bool
    match_confidence: float
    recommendations: List[str] = []


class ISBNBatchMappingRequest(BaseModel):
    isbns: List[str] = Field(..., min_length=1)


class ISBNBatchMappingResponse(BaseModel):
    total_count: int
    matched_count: int
    results: List[CourseMappingResult] = []
