import random
import string
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.db.models import Locker, Order, OrderStatus
from app.core.config import settings
import logging
import httpx

logger = logging.getLogger(__name__)


class LockerService:
    
    CODE_LENGTH = 6
    CODE_EXPIRY_HOURS = 48
    
    def __init__(self):
        self.locker_api_base = settings.LOCKER_API_BASE_URL
    
    async def get_available_lockers(self, db: Session) -> list:
        lockers = db.query(Locker).filter(
            Locker.is_active == True,
            Locker.available_boxes > 0
        ).all()
        
        return [
            {
                'id': locker.id,
                'locker_no': locker.locker_no,
                'location': locker.location,
                'building': locker.building,
                'available_boxes': locker.available_boxes,
                'total_boxes': locker.total_boxes
            }
            for locker in lockers
        ]
    
    async def assign_locker(
        self,
        db: Session,
        order: Order,
        locker_id: int
    ) -> Dict[str, Any]:
        locker = db.query(Locker).filter(Locker.id == locker_id).first()
        
        if not locker:
            return {
                'success': False,
                'message': '快递柜不存在'
            }
        
        if locker.available_boxes <= 0:
            return {
                'success': False,
                'message': '该快递柜暂无可用格口'
            }
        
        pickup_code = self._generate_verification_code()
        dropoff_code = self._generate_verification_code()
        
        order.locker_id = locker_id
        order.pickup_code = pickup_code
        order.seller_dropoff_code = dropoff_code
        order.status = OrderStatus.CONFIRMED
        
        locker.available_boxes -= 1
        
        db.commit()
        db.refresh(order)
        db.refresh(locker)
        
        logger.info(
            f"分配快递柜: 订单{order.order_no}, "
            f"快递柜{locker.locker_no}, "
            f"取件码{pickup_code}, 存件码{dropoff_code}"
        )
        
        return {
            'success': True,
            'message': '快递柜分配成功',
            'locker': {
                'id': locker.id,
                'locker_no': locker.locker_no,
                'location': locker.location,
                'building': locker.building
            },
            'seller_dropoff_code': dropoff_code,
            'pickup_code': pickup_code,
            'expires_at': datetime.utcnow() + timedelta(hours=self.CODE_EXPIRY_HOURS)
        }
    
    async def seller_dropoff(
        self,
        db: Session,
        order: Order,
        verification_code: str
    ) -> Dict[str, Any]:
        if order.status != OrderStatus.CONFIRMED:
            return {
                'success': False,
                'message': '订单状态不正确'
            }
        
        if order.seller_dropoff_code != verification_code:
            return {
                'success': False,
                'message': '存件码错误'
            }
        
        order.status = OrderStatus.IN_LOCKER
        order.seller_dropped_at = datetime.utcnow()
        
        db.commit()
        db.refresh(order)
        
        logger.info(f"卖家存件成功: 订单{order.order_no}")
        
        return {
            'success': True,
            'message': '存件成功，请通知买家取件',
            'order_status': OrderStatus.IN_LOCKER.value
        }
    
    async def buyer_pickup(
        self,
        db: Session,
        order: Order,
        verification_code: str
    ) -> Dict[str, Any]:
        if order.status != OrderStatus.IN_LOCKER:
            return {
                'success': False,
                'message': '订单状态不正确，书籍尚未入柜'
            }
        
        if order.pickup_code != verification_code:
            return {
                'success': False,
                'message': '取件码错误'
            }
        
        order.status = OrderStatus.PICKED_UP
        order.buyer_picked_at = datetime.utcnow()
        
        if order.locker_id:
            locker = db.query(Locker).filter(Locker.id == order.locker_id).first()
            if locker:
                locker.available_boxes += 1
        
        db.commit()
        db.refresh(order)
        
        logger.info(f"买家取件成功: 订单{order.order_no}")
        
        return {
            'success': True,
            'message': '取件成功，交易已完成',
            'order_status': OrderStatus.PICKED_UP.value
        }
    
    async def get_locker_status(
        self,
        db: Session,
        locker_id: int
    ) -> Optional[Dict[str, Any]]:
        locker = db.query(Locker).filter(Locker.id == locker_id).first()
        
        if not locker:
            return None
        
        return {
            'id': locker.id,
            'locker_no': locker.locker_no,
            'location': locker.location,
            'building': locker.building,
            'total_boxes': locker.total_boxes,
            'available_boxes': locker.available_boxes,
            'is_active': locker.is_active,
            'status': '正常' if locker.is_active else '停用'
        }
    
    async def cancel_locker_assignment(
        self,
        db: Session,
        order: Order
    ) -> Dict[str, Any]:
        if order.locker_id and order.status in [OrderStatus.CONFIRMED, OrderStatus.IN_LOCKER]:
            locker = db.query(Locker).filter(Locker.id == order.locker_id).first()
            if locker:
                locker.available_boxes += 1
                db.commit()
            
            order.locker_id = None
            order.pickup_code = None
            order.seller_dropoff_code = None
            
            db.commit()
            
            logger.info(f"取消快递柜分配: 订单{order.order_no}")
            
            return {
                'success': True,
                'message': '已取消快递柜分配'
            }
        
        return {
            'success': False,
            'message': '订单无需取消快递柜'
        }
    
    def _generate_verification_code(self) -> str:
        return ''.join(random.choices(string.digits, k=self.CODE_LENGTH))
    
    async def _call_locker_api(
        self,
        endpoint: str,
        method: str = "POST",
        data: dict = None
    ) -> Dict[str, Any]:
        url = f"{self.locker_api_base}{endpoint}"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                if method.upper() == "GET":
                    response = await client.get(url, params=data or {})
                else:
                    response = await client.post(url, json=data or {})
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"快递柜API调用失败: {response.status_code}")
                    return {'success': False, 'message': '快递柜服务暂时不可用'}
        
        except Exception as e:
            logger.error(f"调用快递柜API异常: {str(e)}")
            return {'success': False, 'message': '网络连接失败'}


locker_service = LockerService()
