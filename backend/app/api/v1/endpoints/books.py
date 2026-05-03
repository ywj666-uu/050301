from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
import json
from app.db.session import get_db
from app.db.models import User, Book, Course
from app.schemas.book import BookCreate, BookUpdate, BookResponse, BookMatchResponse
from app.services.ocr_service import ocr_service
from app.services.pricing_service import pricing_service
from app.services.matching_service import matching_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/books", tags=["书籍管理"])


@router.post("/", response_model=BookResponse)
def create_book(
    book_data: str = Form(...),
    images: Optional[List[UploadFile]] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    book_dict = json.loads(book_data)
    book_create = BookCreate(**book_dict)
    
    calculated_price = None
    if book_create.original_price and book_create.condition:
        calculated_price = pricing_service.calculate_price(
            original_price=book_create.original_price,
            condition=book_create.condition
        )
    
    book = Book(
        owner_id=current_user.id,
        title=book_create.title,
        isbn=book_create.isbn,
        edition=book_create.edition,
        author=book_create.author,
        publisher=book_create.publisher,
        publish_date=book_create.publish_date,
        original_price=book_create.original_price,
        current_price=calculated_price,
        condition=book_create.condition,
        description=book_create.description,
        cover_image=book_create.cover_image
    )
    
    if book_create.images:
        book.images = ",".join(book_create.images)
    
    db.add(book)
    db.commit()
    db.refresh(book)
    
    return book


@router.get("/", response_model=List[BookResponse])
def list_books(
    skip: int = 0,
    limit: int = 20,
    is_available: Optional[bool] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
) -> Any:
    query = db.query(Book)
    
    if is_available is not None:
        query = query.filter(Book.is_available == is_available)
    
    if keyword:
        query = query.filter(
            Book.title.ilike(f"%{keyword}%") |
            Book.author.ilike(f"%{keyword}%") |
            Book.isbn.ilike(f"%{keyword}%")
        )
    
    books = query.order_by(Book.created_at.desc()).offset(skip).limit(limit).all()
    
    return books


@router.get("/my", response_model=List[BookResponse])
def get_my_books(
    is_available: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    query = db.query(Book).filter(Book.owner_id == current_user.id)
    
    if is_available is not None:
        query = query.filter(Book.is_available == is_available)
    
    books = query.order_by(Book.created_at.desc()).all()
    
    return books


@router.get("/{book_id}", response_model=BookResponse)
def get_book(
    book_id: int,
    db: Session = Depends(get_db)
) -> Any:
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书籍不存在"
        )
    
    return book


@router.put("/{book_id}", response_model=BookResponse)
def update_book(
    book_id: int,
    book_update: BookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书籍不存在"
        )
    
    if book.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限修改此书籍"
        )
    
    update_data = book_update.dict(exclude_unset=True)
    
    if 'images' in update_data and update_data['images']:
        update_data['images'] = ",".join(update_data['images'])
    
    for key, value in update_data.items():
        setattr(book, key, value)
    
    db.commit()
    db.refresh(book)
    
    return book


@router.delete("/{book_id}")
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书籍不存在"
        )
    
    if book.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限删除此书籍"
        )
    
    db.delete(book)
    db.commit()
    
    return {"message": "书籍已删除"}


@router.post("/ocr/recognize")
async def recognize_book_by_ocr(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
) -> Any:
    image_data = await image.read()
    
    ocr_result = await ocr_service.recognize_book_from_image(image_data)
    
    suggested_price = None
    if ocr_result.title and ocr_result.edition:
        pass
    
    return {
        "success": ocr_result.confidence > 0.5,
        "confidence": ocr_result.confidence,
        "data": ocr_result.dict()
    }


@router.post("/price/calculate")
def calculate_price(
    original_price: float,
    condition: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    from app.db.models import BookCondition
    
    try:
        condition_enum = BookCondition(condition)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无效的成色参数"
        )
    
    price = pricing_service.calculate_price(
        original_price=original_price,
        condition=condition_enum
    )
    
    price_range = pricing_service.get_price_range(
        original_price=original_price,
        condition=condition_enum
    )
    
    condition_desc = pricing_service.get_condition_description(condition_enum)
    
    return {
        "original_price": original_price,
        "condition": condition,
        "condition_description": condition_desc,
        "suggested_price": price,
        "price_range": {
            "min": price_range[0],
            "max": price_range[1]
        }
    }


@router.get("/{book_id}/match-courses", response_model=List[dict])
def match_courses_for_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书籍不存在"
        )
    
    matched_courses = matching_service.match_courses_for_book(db, book)
    
    result = []
    for match in matched_courses:
        course = match['course']
        result.append({
            "course_id": course.id,
            "course_name": course.name,
            "course_code": course.code,
            "match_score": match['match_score'],
            "match_reasons": match['match_reasons']
        })
    
    return result


@router.get("/{book_id}/potential-buyers", response_model=List[dict])
def get_potential_buyers(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书籍不存在"
        )
    
    if book.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限查看此书籍的潜在买家"
        )
    
    from app.services.order_service import order_service
    potential_buyers = order_service.get_potential_orders_for_book(db, book_id)
    
    return potential_buyers
