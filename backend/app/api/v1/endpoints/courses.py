from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, Course, UserCourse, Book
from app.schemas.course import (
    CourseCreate, CourseUpdate, CourseResponse,
    UserCourseCreate, UserCourseResponse, CourseMatchResponse
)
from app.services.matching_service import matching_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/courses", tags=["课程管理"])


@router.post("/", response_model=CourseResponse)
def create_course(
    course_create: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    existing_course = db.query(Course).filter(Course.code == course_create.code).first()
    
    if existing_course:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="课程代码已存在"
        )
    
    course = Course(
        code=course_create.code,
        name=course_create.name,
        major=course_create.major,
        grade=course_create.grade,
        semester=course_create.semester,
        textbook_title=course_create.textbook_title,
        textbook_isbn=course_create.textbook_isbn,
        description=course_create.description
    )
    
    db.add(course)
    db.commit()
    db.refresh(course)
    
    return course


@router.get("/", response_model=List[CourseResponse])
def list_courses(
    major: Optional[str] = None,
    grade: Optional[int] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
) -> Any:
    query = db.query(Course)
    
    if major:
        query = query.filter(Course.major == major)
    
    if grade:
        query = query.filter(Course.grade == grade)
    
    if keyword:
        query = query.filter(
            Course.name.ilike(f"%{keyword}%") |
            Course.code.ilike(f"%{keyword}%")
        )
    
    courses = query.order_by(Course.created_at.desc()).all()
    
    return courses


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(
    course_id: int,
    db: Session = Depends(get_db)
) -> Any:
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    return course


@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: int,
    course_update: CourseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    update_data = course_update.dict(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(course, key, value)
    
    db.commit()
    db.refresh(course)
    
    return course


@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    db.delete(course)
    db.commit()
    
    return {"message": "课程已删除"}


@router.post("/my-courses", response_model=UserCourseResponse)
def add_my_course(
    user_course_create: UserCourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    existing = db.query(UserCourse).filter(
        UserCourse.user_id == current_user.id,
        UserCourse.course_id == user_course_create.course_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已添加该课程"
        )
    
    user_course = UserCourse(
        user_id=current_user.id,
        course_id=user_course_create.course_id,
        academic_year=user_course_create.academic_year,
        semester=user_course_create.semester
    )
    
    db.add(user_course)
    db.commit()
    db.refresh(user_course)
    
    course = db.query(Course).filter(Course.id == user_course_create.course_id).first()
    
    return {
        "id": user_course.id,
        "user_id": user_course.user_id,
        "course_id": user_course.course_id,
        "academic_year": user_course.academic_year,
        "semester": user_course.semester,
        "has_textbook": user_course.has_textbook,
        "course_name": course.name if course else None,
        "course_code": course.code if course else None,
        "textbook_title": course.textbook_title if course else None,
        "created_at": user_course.created_at
    }


@router.get("/my-courses", response_model=List[UserCourseResponse])
def get_my_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    user_courses = db.query(UserCourse).filter(
        UserCourse.user_id == current_user.id
    ).all()
    
    result = []
    for uc in user_courses:
        course = db.query(Course).filter(Course.id == uc.course_id).first()
        result.append({
            "id": uc.id,
            "user_id": uc.user_id,
            "course_id": uc.course_id,
            "academic_year": uc.academic_year,
            "semester": uc.semester,
            "has_textbook": uc.has_textbook,
            "course_name": course.name if course else None,
            "course_code": course.code if course else None,
            "textbook_title": course.textbook_title if course else None,
            "created_at": uc.created_at
        })
    
    return result


@router.delete("/my-courses/{user_course_id}")
def remove_my_course(
    user_course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    user_course = db.query(UserCourse).filter(
        UserCourse.id == user_course_id,
        UserCourse.user_id == current_user.id
    ).first()
    
    if not user_course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程记录不存在"
        )
    
    db.delete(user_course)
    db.commit()
    
    return {"message": "已从我的课程中移除"}


@router.get("/{course_id}/match-books", response_model=List[dict])
def match_books_for_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    course = db.query(Course).filter(Course.id == course_id).first()
    
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    matched_books = matching_service.match_books_for_course(
        db=db,
        course=course,
        user=current_user
    )
    
    result = []
    for match in matched_books:
        book = match['book']
        owner = db.query(User).filter(User.id == book.owner_id).first()
        result.append({
            "book_id": book.id,
            "book_title": book.title,
            "book_author": book.author,
            "book_cover": book.cover_image,
            "original_price": book.original_price,
            "current_price": book.current_price,
            "condition": book.condition.value if book.condition else None,
            "owner_name": owner.name if owner else None,
            "owner_major": owner.major if owner else None,
            "match_score": match['match_score'],
            "match_reasons": match['match_reasons']
        })
    
    return result


@router.get("/my/required-books", response_model=List[dict])
def get_my_required_books(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    user_courses = db.query(UserCourse).filter(
        UserCourse.user_id == current_user.id,
        UserCourse.has_textbook == False
    ).all()
    
    result = []
    for uc in user_courses:
        course = db.query(Course).filter(Course.id == uc.course_id).first()
        
        if course and course.textbook_title:
            matched_books = matching_service.match_books_for_course(
                db=db,
                course=course,
                user=current_user,
                limit=5
            )
            
            books_info = []
            for match in matched_books:
                book = match['book']
                books_info.append({
                    "book_id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "cover_image": book.cover_image,
                    "price": book.current_price,
                    "condition": book.condition.value if book.condition else None,
                    "match_score": match['match_score']
                })
            
            result.append({
                "course_id": course.id,
                "course_name": course.name,
                "course_code": course.code,
                "required_textbook": course.textbook_title,
                "required_isbn": course.textbook_isbn,
                "available_books": books_info
            })
    
    return result
