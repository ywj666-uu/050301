from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timedelta
import random
import string
from app.db.models import (
    User, Book, Course, UserCourse, BookCondition,
    BookList, BookListItem, BookListStatus,
    BlindBoxOrder, BlindBoxOrderItem, OrderStatus,
    PushNotification, PushNotificationType
)
from app.services.interest_exploration_service import interest_exploration_service
import logging

logger = logging.getLogger(__name__)


class BookListService:
    
    def __init__(self):
        pass
    
    def create_book_list(
        self,
        db: Session,
        user: User,
        title: str,
        description: Optional[str] = None,
        major: Optional[str] = None,
        target_grades: Optional[str] = None,
        is_blind_box: bool = False,
        blind_box_price: Optional[float] = None,
        min_books_count: int = 3,
        max_books_count: int = 10,
        is_graduate_season: bool = False,
        items: List[Dict[str, Any]] = None,
        expires_at: Optional[datetime] = None
    ) -> BookList:
        book_list = BookList(
            owner_id=user.id,
            title=title,
            description=description,
            major=major or user.major,
            target_grades=target_grades,
            is_blind_box=is_blind_box,
            blind_box_price=blind_box_price,
            min_books_count=min_books_count,
            max_books_count=max_books_count,
            is_graduate_season=is_graduate_season,
            expires_at=expires_at,
            status=BookListStatus.DRAFT
        )
        
        db.add(book_list)
        db.flush()
        
        if items:
            for idx, item_data in enumerate(items):
                item = BookListItem(
                    book_list_id=book_list.id,
                    title=item_data.get('title', ''),
                    isbn=item_data.get('isbn'),
                    author=item_data.get('author'),
                    publisher=item_data.get('publisher'),
                    edition=item_data.get('edition'),
                    original_price=item_data.get('original_price'),
                    current_price=item_data.get('current_price'),
                    condition=item_data.get('condition', BookCondition.GOOD),
                    book_id=item_data.get('book_id'),
                    sort_order=idx
                )
                db.add(item)
        
        db.commit()
        db.refresh(book_list)
        
        logger.info(f'用户 {user.id} 创建书单 {book_list.id}')
        
        return book_list
    
    def publish_book_list(
        self,
        db: Session,
        book_list_id: int,
        user: User
    ) -> BookList:
        book_list = db.query(BookList).filter(
            BookList.id == book_list_id,
            BookList.owner_id == user.id
        ).first()
        
        if not book_list:
            raise ValueError('书单不存在或无权限')
        
        if book_list.status != BookListStatus.DRAFT:
            raise ValueError('只能发布草稿状态的书单')
        
        items_count = db.query(BookListItem).filter(
            BookListItem.book_list_id == book_list_id
        ).count()
        
        if items_count < book_list.min_books_count:
            raise ValueError(f'书单至少需要 {book_list.min_books_count} 本书')
        
        book_list.status = BookListStatus.PUBLISHED
        book_list.published_at = datetime.utcnow()
        
        if not book_list.expires_at:
            book_list.expires_at = datetime.utcnow() + timedelta(days=30)
        
        db.commit()
        db.refresh(book_list)
        
        self._send_notifications_for_book_list(db, book_list)
        
        logger.info(f'书单 {book_list_id} 已发布')
        
        return book_list
    
    def get_book_list_detail(
        self,
        db: Session,
        book_list_id: int,
        current_user: Optional[User] = None
    ) -> Dict[str, Any]:
        book_list = db.query(BookList).filter(
            BookList.id == book_list_id
        ).first()
        
        if not book_list:
            raise ValueError('书单不存在')
        
        owner = db.query(User).filter(User.id == book_list.owner_id).first()
        
        items = db.query(BookListItem).filter(
            BookListItem.book_list_id == book_list_id
        ).order_by(BookListItem.sort_order).all()
        
        total_original_price = sum(
            item.original_price or 0 for item in items
        )
        total_current_price = sum(
            item.current_price or 0 for item in items
        )
        
        visible_items = []
        for item in items:
            item_data = {
                'id': item.id,
                'title': item.title,
                'isbn': item.isbn,
                'author': item.author,
                'publisher': item.publisher,
                'edition': item.edition,
                'original_price': item.original_price,
                'current_price': item.current_price,
                'condition': item.condition.value if item.condition else None,
                'is_reserved': item.is_reserved,
                'sort_order': item.sort_order
            }
            
            if book_list.is_blind_box and current_user:
                if current_user.id != book_list.owner_id:
                    if not item.is_reserved:
                        pass
            
            visible_items.append(item_data)
        
        return {
            'id': book_list.id,
            'owner_id': book_list.owner_id,
            'owner_name': owner.name if owner else None,
            'owner_major': owner.major if owner else None,
            'owner_grade': owner.grade if owner else None,
            'title': book_list.title,
            'description': book_list.description,
            'major': book_list.major,
            'target_grades': book_list.target_grades,
            'is_blind_box': book_list.is_blind_box,
            'blind_box_price': book_list.blind_box_price,
            'min_books_count': book_list.min_books_count,
            'max_books_count': book_list.max_books_count,
            'is_graduate_season': book_list.is_graduate_season,
            'status': book_list.status.value,
            'published_at': book_list.published_at,
            'expires_at': book_list.expires_at,
            'created_at': book_list.created_at,
            'updated_at': book_list.updated_at,
            'items': visible_items,
            'total_original_price': total_original_price,
            'total_current_price': total_current_price,
            'books_count': len(items),
            'is_owner': current_user and current_user.id == book_list.owner_id
        }
    
    def search_book_lists(
        self,
        db: Session,
        major: Optional[str] = None,
        grade: Optional[int] = None,
        is_blind_box: Optional[bool] = None,
        is_graduate_season: Optional[bool] = None,
        keyword: Optional[str] = None,
        limit: int = 20,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        query = db.query(BookList).filter(
            BookList.status == BookListStatus.PUBLISHED,
            BookList.expires_at > datetime.utcnow()
        )
        
        if major:
            query = query.filter(BookList.major == major)
        
        if is_blind_box is not None:
            query = query.filter(BookList.is_blind_box == is_blind_box)
        
        if is_graduate_season is not None:
            query = query.filter(BookList.is_graduate_season == is_graduate_season)
        
        if keyword:
            query = query.filter(
                or_(
                    BookList.title.ilike(f'%{keyword}%'),
                    BookList.description.ilike(f'%{keyword}%')
                )
            )
        
        if grade:
            query = query.filter(
                or_(
                    BookList.target_grades == None,
                    BookList.target_grades.ilike(f'%{grade}%')
                )
            )
        
        book_lists = query.order_by(
            BookList.published_at.desc()
        ).offset(skip).limit(limit).all()
        
        results = []
        for bl in book_lists:
            owner = db.query(User).filter(User.id == bl.owner_id).first()
            items_count = db.query(BookListItem).filter(
                BookListItem.book_list_id == bl.id
            ).count()
            
            results.append({
                'id': bl.id,
                'owner_id': bl.owner_id,
                'owner_name': owner.name if owner else None,
                'owner_major': owner.major if owner else None,
                'title': bl.title,
                'description': bl.description,
                'major': bl.major,
                'target_grades': bl.target_grades,
                'is_blind_box': bl.is_blind_box,
                'blind_box_price': bl.blind_box_price,
                'books_count': items_count,
                'is_graduate_season': bl.is_graduate_season,
                'status': bl.status.value,
                'published_at': bl.published_at,
                'expires_at': bl.expires_at
            })
        
        return results
    
    def get_graduate_season_recommendations(
        self,
        db: Session,
        user: Optional[User] = None,
        major: Optional[str] = None,
        grade: Optional[int] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        query = db.query(BookList).filter(
            BookList.status == BookListStatus.PUBLISHED,
            BookList.is_graduate_season == True,
            BookList.expires_at > datetime.utcnow()
        )
        
        if user:
            if user.major:
                query = query.filter(BookList.major == user.major)
            
            if user.grade:
                seller_grade = user.grade + 1
                query = query.filter(
                    or_(
                        BookList.target_grades == None,
                        BookList.target_grades.ilike(f'%{user.grade}%')
                    )
                )
        
        if major:
            query = query.filter(BookList.major == major)
        
        if grade:
            query = query.filter(
                or_(
                    BookList.target_grades == None,
                    BookList.target_grades.ilike(f'%{grade}%')
                )
            )
        
        book_lists = query.order_by(
            BookList.published_at.desc()
        ).limit(limit).all()
        
        results = []
        for bl in book_lists:
            owner = db.query(User).filter(User.id == bl.owner_id).first()
            items_count = db.query(BookListItem).filter(
                BookListItem.book_list_id == bl.id
            ).count()
            
            results.append({
                'id': bl.id,
                'owner_id': bl.owner_id,
                'owner_name': owner.name if owner else None,
                'owner_grade': owner.grade if owner else None,
                'title': bl.title,
                'description': bl.description,
                'major': bl.major,
                'target_grades': bl.target_grades,
                'is_blind_box': bl.is_blind_box,
                'blind_box_price': bl.blind_box_price,
                'books_count': items_count,
                'published_at': bl.published_at,
                'expires_at': bl.expires_at
            })
        
        return results
    
    def purchase_blind_box(
        self,
        db: Session,
        book_list_id: int,
        buyer: User,
        contact_phone: Optional[str] = None,
        preferred_locker_id: Optional[int] = None
    ) -> Dict[str, Any]:
        book_list = db.query(BookList).filter(
            BookList.id == book_list_id,
            BookList.is_blind_box == True,
            BookList.status == BookListStatus.PUBLISHED
        ).first()
        
        if not book_list:
            raise ValueError('盲盒不存在或不可购买')
        
        if book_list.owner_id == buyer.id:
            raise ValueError('不能购买自己的盲盒')
        
        if book_list.blind_box_price is None:
            raise ValueError('盲盒价格未设置')
        
        available_items = db.query(BookListItem).filter(
            BookListItem.book_list_id == book_list_id,
            BookListItem.is_reserved == False
        ).all()
        
        if len(available_items) < book_list.min_books_count:
            raise ValueError(f'盲盒书籍不足，需要至少{book_list.min_books_count}本')
        
        try:
            selected_items, selection_metrics = interest_exploration_service.select_books_for_blind_box(
                db=db,
                book_list=book_list,
                buyer=buyer,
                min_count=book_list.min_books_count,
                max_count=book_list.max_books_count
            )
            
            logger.info(f'使用兴趣探索模型为用户 {buyer.id} 选择了 {len(selected_items)} 本书')
        except Exception as e:
            logger.warning(f'兴趣探索模型失败，使用随机选择: {str(e)}')
            
            books_to_select = min(
                random.randint(book_list.min_books_count, book_list.max_books_count),
                len(available_items)
            )
            selected_items = random.sample(available_items, books_to_select)
            selection_metrics = {
                'total_available': len(available_items),
                'selected_count': len(selected_items),
                'fallback_to_random': True,
                'error': str(e)
            }
        
        order_no = self._generate_order_no()
        
        order = BlindBoxOrder(
            order_no=order_no,
            buyer_id=buyer.id,
            book_list_id=book_list_id,
            total_price=book_list.blind_box_price,
            actual_books_count=len(selected_items),
            status=OrderStatus.PENDING
        )
        
        db.add(order)
        db.flush()
        
        for item in selected_items:
            item.is_reserved = True
            item.reserved_by_id = buyer.id
            item.reserved_at = datetime.utcnow()
            
            order_item = BlindBoxOrderItem(
                blind_box_order_id=order.id,
                book_list_item_id=item.id,
                title=item.title,
                isbn=item.isbn,
                author=item.author,
                condition=item.condition
            )
            db.add(order_item)
        
        db.commit()
        db.refresh(order)
        
        logger.info(f'用户 {buyer.id} 购买盲盒 {book_list_id}，订单 {order.id}')
        
        owner = db.query(User).filter(User.id == book_list.owner_id).first()
        
        return {
            'order': {
                'id': order.id,
                'order_no': order.order_no,
                'buyer_id': order.buyer_id,
                'book_list_id': order.book_list_id,
                'book_list_title': book_list.title,
                'seller_name': owner.name if owner else None,
                'total_price': order.total_price,
                'actual_books_count': order.actual_books_count,
                'status': order.status.value if order.status else None,
                'locker_id': order.locker_id,
                'pickup_code': order.pickup_code,
                'created_at': order.created_at,
                'updated_at': order.updated_at
            },
            'selection_metrics': selection_metrics,
            'items': [
                {
                    'id': item.id,
                    'title': item.title,
                    'isbn': item.isbn,
                    'author': item.author,
                    'condition': item.condition.value if item.condition else None
                }
                for item in selected_items
            ]
        }
    
    def reveal_blind_box_items(
        self,
        db: Session,
        order_id: int,
        user: User
    ) -> List[Dict[str, Any]]:
        order = db.query(BlindBoxOrder).filter(
            BlindBoxOrder.id == order_id,
            BlindBoxOrder.buyer_id == user.id
        ).first()
        
        if not order:
            raise ValueError('订单不存在或无权限')
        
        order_items = db.query(BlindBoxOrderItem).filter(
            BlindBoxOrderItem.blind_box_order_id == order_id
        ).all()
        
        for item in order_items:
            item.is_revealed = True
            item.revealed_at = datetime.utcnow()
        
        db.commit()
        
        result = []
        for item in order_items:
            result.append({
                'id': item.id,
                'title': item.title,
                'isbn': item.isbn,
                'author': item.author,
                'condition': item.condition.value if item.condition else None,
                'is_revealed': item.is_revealed,
                'revealed_at': item.revealed_at
            })
        
        return result
    
    def _generate_order_no(self) -> str:
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f'BL{timestamp}{random_chars}'
    
    def _send_notifications_for_book_list(
        self,
        db: Session,
        book_list: BookList
    ):
        target_users = []
        
        if book_list.major:
            query = db.query(User).filter(
                User.major == book_list.major,
                User.id != book_list.owner_id,
                User.is_active == True
            )
            
            if book_list.target_grades:
                try:
                    grade_numbers = [int(g.strip()) for g in book_list.target_grades.split(',')]
                    query = query.filter(User.grade.in_(grade_numbers))
                except:
                    pass
            
            target_users = query.all()
        
        for user in target_users[:50]:
            notification = PushNotification(
                user_id=user.id,
                notification_type=PushNotificationType.BOOK_LIST_PUBLISHED if not book_list.is_blind_box else PushNotificationType.BLIND_BOX_AVAILABLE,
                title='新书单发布' if not book_list.is_blind_box else '新盲盒上架',
                content=f'{book_list.major or "同专业"}的学长学姐发布了{"书单" if not book_list.is_blind_box else "盲盒"}: {book_list.title}',
                related_type='book_list',
                related_id=book_list.id
            )
            db.add(notification)
        
        db.commit()
        
        logger.info(f'为书单 {book_list.id} 发送了 {len(target_users[:50])} 条通知')


book_list_service = BookListService()
