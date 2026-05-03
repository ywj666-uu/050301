from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, BookList, BookListItem, BlindBoxOrder, OrderStatus
from app.schemas.book_list import (
    BookListCreate, BookListUpdate, BookListResponse,
    BookListPublishRequest, BlindBoxCreate, BlindBoxPurchaseRequest,
    BlindBoxOrderResponse, GraduateSeasonRecommendRequest
)
from app.services.book_list_service import book_list_service
from app.api.deps import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/book-lists", tags=["书单/盲盒"])


@router.post("/", response_model=BookListResponse)
def create_book_list(
    book_list_create: BookListCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        items_data = []
        for item in book_list_create.items:
            items_data.append({
                'title': item.title,
                'isbn': item.isbn,
                'author': item.author,
                'publisher': item.publisher,
                'edition': item.edition,
                'original_price': item.original_price,
                'current_price': item.current_price,
                'condition': item.condition,
                'book_id': item.book_id,
                'sort_order': item.sort_order
            })
        
        book_list = book_list_service.create_book_list(
            db=db,
            user=current_user,
            title=book_list_create.title,
            description=book_list_create.description,
            major=book_list_create.major,
            target_grades=book_list_create.target_grades,
            is_blind_box=book_list_create.is_blind_box,
            blind_box_price=book_list_create.blind_box_price,
            min_books_count=book_list_create.min_books_count,
            max_books_count=book_list_create.max_books_count,
            is_graduate_season=book_list_create.is_graduate_season,
            items=items_data,
            expires_at=book_list_create.expires_at
        )
        
        return book_list_service.get_book_list_detail(
            db=db,
            book_list_id=book_list.id,
            current_user=current_user
        )
    except Exception as e:
        logger.error(f'创建书单失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/publish", response_model=BookListResponse)
def publish_book_list(
    request: BookListPublishRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        book_list = book_list_service.publish_book_list(
            db=db,
            book_list_id=request.book_list_id,
            user=current_user
        )
        
        return book_list_service.get_book_list_detail(
            db=db,
            book_list_id=book_list.id,
            current_user=current_user
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f'发布书单失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{book_list_id}", response_model=BookListResponse)
def get_book_list(
    book_list_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        return book_list_service.get_book_list_detail(
            db=db,
            book_list_id=book_list_id,
            current_user=current_user
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f'获取书单详情失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/", response_model=List[BookListResponse])
def search_book_lists(
    major: Optional[str] = None,
    grade: Optional[int] = None,
    is_blind_box: Optional[bool] = None,
    is_graduate_season: Optional[bool] = None,
    keyword: Optional[str] = None,
    limit: int = 20,
    skip: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        return book_list_service.search_book_lists(
            db=db,
            major=major,
            grade=grade,
            is_blind_box=is_blind_box,
            is_graduate_season=is_graduate_season,
            keyword=keyword,
            limit=limit,
            skip=skip
        )
    except Exception as e:
        logger.error(f'搜索书单失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/graduate-season/recommendations")
def get_graduate_season_recommendations(
    major: Optional[str] = None,
    grade: Optional[int] = None,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        return book_list_service.get_graduate_season_recommendations(
            db=db,
            user=current_user,
            major=major,
            grade=grade,
            limit=limit
        )
    except Exception as e:
        logger.error(f'获取毕业季推荐失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/blind-box", response_model=BookListResponse)
def create_blind_box(
    blind_box_create: BlindBoxCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        items_data = []
        for item in blind_box_create.items:
            items_data.append({
                'title': item.title,
                'isbn': item.isbn,
                'author': item.author,
                'publisher': item.publisher,
                'edition': item.edition,
                'original_price': item.original_price,
                'current_price': item.current_price,
                'condition': item.condition,
                'book_id': item.book_id,
                'sort_order': item.sort_order
            })
        
        book_list = book_list_service.create_book_list(
            db=db,
            user=current_user,
            title=blind_box_create.title,
            description=blind_box_create.description,
            major=blind_box_create.major,
            target_grades=blind_box_create.target_grades,
            is_blind_box=True,
            blind_box_price=blind_box_create.blind_box_price,
            min_books_count=blind_box_create.min_books_count,
            max_books_count=blind_box_create.max_books_count,
            is_graduate_season=True,
            items=items_data,
            expires_at=blind_box_create.expires_at
        )
        
        return book_list_service.get_book_list_detail(
            db=db,
            book_list_id=book_list.id,
            current_user=current_user
        )
    except Exception as e:
        logger.error(f'创建盲盒失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/blind-box/purchase", response_model=BlindBoxOrderResponse)
def purchase_blind_box(
    request: BlindBoxPurchaseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        order = book_list_service.purchase_blind_box(
            db=db,
            book_list_id=request.book_list_id,
            buyer=current_user,
            contact_phone=request.contact_phone,
            preferred_locker_id=request.preferred_locker_id
        )
        
        book_list = db.query(BookList).filter(
            BookList.id == order.book_list_id
        ).first()
        
        order_items = db.query(BlindBoxOrderItem).filter(
            BlindBoxOrderItem.blind_box_order_id == order.id
        ).all()
        
        items_info = []
        for item in order_items:
            items_info.append({
                'id': item.id,
                'title': item.title,
                'isbn': item.isbn,
                'author': item.author,
                'condition': item.condition.value if item.condition else None,
                'is_revealed': item.is_revealed
            })
        
        return {
            'id': order.id,
            'order_no': order.order_no,
            'buyer_id': order.buyer_id,
            'book_list_id': order.book_list_id,
            'book_list_title': book_list.title if book_list else None,
            'total_price': order.total_price,
            'actual_books_count': order.actual_books_count,
            'status': order.status.value if order.status else None,
            'locker_id': order.locker_id,
            'locker_name': None,
            'pickup_code': order.pickup_code,
            'items': items_info,
            'created_at': order.created_at,
            'updated_at': order.updated_at
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f'购买盲盒失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/blind-box/{order_id}/reveal")
def reveal_blind_box(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        items = book_list_service.reveal_blind_box_items(
            db=db,
            order_id=order_id,
            user=current_user
        )
        
        return {
            'success': True,
            'order_id': order_id,
            'revealed_items_count': len(items),
            'items': items
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f'揭晓盲盒失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/my/owned")
def get_my_book_lists(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        book_lists = db.query(BookList).filter(
            BookList.owner_id == current_user.id
        ).order_by(BookList.created_at.desc()).all()
        
        result = []
        for bl in book_lists:
            items_count = db.query(BookListItem).filter(
                BookListItem.book_list_id == bl.id
            ).count()
            
            result.append({
                'id': bl.id,
                'title': bl.title,
                'description': bl.description,
                'is_blind_box': bl.is_blind_box,
                'blind_box_price': bl.blind_box_price,
                'is_graduate_season': bl.is_graduate_season,
                'status': bl.status.value if bl.status else None,
                'books_count': items_count,
                'published_at': bl.published_at,
                'expires_at': bl.expires_at,
                'created_at': bl.created_at
            })
        
        return result
    except Exception as e:
        logger.error(f'获取我的书单失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/my/purchases")
def get_my_blind_box_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        orders = db.query(BlindBoxOrder).filter(
            BlindBoxOrder.buyer_id == current_user.id
        ).order_by(BlindBoxOrder.created_at.desc()).all()
        
        result = []
        for order in orders:
            book_list = db.query(BookList).filter(
                BookList.id == order.book_list_id
            ).first()
            
            result.append({
                'id': order.id,
                'order_no': order.order_no,
                'book_list_title': book_list.title if book_list else None,
                'is_blind_box': book_list.is_blind_box if book_list else False,
                'total_price': order.total_price,
                'actual_books_count': order.actual_books_count,
                'status': order.status.value if order.status else None,
                'created_at': order.created_at
            })
        
        return result
    except Exception as e:
        logger.error(f'获取我的盲盒订单失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
