import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from app.db.models import Order, Book, User, OrderStatus, Locker
from app.services.pricing_service import pricing_service
from app.services.matching_service import matching_service
import logging

logger = logging.getLogger(__name__)


class OrderService:
    
    def generate_order_no(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_suffix = uuid.uuid4().hex[:6].upper()
        return f"ORD{timestamp}{random_suffix}"
    
    def create_order(
        self,
        db: Session,
        buyer_id: int,
        book_id: int
    ) -> Optional[Order]:
        book = db.query(Book).filter(Book.id == book_id).first()
        
        if not book:
            logger.error(f"书籍不存在: {book_id}")
            return None
        
        if not book.is_available:
            logger.error(f"书籍已售出: {book_id}")
            return None
        
        if book.owner_id == buyer_id:
            logger.error(f"不能购买自己的书籍: {book_id}")
            return None
        
        order = Order(
            order_no=self.generate_order_no(),
            buyer_id=buyer_id,
            seller_id=book.owner_id,
            book_id=book_id,
            price=book.current_price or 0.0,
            status=OrderStatus.PENDING
        )
        
        book.is_available = False
        
        db.add(order)
        db.commit()
        db.refresh(order)
        
        logger.info(f"创建订单成功: {order.order_no}")
        
        return order
    
    def get_order_detail(
        self,
        db: Session,
        order_id: int,
        user_id: int
    ) -> Optional[Dict[str, Any]]:
        order = db.query(Order).filter(Order.id == order_id).first()
        
        if not order:
            return None
        
        if order.buyer_id != user_id and order.seller_id != user_id:
            return None
        
        book = db.query(Book).filter(Book.id == order.book_id).first()
        buyer = db.query(User).filter(User.id == order.buyer_id).first()
        seller = db.query(User).filter(User.id == order.seller_id).first()
        locker = db.query(Locker).filter(Locker.id == order.locker_id).first() if order.locker_id else None
        
        return {
            'id': order.id,
            'order_no': order.order_no,
            'buyer_id': order.buyer_id,
            'seller_id': order.seller_id,
            'book_id': order.book_id,
            'price': order.price,
            'status': order.status,
            'locker_id': order.locker_id,
            'pickup_code': order.pickup_code if order.buyer_id == user_id else None,
            'seller_dropoff_code': order.seller_dropoff_code if order.seller_id == user_id else None,
            'seller_dropped_at': order.seller_dropped_at,
            'buyer_picked_at': order.buyer_picked_at,
            'created_at': order.created_at,
            'updated_at': order.updated_at,
            'book_title': book.title if book else None,
            'book_cover': book.cover_image if book else None,
            'book_condition': book.condition.value if book else None,
            'buyer_name': buyer.name if buyer else None,
            'seller_name': seller.name if seller else None,
            'locker_location': locker.location if locker else None,
            'locker_building': locker.building if locker else None,
            'is_buyer': order.buyer_id == user_id,
            'is_seller': order.seller_id == user_id
        }
    
    def get_user_orders(
        self,
        db: Session,
        user_id: int,
        status: Optional[OrderStatus] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        query = db.query(Order).filter(
            (Order.buyer_id == user_id) | (Order.seller_id == user_id)
        )
        
        if status:
            query = query.filter(Order.status == status)
        
        orders = query.order_by(Order.created_at.desc()).limit(limit).all()
        
        result = []
        for order in orders:
            book = db.query(Book).filter(Book.id == order.book_id).first()
            result.append({
                'id': order.id,
                'order_no': order.order_no,
                'price': order.price,
                'status': order.status,
                'created_at': order.created_at,
                'book_title': book.title if book else None,
                'book_cover': book.cover_image if book else None,
                'is_buyer': order.buyer_id == user_id,
                'is_seller': order.seller_id == user_id
            })
        
        return result
    
    def update_order_status(
        self,
        db: Session,
        order_id: int,
        user_id: int,
        new_status: OrderStatus
    ) -> tuple[bool, str]:
        order = db.query(Order).filter(Order.id == order_id).first()
        
        if not order:
            return False, "订单不存在"
        
        if order.buyer_id != user_id and order.seller_id != user_id:
            return False, "无权限操作此订单"
        
        valid_transitions = {
            OrderStatus.PENDING: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
            OrderStatus.CONFIRMED: [OrderStatus.IN_LOCKER, OrderStatus.CANCELLED],
            OrderStatus.IN_LOCKER: [OrderStatus.PICKED_UP],
            OrderStatus.PICKED_UP: [OrderStatus.COMPLETED],
        }
        
        if new_status not in valid_transitions.get(order.status, []):
            return False, f"无法从{order.status.value}转换到{new_status.value}"
        
        order.status = new_status
        
        if new_status == OrderStatus.CANCELLED:
            book = db.query(Book).filter(Book.id == order.book_id).first()
            if book:
                book.is_available = True
        
        db.commit()
        db.refresh(order)
        
        logger.info(f"订单状态更新: {order.order_no} -> {new_status.value}")
        
        return True, "订单状态已更新"
    
    def get_potential_orders_for_book(
        self,
        db: Session,
        book_id: int
    ) -> List[Dict[str, Any]]:
        book = db.query(Book).filter(Book.id == book_id).first()
        
        if not book:
            return []
        
        potential_buyers = matching_service.find_potential_buyers(db, book)
        
        result = []
        for buyer_info in potential_buyers:
            user = buyer_info['user']
            course = buyer_info['course']
            result.append({
                'user_id': user.id,
                'user_name': user.name,
                'user_major': user.major,
                'user_grade': user.grade,
                'course_name': course.name if course else None,
                'match_score': buyer_info['match_score'],
                'match_reasons': buyer_info['match_reasons']
            })
        
        return result


order_service = OrderService()
