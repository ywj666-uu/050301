from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, PushNotification, PushNotificationType, BookList
from app.schemas.notification import (
    PushNotificationCreate, PushNotificationBatchCreate,
    PushNotificationTargetedCreate, PushNotificationResponse,
    PushNotificationStats, PushNotificationResult
)
from app.services.notification_service import notification_service
from app.api.deps import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["通知"])


@router.get("/", response_model=List[PushNotificationResponse])
def get_my_notifications(
    is_read: Optional[bool] = None,
    limit: int = 20,
    skip: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        notifications = notification_service.get_user_notifications(
            db=db,
            user=current_user,
            is_read=is_read,
            limit=limit,
            skip=skip
        )
        
        return notifications
    except Exception as e:
        logger.error(f'获取通知列表失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/{notification_id}/read", response_model=PushNotificationResponse)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        notification = notification_service.mark_notification_read(
            db=db,
            notification_id=notification_id,
            user=current_user
        )
        
        return {
            'id': notification.id,
            'user_id': notification.user_id,
            'user_name': None,
            'title': notification.title,
            'content': notification.content,
            'notification_type': notification.notification_type,
            'related_type': notification.related_type,
            'related_id': notification.related_id,
            'is_read': notification.is_read,
            'read_at': notification.read_at,
            'created_at': notification.created_at
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f'标记通知已读失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        count = notification_service.mark_all_notifications_read(
            db=db,
            user=current_user
        )
        
        return {
            'success': True,
            'marked_count': count,
            'message': f'已标记 {count} 条通知为已读'
        }
    except Exception as e:
        logger.error(f'标记全部通知已读失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/stats", response_model=PushNotificationStats)
def get_notification_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        return notification_service.get_notification_stats(
            db=db,
            user=current_user
        )
    except Exception as e:
        logger.error(f'获取通知统计失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/send-targeted", response_model=PushNotificationResult)
def send_targeted_notification(
    request: PushNotificationTargetedCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        result = notification_service.send_targeted_notifications(
            db=db,
            notification_type=request.notification_type,
            title=request.title,
            content=request.content,
            major=request.major,
            min_grade=request.min_grade,
            max_grade=request.max_grade,
            exclude_grades=request.exclude_grades,
            related_type=request.related_type,
            related_id=request.related_id
        )
        
        return result
    except Exception as e:
        logger.error(f'发送定向通知失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/send-book-list/{book_list_id}")
def send_book_list_notification(
    book_list_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        book_list = db.query(BookList).filter(
            BookList.id == book_list_id,
            BookList.owner_id == current_user.id
        ).first()
        
        if not book_list:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="书单不存在或无权限"
            )
        
        result = notification_service.send_book_list_published_notification(
            db=db,
            book_list=book_list,
            owner=current_user
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'发送书单通知失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/types")
def get_notification_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    return [
        {'type': 'BOOK_LIST_PUBLISHED', 'name': '书单发布', 'description': '同专业学长学姐发布书单时通知'},
        {'type': 'BLIND_BOX_AVAILABLE', 'name': '盲盒可用', 'description': '有新的盲盒上架时通知'},
        {'type': 'MATCH_FOUND', 'name': '匹配成功', 'description': '找到匹配的教材时通知'},
        {'type': 'PRICE_DROP', 'name': '降价提醒', 'description': '关注的书籍降价时通知'},
        {'type': 'DELIVERY_REMINDER', 'name': '配送提醒', 'description': '订单配送相关通知'}
    ]
