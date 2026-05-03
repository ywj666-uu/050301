from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, Order, Book, Locker, OrderStatus
from app.schemas.order import (
    OrderCreate, OrderResponse, OrderDetailResponse,
    OrderStatusUpdate, LockerAssignRequest
)
from app.services.order_service import order_service
from app.services.locker_service import locker_service
from app.services.recommendation_service import recommendation_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/orders", tags=["订单管理"])


@router.post("/", response_model=OrderResponse)
def create_order(
    order_create: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    order = order_service.create_order(
        db=db,
        buyer_id=current_user.id,
        book_id=order_create.book_id
    )
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="创建订单失败，请检查书籍是否可用"
        )
    
    book = db.query(Book).filter(Book.id == order_create.book_id).first()
    if book:
        recommendation_service.record_borrow_history(
            db=db,
            user=current_user,
            book=book,
            action_type='purchase'
        )
    
    return order


@router.get("/", response_model=List[dict])
def list_orders(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    status_enum = None
    if status:
        try:
            status_enum = OrderStatus(status)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的订单状态"
            )
    
    orders = order_service.get_user_orders(
        db=db,
        user_id=current_user.id,
        status=status_enum
    )
    
    return orders


@router.get("/{order_id}", response_model=OrderDetailResponse)
def get_order_detail(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    order_detail = order_service.get_order_detail(
        db=db,
        order_id=order_id,
        user_id=current_user.id
    )
    
    if not order_detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在或无权限访问"
        )
    
    return order_detail


@router.put("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    status_update: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    success, message = order_service.update_order_status(
        db=db,
        order_id=order_id,
        user_id=current_user.id,
        new_status=status_update.status
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )
    
    order = db.query(Order).filter(Order.id == order_id).first()
    
    return order


@router.post("/{order_id}/assign-locker")
async def assign_locker_to_order(
    order_id: int,
    locker_request: LockerAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    order = db.query(Order).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在"
        )
    
    if order.seller_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有卖家可以分配快递柜"
        )
    
    result = await locker_service.assign_locker(
        db=db,
        order=order,
        locker_id=locker_request.locker_id
    )
    
    if not result['success']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result['message']
        )
    
    return result


@router.post("/{order_id}/seller-dropoff")
async def seller_dropoff_book(
    order_id: int,
    verification_code: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    order = db.query(Order).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在"
        )
    
    if order.seller_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有卖家可以执行存件操作"
        )
    
    result = await locker_service.seller_dropoff(
        db=db,
        order=order,
        verification_code=verification_code
    )
    
    if not result['success']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result['message']
        )
    
    return result


@router.post("/{order_id}/buyer-pickup")
async def buyer_pickup_book(
    order_id: int,
    verification_code: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    order = db.query(Order).filter(Order.id == order_id).first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在"
        )
    
    if order.buyer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有买家可以执行取件操作"
        )
    
    result = await locker_service.buyer_pickup(
        db=db,
        order=order,
        verification_code=verification_code
    )
    
    if not result['success']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result['message']
        )
    
    book = db.query(Book).filter(Book.id == order.book_id).first()
    if book:
        recommendation_service.record_borrow_history(
            db=db,
            user=current_user,
            book=book,
            action_type='complete'
        )
    
    return result
