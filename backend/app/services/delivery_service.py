from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timedelta
import random
import string
from app.db.models import (
    User, DriftLocker, DriftLockerType,
    DeliveryCluster, UserDeliveryPreference,
    Order, OrderStatus, BookList, BookListItem
)
import logging

logger = logging.getLogger(__name__)


class DeliveryService:
    
    def __init__(self):
        self.default_radius_meters = 500
    
    def create_drift_locker(
        self,
        db: Session,
        locker_no: str,
        name: str,
        locker_type: DriftLockerType,
        building: Optional[str] = None,
        floor: Optional[int] = None,
        location_detail: Optional[str] = None,
        total_boxes: int = 50,
        business_hours: Optional[str] = None,
        contact_phone: Optional[str] = None
    ) -> DriftLocker:
        existing = db.query(DriftLocker).filter(
            DriftLocker.locker_no == locker_no
        ).first()
        
        if existing:
            raise ValueError('储物柜编号已存在')
        
        locker = DriftLocker(
            locker_no=locker_no,
            name=name,
            locker_type=locker_type,
            building=building,
            floor=floor,
            location_detail=location_detail,
            total_boxes=total_boxes,
            available_boxes=total_boxes,
            business_hours=business_hours,
            contact_phone=contact_phone
        )
        
        db.add(locker)
        db.commit()
        db.refresh(locker)
        
        logger.info(f'创建漂流柜: {locker_no} - {name}')
        
        return locker
    
    def get_lockers_by_type(
        self,
        db: Session,
        locker_type: Optional[DriftLockerType] = None,
        building: Optional[str] = None,
        only_active: bool = True
    ) -> List[DriftLocker]:
        query = db.query(DriftLocker)
        
        if locker_type:
            query = query.filter(DriftLocker.locker_type == locker_type)
        
        if building:
            query = query.filter(DriftLocker.building == building)
        
        if only_active:
            query = query.filter(DriftLocker.is_active == True)
        
        return query.order_by(DriftLocker.locker_no).all()
    
    def create_delivery_cluster(
        self,
        db: Session,
        cluster_name: str,
        cluster_type: DriftLockerType,
        building: Optional[str] = None,
        preferred_locker_id: Optional[int] = None,
        radius_meters: int = 500
    ) -> DeliveryCluster:
        cluster = DeliveryCluster(
            cluster_name=cluster_name,
            cluster_type=cluster_type,
            building=building,
            preferred_locker_id=preferred_locker_id,
            radius_meters=radius_meters
        )
        
        db.add(cluster)
        db.commit()
        db.refresh(cluster)
        
        logger.info(f'创建配送聚类: {cluster_name}')
        
        return cluster
    
    def set_user_delivery_preference(
        self,
        db: Session,
        user: User,
        cluster_id: Optional[int] = None,
        preferred_locker_id: Optional[int] = None,
        preferred_building: Optional[str] = None,
        preferred_floor: Optional[int] = None,
        contact_phone: Optional[str] = None
    ) -> UserDeliveryPreference:
        existing = db.query(UserDeliveryPreference).filter(
            UserDeliveryPreference.user_id == user.id
        ).first()
        
        if existing:
            if cluster_id is not None:
                existing.cluster_id = cluster_id
            if preferred_locker_id is not None:
                existing.preferred_locker_id = preferred_locker_id
            if preferred_building is not None:
                existing.preferred_building = preferred_building
            if preferred_floor is not None:
                existing.preferred_floor = preferred_floor
            if contact_phone is not None:
                existing.contact_phone = contact_phone
            
            pref = existing
        else:
            pref = UserDeliveryPreference(
                user_id=user.id,
                cluster_id=cluster_id,
                preferred_locker_id=preferred_locker_id,
                preferred_building=preferred_building,
                preferred_floor=preferred_floor,
                contact_phone=contact_phone
            )
            db.add(pref)
        
        db.commit()
        db.refresh(pref)
        
        logger.info(f'设置用户 {user.id} 的配送偏好')
        
        return pref
    
    def get_user_delivery_preference(
        self,
        db: Session,
        user: User
    ) -> Optional[Dict[str, Any]]:
        pref = db.query(UserDeliveryPreference).filter(
            UserDeliveryPreference.user_id == user.id
        ).first()
        
        if not pref:
            return None
        
        cluster = None
        if pref.cluster_id:
            cluster = db.query(DeliveryCluster).filter(
                DeliveryCluster.id == pref.cluster_id
            ).first()
        
        locker = None
        if pref.preferred_locker_id:
            locker = db.query(DriftLocker).filter(
                DriftLocker.id == pref.preferred_locker_id
            ).first()
        
        return {
            'id': pref.id,
            'user_id': pref.user_id,
            'cluster_id': pref.cluster_id,
            'cluster_name': cluster.cluster_name if cluster else None,
            'preferred_locker_id': pref.preferred_locker_id,
            'preferred_locker_name': locker.name if locker else None,
            'preferred_locker_no': locker.locker_no if locker else None,
            'preferred_building': pref.preferred_building,
            'preferred_floor': pref.preferred_floor,
            'contact_phone': pref.contact_phone,
            'is_available_for_delivery': pref.is_available_for_delivery,
            'created_at': pref.created_at,
            'updated_at': pref.updated_at
        }
    
    def find_best_locker_for_order(
        self,
        db: Session,
        order: Order,
        buyer: User,
        seller: User
    ) -> Dict[str, Any]:
        buyer_pref = self.get_user_delivery_preference(db, buyer)
        seller_pref = self.get_user_delivery_preference(db, seller)
        
        candidate_lockers = []
        
        if buyer_pref and buyer_pref.get('preferred_locker_id'):
            locker = db.query(DriftLocker).filter(
                DriftLocker.id == buyer_pref['preferred_locker_id'],
                DriftLocker.is_active == True,
                DriftLocker.available_boxes > 0
            ).first()
            
            if locker:
                candidate_lockers.append({
                    'locker': locker,
                    'score': 100,
                    'reason': '买家首选储物柜'
                })
        
        if seller_pref and seller_pref.get('preferred_locker_id'):
            locker = db.query(DriftLocker).filter(
                DriftLocker.id == seller_pref['preferred_locker_id'],
                DriftLocker.is_active == True,
                DriftLocker.available_boxes > 0
            ).first()
            
            if locker and not any(c['locker'].id == locker.id for c in candidate_lockers):
                candidate_lockers.append({
                    'locker': locker,
                    'score': 80,
                    'reason': '卖家首选储物柜'
                })
        
        if not candidate_lockers:
            building = None
            if buyer_pref:
                building = buyer_pref.get('preferred_building')
            if not building and seller_pref:
                building = seller_pref.get('preferred_building')
            
            if building:
                lockers = db.query(DriftLocker).filter(
                    DriftLocker.building == building,
                    DriftLocker.is_active == True,
                    DriftLocker.available_boxes > 0
                ).all()
                
                for locker in lockers:
                    candidate_lockers.append({
                        'locker': locker,
                        'score': 70,
                        'reason': f'同一建筑: {building}'
                    })
        
        if not candidate_lockers:
            lockers = db.query(DriftLocker).filter(
                DriftLocker.is_active == True,
                DriftLocker.available_boxes > 0
            ).limit(5).all()
            
            for locker in lockers:
                candidate_lockers.append({
                    'locker': locker,
                    'score': 50,
                    'reason': '可用储物柜'
                })
        
        if not candidate_lockers:
            return {
                'success': False,
                'message': '暂无可用储物柜'
            }
        
        candidate_lockers.sort(key=lambda x: x['score'], reverse=True)
        best = candidate_lockers[0]
        
        box_number = self._generate_box_number()
        verification_code = self._generate_verification_code()
        
        return {
            'success': True,
            'locker_id': best['locker'].id,
            'locker_name': best['locker'].name,
            'locker_no': best['locker'].locker_no,
            'locker_type': best['locker'].locker_type.value if best['locker'].locker_type else None,
            'building': best['locker'].building,
            'floor': best['locker'].floor,
            'location_detail': best['locker'].location_detail,
            'box_number': box_number,
            'verification_code': verification_code,
            'match_reason': best['reason']
        }
    
    def get_delivery_clusters_with_stats(
        self,
        db: Session,
        cluster_type: Optional[DriftLockerType] = None
    ) -> List[Dict[str, Any]]:
        query = db.query(DeliveryCluster).filter(
            DeliveryCluster.is_active == True
        )
        
        if cluster_type:
            query = query.filter(DeliveryCluster.cluster_type == cluster_type)
        
        clusters = query.all()
        
        results = []
        for cluster in clusters:
            users_count = db.query(UserDeliveryPreference).filter(
                UserDeliveryPreference.cluster_id == cluster.id
            ).count()
            
            orders_count = db.query(Order).filter(
                Order.locker_id == cluster.preferred_locker_id,
                Order.status != OrderStatus.CANCELLED
            ).count()
            
            preferred_locker = None
            if cluster.preferred_locker_id:
                preferred_locker = db.query(DriftLocker).filter(
                    DriftLocker.id == cluster.preferred_locker_id
                ).first()
            
            results.append({
                'cluster_id': cluster.id,
                'cluster_name': cluster.cluster_name,
                'cluster_type': cluster.cluster_type.value if cluster.cluster_type else None,
                'building': cluster.building,
                'preferred_locker_id': cluster.preferred_locker_id,
                'preferred_locker_name': preferred_locker.name if preferred_locker else None,
                'preferred_locker_no': preferred_locker.locker_no if preferred_locker else None,
                'radius_meters': cluster.radius_meters,
                'users_count': users_count,
                'orders_count': orders_count
            })
        
        return results
    
    def cluster_orders_by_building(
        self,
        db: Session,
        orders: List[Order]
    ) -> Dict[str, List[Dict[str, Any]]]:
        clusters = {}
        
        for order in orders:
            if order.locker_id:
                locker = db.query(DriftLocker).filter(
                    DriftLocker.id == order.locker_id
                ).first()
                
                if locker:
                    building = locker.building or '未知建筑'
                    locker_type = locker.locker_type.value if locker.locker_type else '其他'
                    
                    key = f'{locker_type}_{building}'
                    
                    if key not in clusters:
                        clusters[key] = {
                            'locker_type': locker_type,
                            'building': building,
                            'locker_name': locker.name,
                            'locker_no': locker.locker_no,
                            'orders': []
                        }
                    
                    buyer = db.query(User).filter(User.id == order.buyer_id).first()
                    seller = db.query(User).filter(User.id == order.seller_id).first()
                    
                    clusters[key]['orders'].append({
                        'order_id': order.id,
                        'order_no': order.order_no,
                        'status': order.status.value,
                        'buyer_name': buyer.name if buyer else None,
                        'seller_name': seller.name if seller else None,
                        'price': order.price,
                        'pickup_code': order.pickup_code,
                        'created_at': order.created_at
                    })
        
        return clusters
    
    def _generate_box_number(self) -> str:
        return f'A{random.randint(1, 50):02d}'
    
    def _generate_verification_code(self) -> str:
        return ''.join(random.choices(string.digits, k=6))


delivery_service = DeliveryService()
