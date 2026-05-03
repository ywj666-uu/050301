from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, Book
from app.services.recommendation_service import recommendation_service
from app.services.matching_service import matching_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/recommendations", tags=["推荐系统"])


@router.get("/for-me", response_model=List[dict])
def get_personalized_recommendations(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    recommendations = recommendation_service.get_recommendations(
        db=db,
        user=current_user,
        limit=limit
    )
    
    result = []
    for rec in recommendations:
        book = rec.get('book')
        if book:
            owner = db.query(User).filter(User.id == book.owner_id).first()
            result.append({
                "book_id": book.id,
                "title": book.title,
                "author": book.author,
                "cover_image": book.cover_image,
                "original_price": book.original_price,
                "current_price": book.current_price,
                "condition": book.condition.value if book.condition else None,
                "is_available": book.is_available,
                "owner_name": owner.name if owner else None,
                "owner_major": owner.major if owner else None,
                "recommendation_score": rec.get('score', 0),
                "recommendation_reason": rec.get('reason', ''),
                "recommendation_type": rec.get('type', 'popular')
            })
    
    return result


@router.get("/related/{book_id}", response_model=List[dict])
def get_related_books(
    book_id: int,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="书籍不存在"
        )
    
    category = recommendation_service._infer_category(book.title)
    
    related_books = db.query(Book).filter(
        Book.id != book.id,
        Book.is_available == True
    ).limit(limit).all()
    
    result = []
    for rel_book in related_books:
        title_similarity = matching_service._calculate_text_similarity(
            book.title or '',
            rel_book.title or ''
        )
        
        if title_similarity > 0.3:
            owner = db.query(User).filter(User.id == rel_book.owner_id).first()
            result.append({
                "book_id": rel_book.id,
                "title": rel_book.title,
                "author": rel_book.author,
                "cover_image": rel_book.cover_image,
                "original_price": rel_book.original_price,
                "current_price": rel_book.current_price,
                "condition": rel_book.condition.value if rel_book.condition else None,
                "owner_name": owner.name if owner else None,
                "similarity_score": title_similarity
            })
    
    result.sort(key=lambda x: x['similarity_score'], reverse=True)
    
    return result[:limit]


@router.get("/popular", response_model=List[dict])
def get_popular_books(
    limit: int = 20,
    db: Session = Depends(get_db)
) -> Any:
    popular_books = db.query(Book).filter(
        Book.is_available == True
    ).order_by(Book.created_at.desc()).limit(limit).all()
    
    result = []
    for book in popular_books:
        owner = db.query(User).filter(User.id == book.owner_id).first()
        result.append({
            "book_id": book.id,
            "title": book.title,
            "author": book.author,
            "cover_image": book.cover_image,
            "original_price": book.original_price,
            "current_price": book.current_price,
            "condition": book.condition.value if book.condition else None,
            "owner_name": owner.name if owner else None,
            "owner_major": owner.major if owner else None
        })
    
    return result


@router.get("/by-major", response_model=List[dict])
def get_books_by_major(
    major: str,
    grade: int = None,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    from app.db.models import Course
    
    courses = db.query(Course).filter(Course.major == major)
    
    if grade:
        courses = courses.filter(Course.grade == grade)
    
    courses = courses.all()
    
    textbook_titles = [c.textbook_title for c in courses if c.textbook_title]
    
    books = db.query(Book).filter(
        Book.is_available == True
    ).limit(limit * 2).all()
    
    result = []
    for book in books:
        match_score = 0.0
        match_reasons = []
        
        for textbook_title in textbook_titles:
            similarity = matching_service._calculate_text_similarity(
                book.title or '',
                textbook_title
            )
            if similarity > match_score:
                match_score = similarity
        
        if book.owner_id != current_user.id:
            owner = db.query(User).filter(User.id == book.owner_id).first()
            result.append({
                "book_id": book.id,
                "title": book.title,
                "author": book.author,
                "cover_image": book.cover_image,
                "original_price": book.original_price,
                "current_price": book.current_price,
                "condition": book.condition.value if book.condition else None,
                "owner_name": owner.name if owner else None,
                "owner_major": owner.major if owner else None,
                "match_score": match_score
            })
    
    result.sort(key=lambda x: x['match_score'], reverse=True)
    
    return result[:limit]


@router.get("/new-arrivals", response_model=List[dict])
def get_new_arrivals(
    limit: int = 20,
    days: int = 7,
    db: Session = Depends(get_db)
) -> Any:
    from datetime import datetime, timedelta
    from sqlalchemy import func
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    new_books = db.query(Book).filter(
        Book.is_available == True,
        Book.created_at >= cutoff_date
    ).order_by(Book.created_at.desc()).limit(limit).all()
    
    result = []
    for book in new_books:
        owner = db.query(User).filter(User.id == book.owner_id).first()
        result.append({
            "book_id": book.id,
            "title": book.title,
            "author": book.author,
            "cover_image": book.cover_image,
            "original_price": book.original_price,
            "current_price": book.current_price,
            "condition": book.condition.value if book.condition else None,
            "owner_name": owner.name if owner else None,
            "created_at": book.created_at,
            "is_new_arrival": True
        })
    
    return result
