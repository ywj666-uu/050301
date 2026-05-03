from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from datetime import datetime
from app.db.models import (
    User, PushNotification, PushNotificationType,
    BookList, Course, UserCourse
)
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    
    def __init__(self):
        pass
    
    def create_notification(
        self,
        db: Session,
        user_id: int,
        notification_type: PushNotificationType,
        title: str,
        content: str,
        related_type: Optional[str] = None,
        related_id: Optional[int] = None
    ) -> PushNotification:
        notification = PushNotification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            content=content,
            related_type=related_type,
            related_id=related_id
        )
        
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        logger.info(f'创建通知: 用户 {user_id} - {title}')
        
        return notification
    
    def batch_create_notifications(
        self,
        db: Session,
        user_ids: List[int],
        notification_type: PushNotificationType,
        title: str,
        content: str,
        related_type: Optional[str] = None,
        related_id: Optional[int] = None
    ) -> int:
        created_count = 0
        
        for user_id in user_ids:
            try:
                notification = PushNotification(
                    user_id=user_id,
                    notification_type=notification_type,
                    title=title,
                    content=content,
                    related_type=related_type,
                    related_id=related_id
                )
                db.add(notification)
                created_count += 1
            except Exception as e:
                logger.error(f'创建通知失败: 用户 {user_id} - {str(e)}')
        
        db.commit()
        
        logger.info(f'批量创建通知: {created_count} 条')
        
        return created_count
    
    def send_targeted_notifications(
        self,
        db: Session,
        notification_type: PushNotificationType,
        title: str,
        content: str,
        major: Optional[str] = None,
        min_grade: Optional[int] = None,
        max_grade: Optional[int] = None,
        exclude_grades: Optional[List[int]] = None,
        related_type: Optional[str] = None,
        related_id: Optional[int] = None
    ) -> Dict[str, Any]:
        query = db.query(User).filter(
            User.is_active == True
        )
        
        if major:
            query = query.filter(User.major == major)
        
        if min_grade:
            query = query.filter(User.grade >= min_grade)
        
        if max_grade:
            query = query.filter(User.grade <= max_grade)
        
        if exclude_grades:
            query = query.filter(User.grade.notin_(exclude_grades))
        
        target_users = query.all()
        user_ids = [user.id for user in target_users]
        
        if not user_ids:
            return {
                'success': True,
                'created_count': 0,
                'target_users_count': 0,
                'message': '没有匹配的目标用户'
            }
        
        created_count = self.batch_create_notifications(
            db=db,
            user_ids=user_ids,
            notification_type=notification_type,
            title=title,
            content=content,
            related_type=related_type,
            related_id=related_id
        )
        
        return {
            'success': True,
            'created_count': created_count,
            'target_users_count': len(user_ids),
            'message': f'成功发送 {created_count} 条通知'
        }
    
    def get_user_notifications(
        self,
        db: Session,
        user: User,
        is_read: Optional[bool] = None,
        limit: int = 20,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        query = db.query(PushNotification).filter(
            PushNotification.user_id == user.id
        )
        
        if is_read is not None:
            query = query.filter(PushNotification.is_read == is_read)
        
        notifications = query.order_by(
            PushNotification.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        results = []
        for n in notifications:
            results.append({
                'id': n.id,
                'title': n.title,
                'content': n.content,
                'notification_type': n.notification_type.value if n.notification_type else None,
                'related_type': n.related_type,
                'related_id': n.related_id,
                'is_read': n.is_read,
                'read_at': n.read_at,
                'created_at': n.created_at
            })
        
        return results
    
    def mark_notification_read(
        self,
        db: Session,
        notification_id: int,
        user: User
    ) -> PushNotification:
        notification = db.query(PushNotification).filter(
            PushNotification.id == notification_id,
            PushNotification.user_id == user.id
        ).first()
        
        if not notification:
            raise ValueError('通知不存在或无权限')
        
        notification.is_read = True
        notification.read_at = datetime.utcnow()
        
        db.commit()
        db.refresh(notification)
        
        return notification
    
    def mark_all_notifications_read(
        self,
        db: Session,
        user: User
    ) -> int:
        count = db.query(PushNotification).filter(
            PushNotification.user_id == user.id,
            PushNotification.is_read == False
        ).update({
            PushNotification.is_read: True,
            PushNotification.read_at: datetime.utcnow()
        })
        
        db.commit()
        
        logger.info(f'用户 {user.id} 标记 {count} 条通知为已读')
        
        return count
    
    def get_notification_stats(
        self,
        db: Session,
        user: User
    ) -> Dict[str, Any]:
        total_count = db.query(PushNotification).filter(
            PushNotification.user_id == user.id
        ).count()
        
        unread_count = db.query(PushNotification).filter(
            PushNotification.user_id == user.id,
            PushNotification.is_read == False
        ).count()
        
        read_count = total_count - unread_count
        
        by_type = db.query(
            PushNotification.notification_type,
            db.func.count(PushNotification.id).label('count')
        ).filter(
            PushNotification.user_id == user.id
        ).group_by(
            PushNotification.notification_type
        ).all()
        
        by_type_list = []
        for item in by_type:
            by_type_list.append({
                'type': item.notification_type.value if item.notification_type else None,
                'count': item.count
            })
        
        return {
            'total_count': total_count,
            'unread_count': unread_count,
            'read_count': read_count,
            'by_type': by_type_list
        }
    
    def send_book_list_published_notification(
        self,
        db: Session,
        book_list: BookList,
        owner: User
    ) -> Dict[str, Any]:
        if book_list.is_blind_box:
            title = f'新盲盒上架: {book_list.title}'
            content = f'{owner.major or "同专业"}的学长学姐发布了盲盒，包含{book_list.min_books_count}-{book_list.max_books_count}本书'
            notification_type = PushNotificationType.BLIND_BOX_AVAILABLE
        else:
            title = f'新书单发布: {book_list.title}'
            content = f'{owner.major or "同专业"}的学长学姐发布了书单'
            notification_type = PushNotificationType.BOOK_LIST_PUBLISHED
        
        exclude_grades = []
        if owner.grade:
            exclude_grades = [owner.grade]
            for i in range(1, 6):
                if owner.grade + i <= 6:
                    exclude_grades.append(owner.grade + i)
        
        return self.send_targeted_notifications(
            db=db,
            notification_type=notification_type,
            title=title,
            content=content,
            major=book_list.major,
            exclude_grades=exclude_grades,
            related_type='book_list',
            related_id=book_list.id
        )
    
    def send_match_found_notification(
        self,
        db: Session,
        user: User,
        book_title: str,
        course_name: str
    ) -> PushNotification:
        return self.create_notification(
            db=db,
            user_id=user.id,
            notification_type=PushNotificationType.MATCH_FOUND,
            title='找到匹配的教材',
            content=f'您需要的《{book_title}》有新的上架了，课程: {course_name}',
            related_type='book',
            related_id=None
        )
    
    def send_delivery_reminder(
        self,
        db: Session,
        user: User,
        order_no: str,
        locker_name: str,
        pickup_code: str
    ) -> PushNotification:
        return self.create_notification(
            db=db,
            user_id=user.id,
            notification_type=PushNotificationType.DELIVERY_REMINDER,
            title='取件提醒',
            content=f'您的订单 {order_no} 已送达 {locker_name}，取件码: {pickup_code}',
            related_type='order',
            related_id=None
        )


notification_service = NotificationService()
