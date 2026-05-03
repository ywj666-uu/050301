from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CourseBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    major: Optional[str] = Field(None, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=6)
    semester: Optional[str] = Field(None, max_length=20)
    textbook_title: Optional[str] = Field(None, max_length=200)
    textbook_isbn: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=2000)


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    major: Optional[str] = Field(None, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=6)
    semester: Optional[str] = Field(None, max_length=20)
    textbook_title: Optional[str] = Field(None, max_length=200)
    textbook_isbn: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=2000)


class CourseResponse(CourseBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class UserCourseCreate(BaseModel):
    course_id: int = Field(..., gt=0)
    academic_year: Optional[str] = Field(None, max_length=20)
    semester: Optional[str] = Field(None, max_length=20)


class UserCourseResponse(BaseModel):
    id: int
    user_id: int
    course_id: int
    academic_year: Optional[str]
    semester: Optional[str]
    has_textbook: bool
    course_name: Optional[str] = None
    course_code: Optional[str] = None
    textbook_title: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CourseMatchResponse(CourseResponse):
    match_score: float
    recommended_books: List[dict] = []
