from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, Course, ISBNCourseMapping
from app.schemas.course_mapping import (
    ISBNCourseMappingCreate, ISBNCourseMappingUpdate, ISBNCourseMappingResponse,
    CourseMappingResult, ISBNBatchMappingRequest, ISBNBatchMappingResponse
)
from app.services.course_mapping_service import course_mapping_service
from app.api.deps import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/course-mappings", tags=["课程图谱"])


@router.post("/", response_model=ISBNCourseMappingResponse)
def create_mapping(
    mapping_create: ISBNCourseMappingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        mapping = course_mapping_service.create_mapping(
            db=db,
            isbn=mapping_create.isbn,
            course_id=mapping_create.course_id,
            book_title=mapping_create.book_title,
            mapping_confidence=mapping_create.mapping_confidence,
            is_manual=True
        )
        
        course = db.query(Course).filter(Course.id == mapping.course_id).first()
        
        return {
            'id': mapping.id,
            'isbn': mapping.isbn,
            'book_title': mapping.book_title,
            'course_id': mapping.course_id,
            'course_name': course.name if course else None,
            'course_code': course.code if course else None,
            'mapping_confidence': mapping.mapping_confidence,
            'is_manual': mapping.is_manual,
            'created_at': mapping.created_at,
            'updated_at': mapping.updated_at
        }
    except Exception as e:
        logger.error(f'创建映射失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/isbn/{isbn}", response_model=CourseMappingResult)
def map_isbn(
    isbn: str,
    book_title: Optional[str] = None,
    author: Optional[str] = None,
    publisher: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        mappings = course_mapping_service.map_isbn_to_course(
            db=db,
            isbn=isbn,
            book_title=book_title,
            author=author,
            publisher=publisher
        )
        
        is_matched = len(mappings) > 0
        match_score = mappings[0]['match_score'] if mappings else 0.0
        
        matched_courses = []
        for m in mappings:
            course = m['course']
            matched_courses.append({
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course.code,
                'major': course.major,
                'grade': course.grade,
                'semester': course.semester,
                'textbook_title': course.textbook_title,
                'textbook_isbn': course.textbook_isbn,
                'match_score': m['match_score'],
                'match_reasons': m['match_reasons'],
                'is_direct_match': m['is_direct_match']
            })
        
        recommendations = []
        if not is_matched:
            recommendations = [
                '请确认ISBN是否正确',
                '您可以手动选择对应的课程',
                '联系管理员添加该ISBN到课程图谱'
            ]
        
        return {
            'isbn': isbn,
            'book_title': book_title,
            'is_matched': is_matched,
            'match_confidence': match_score,
            'matched_courses': matched_courses,
            'recommendations': recommendations
        }
    except Exception as e:
        logger.error(f'ISBN映射失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/batch", response_model=ISBNBatchMappingResponse)
def batch_map_isbns(
    request: ISBNBatchMappingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        result = course_mapping_service.batch_map_isbns(
            db=db,
            isbns=request.isbns,
            auto_create=False
        )
        
        return result
    except Exception as e:
        logger.error(f'批量映射失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/course/{course_id}/books")
def get_books_for_course(
    course_id: int,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        matched_books = course_mapping_service.find_books_for_course(
            db=db,
            course_id=course_id,
            user=current_user,
            limit=limit
        )
        
        result = []
        for match in matched_books:
            book = match['book']
            owner = db.query(User).filter(User.id == book.owner_id).first()
            
            result.append({
                'book_id': book.id,
                'book_title': book.title,
                'book_author': book.author,
                'book_cover': book.cover_image,
                'isbn': book.isbn,
                'original_price': book.original_price,
                'current_price': book.current_price,
                'condition': book.condition.value if book.condition else None,
                'owner_name': owner.name if owner else None,
                'owner_major': owner.major if owner else None,
                'owner_grade': owner.grade if owner else None,
                'match_score': match['match_score'],
                'match_reasons': match['match_reasons'],
                'match_type': match['match_type']
            })
        
        return result
    except Exception as e:
        logger.error(f'获取课程书籍失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/book/{book_id}/courses")
def get_courses_for_book(
    book_id: int,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        from app.db.models import Book
        
        book = db.query(Book).filter(Book.id == book_id).first()
        
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="书籍不存在"
            )
        
        courses = course_mapping_service.find_courses_for_book(
            db=db,
            book=book,
            limit=limit
        )
        
        return courses
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取书籍对应课程失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/my-course-books")
def get_my_course_books(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        from app.db.models import UserCourse, Course
        
        user_courses = db.query(UserCourse).filter(
            UserCourse.user_id == current_user.id,
            UserCourse.has_textbook == False
        ).all()
        
        result = []
        for uc in user_courses:
            course = db.query(Course).filter(Course.id == uc.course_id).first()
            
            if not course:
                continue
            
            matched_books = course_mapping_service.find_books_for_course(
                db=db,
                course_id=course.id,
                user=current_user,
                limit=5
            )
            
            books_info = []
            for match in matched_books:
                book = match['book']
                owner = db.query(User).filter(User.id == book.owner_id).first()
                
                books_info.append({
                    'book_id': book.id,
                    'title': book.title,
                    'author': book.author,
                    'cover_image': book.cover_image,
                    'original_price': book.original_price,
                    'current_price': book.current_price,
                    'condition': book.condition.value if book.condition else None,
                    'owner_name': owner.name if owner else None,
                    'match_score': match['match_score'],
                    'match_reasons': match['match_reasons']
                })
            
            result.append({
                'user_course_id': uc.id,
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course.code,
                'major': course.major,
                'grade': course.grade,
                'required_textbook': course.textbook_title,
                'required_isbn': course.textbook_isbn,
                'available_books': books_info,
                'books_count': len(books_info)
            })
        
        return result
    except Exception as e:
        logger.error(f'获取我的课程书籍失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
