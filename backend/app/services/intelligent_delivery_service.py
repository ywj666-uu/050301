from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_, func, desc
from datetime import datetime, timedelta
import random
import string
from collections import defaultdict
from app.db.models import (
    User, DriftLocker, DriftLockerType,
    DeliveryCluster, UserDeliveryPreference,
    Order, OrderStatus, BookList, BookListItem
)
import logging

logger = logging.getLogger(__name__)


class IntelligentDeliveryService:
    
    def __init__(self):
        self.default_radius_meters = 500
        
        self.building_distances = defaultdict(lambda: defaultdict(lambda: 1000))
        
        self._init_building_distances()
        
        self.locker_priority_weights = {
            'same_building': 100,
            'same_cluster': 70,
            'adjacent_building': 50,
            'same_locker_type': 30,
            'any_available': 10
        }
    
    def _init_building_distances(self):
        campus_map = {
            '学生宿舍1号楼': {'学生宿舍2号楼': 100, '学生宿舍3号楼': 200, '学生宿舍4号楼': 300,
                            '第一食堂': 400, '第一教学楼': 800, '图书馆': 1200},
            '学生宿舍2号楼': {'学生宿舍1号楼': 100, '学生宿舍3号楼': 100, '学生宿舍4号楼': 200,
                            '第一食堂': 300, '第一教学楼': 700, '图书馆': 1100},
            '学生宿舍3号楼': {'学生宿舍1号楼': 200, '学生宿舍2号楼': 100, '学生宿舍4号楼': 100,
                            '第一食堂': 200, '第一教学楼': 600, '图书馆': 1000},
            '学生宿舍4号楼': {'学生宿舍1号楼': 300, '学生宿舍2号楼': 200, '学生宿舍3号楼': 100,
                            '第一食堂': 100, '第一教学楼': 500, '图书馆': 900},
            '第一食堂': {'学生宿舍1号楼': 400, '学生宿舍2号楼': 300, '学生宿舍3号楼': 200,
                       '学生宿舍4号楼': 100, '第一教学楼': 400, '图书馆': 800},
            '第一教学楼': {'学生宿舍1号楼': 800, '学生宿舍2号楼': 700, '学生宿舍3号楼': 600,
                         '学生宿舍4号楼': 500, '第一食堂': 400, '图书馆': 400},
            '图书馆': {'学生宿舍1号楼': 1200, '学生宿舍2号楼': 1100, '学生宿舍3号楼': 1000,
                      '学生宿舍4号楼': 900, '第一食堂': 800, '第一教学楼': 400},
        }
        
        for building1, neighbors in campus_map.items():
            for building2, distance in neighbors.items():
                self.building_distances[building1][building2] = distance
                self.building_distances[building2][building1] = distance
    
    def calculate_delivery_strategy(
        self,
        db: Session,
        buyer: User,
        seller: User,
        order_type: str = 'normal'
    ) -> Dict[str, Any]:
        buyer_pref = self.get_user_delivery_preference(db, buyer)
        seller_pref = self.get_user_delivery_preference(db, seller)
        
        buyer_building = buyer_pref.get('preferred_building') if buyer_pref else None
        seller_building = seller_pref.get('preferred_building') if seller_pref else None
        
        building_match_score = self._calculate_building_match_score(
            buyer_building=buyer_building,
            seller_building=seller_building
        )
        
        locker_candidates = self._evaluate_locker_candidates(
            db=db,
            buyer=buyer,
            seller=seller,
            buyer_pref=buyer_pref,
            seller_pref=seller_pref
        )
        
        best_locker = self._select_optimal_locker(locker_candidates)
        
        aggregation_potential = self._calculate_aggregation_potential(
            db=db,
            locker=best_locker.get('locker') if best_locker else None,
            buyer=buyer,
            seller=seller
        )
        
        delivery_cluster = self._find_or_create_delivery_cluster(
            db=db,
            building=buyer_building or seller_building,
            locker=best_locker.get('locker') if best_locker else None
        )
        
        strategy = {
            'success': bool(best_locker),
            'building_match_score': building_match_score,
            'buyer_building': buyer_building,
            'seller_building': seller_building,
            'optimal_locker': self._format_locker_info(best_locker) if best_locker else None,
            'locker_candidates_count': len(locker_candidates),
            'all_candidates': [
                self._format_locker_info(c) for c in locker_candidates[:5]
            ],
            'aggregation_potential': aggregation_potential,
            'delivery_cluster': delivery_cluster,
            'recommendations': self._generate_delivery_recommendations(
                building_match_score=building_match_score,
                best_locker=best_locker,
                aggregation_potential=aggregation_potential
            )
        }
        
        logger.info(
            f"配送策略计算: 买家{buyer.id}(建筑:{buyer_building}) -> "
            f"卖家{seller.id}(建筑:{seller_building}) -> "
            f"匹配分数:{building_match_score:.2f}"
        )
        
        return strategy
    
    def _calculate_building_match_score(
        self,
        buyer_building: Optional[str],
        seller_building: Optional[str]
    ) -> float:
        if not buyer_building or not seller_building:
            return 0.3
        
        if buyer_building == seller_building:
            return 1.0
        
        distance = self.building_distances[buyer_building][seller_building]
        
        if distance <= 100:
            return 0.9
        elif distance <= 200:
            return 0.7
        elif distance <= 400:
            return 0.5
        elif distance <= 800:
            return 0.3
        else:
            return 0.1
    
    def _evaluate_locker_candidates(
        self,
        db: Session,
        buyer: User,
        seller: User,
        buyer_pref: Optional[Dict[str, Any]],
        seller_pref: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        candidates = []
        
        active_lockers = db.query(DriftLocker).filter(
            DriftLocker.is_active == True,
            DriftLocker.available_boxes > 0
        ).all()
        
        for locker in active_lockers:
            score_details = self._calculate_locker_score(
                locker=locker,
                buyer=buyer,
                seller=seller,
                buyer_pref=buyer_pref,
                seller_pref=seller_pref
            )
            
            if score_details['total_score'] > 0:
                candidates.append({
                    'locker': locker,
                    **score_details
                })
        
        candidates.sort(key=lambda x: x['total_score'], reverse=True)
        
        return candidates
    
    def _calculate_locker_score(
        self,
        locker: DriftLocker,
        buyer: User,
        seller: User,
        buyer_pref: Optional[Dict[str, Any]],
        seller_pref: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        total_score = 0.0
        max_score = 0.0
        score_breakdown = {}
        
        if buyer_pref and buyer_pref.get('preferred_locker_id') == locker.id:
            score = self.locker_priority_weights['same_building']
            total_score += score
            score_breakdown['buyer_preferred_locker'] = score
        max_score += self.locker_priority_weights['same_building']
        
        if seller_pref and seller_pref.get('preferred_locker_id') == locker.id:
            score = self.locker_priority_weights['same_cluster']
            total_score += score
            score_breakdown['seller_preferred_locker'] = score
        max_score += self.locker_priority_weights['same_cluster']
        
        if buyer_pref and buyer_pref.get('preferred_building') == locker.building:
            score = self.locker_priority_weights['adjacent_building']
            total_score += score
            score_breakdown['buyer_same_building'] = score
        max_score += self.locker_priority_weights['adjacent_building']
        
        if seller_pref and seller_pref.get('preferred_building') == locker.building:
            score = self.locker_priority_weights['same_locker_type']
            total_score += score
            score_breakdown['seller_same_building'] = score
        max_score += self.locker_priority_weights['same_locker_type']
        
        availability_bonus = min(locker.available_boxes * 2, 20)
        total_score += availability_bonus
        score_breakdown['availability'] = availability_bonus
        max_score += 20
        
        normalized_score = total_score / max_score if max_score > 0 else 0.1
        
        return {
            'total_score': normalized_score,
            'raw_score': total_score,
            'max_score': max_score,
            'score_breakdown': score_breakdown
        }
    
    def _select_optimal_locker(
        self,
        candidates: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        if not candidates:
            return None
        
        top_candidates = candidates[:3]
        
        if len(top_candidates) > 1:
            top_score = top_candidates[0]['total_score']
            second_score = top_candidates[1]['total_score']
            
            if abs(top_score - second_score) < 0.05:
                best_candidate = random.choices(
                    top_candidates[:2],
                    weights=[0.6, 0.4]
                )[0]
            else:
                best_candidate = top_candidates[0]
        else:
            best_candidate = top_candidates[0]
        
        return best_candidate
    
    def _calculate_aggregation_potential(
        self,
        db: Session,
        locker: Optional[DriftLocker],
        buyer: User,
        seller: User
    ) -> Dict[str, Any]:
        if not locker:
            return {
                'has_aggregation_potential': False,
                'pending_orders_at_locker': 0,
                'same_building_orders': 0,
                'recommended_action': '无聚合机会'
            }
        
        pending_orders = db.query(Order).filter(
            Order.locker_id == locker.id,
            Order.status.in_([OrderStatus.PENDING, OrderStatus.CONFIRMED])
        ).count()
        
        same_building_orders = 0
        if locker.building:
            same_building_lockers = db.query(DriftLocker).filter(
                DriftLocker.building == locker.building,
                DriftLocker.is_active == True
            ).all()
            
            locker_ids = [l.id for l in same_building_lockers]
            
            same_building_orders = db.query(Order).filter(
                Order.locker_id.in_(locker_ids),
                Order.status.in_([OrderStatus.PENDING, OrderStatus.CONFIRMED])
            ).count()
        
        has_potential = pending_orders >= 2 or same_building_orders >= 3
        
        if has_potential:
            if pending_orders >= 5:
                action = '建议立即聚合配送'
            elif pending_orders >= 3:
                action = '建议监控，待订单增加后聚合'
            else:
                action = '有聚合潜力，继续观察'
        else:
            action = '当前订单量不足，暂不建议聚合'
        
        return {
            'has_aggregation_potential': has_potential,
            'pending_orders_at_locker': pending_orders,
            'same_building_orders': same_building_orders,
            'locker_capacity': locker.total_boxes,
            'locker_available': locker.available_boxes,
            'recommended_action': action,
            'aggregation_threshold_reached': pending_orders >= 3,
            'estimated_waiting_minutes': self._estimate_aggregation_wait_time(pending_orders)
        }
    
    def _estimate_aggregation_wait_time(self, current_orders: int) -> int:
        if current_orders >= 5:
            return 0
        elif current_orders >= 3:
            return 30
        elif current_orders >= 1:
            return 60
        else:
            return 120
    
    def _find_or_create_delivery_cluster(
        self,
        db: Session,
        building: Optional[str],
        locker: Optional[DriftLocker]
    ) -> Optional[Dict[str, Any]]:
        if not building and not locker:
            return None
        
        cluster = None
        
        if building:
            cluster = db.query(DeliveryCluster).filter(
                DeliveryCluster.building == building,
                DeliveryCluster.is_active == True
            ).first()
        
        if not cluster and locker:
            cluster = db.query(DeliveryCluster).filter(
                DeliveryCluster.preferred_locker_id == locker.id,
                DeliveryCluster.is_active == True
            ).first()
        
        if not cluster and building:
            return {
                'should_create': True,
                'suggested_name': f'{building}配送聚类',
                'building': building,
                'suggested_locker_id': locker.id if locker else None
            }
        
        if cluster:
            users_count = db.query(UserDeliveryPreference).filter(
                UserDeliveryPreference.cluster_id == cluster.id
            ).count()
            
            preferred_locker = None
            if cluster.preferred_locker_id:
                preferred_locker = db.query(DriftLocker).filter(
                    DriftLocker.id == cluster.preferred_locker_id
                ).first()
            
            return {
                'should_create': False,
                'cluster_id': cluster.id,
                'cluster_name': cluster.cluster_name,
                'building': cluster.building,
                'preferred_locker_id': cluster.preferred_locker_id,
                'preferred_locker_name': preferred_locker.name if preferred_locker else None,
                'users_count': users_count
            }
        
        return None
    
    def _format_locker_info(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        if not candidate or not candidate.get('locker'):
            return None
        
        locker = candidate['locker']
        
        return {
            'locker_id': locker.id,
            'locker_no': locker.locker_no,
            'locker_name': locker.name,
            'locker_type': locker.locker_type.value if locker.locker_type else None,
            'building': locker.building,
            'floor': locker.floor,
            'location_detail': locker.location_detail,
            'available_boxes': locker.available_boxes,
            'total_boxes': locker.total_boxes,
            'business_hours': locker.business_hours,
            'score': candidate.get('total_score'),
            'score_breakdown': candidate.get('score_breakdown')
        }
    
    def _generate_delivery_recommendations(
        self,
        building_match_score: float,
        best_locker: Optional[Dict[str, Any]],
        aggregation_potential: Dict[str, Any]
    ) -> List[str]:
        recommendations = []
        
        if building_match_score >= 0.9:
            recommendations.append('买卖双方建筑完全匹配，建议使用同一漂流柜')
        elif building_match_score >= 0.7:
            recommendations.append('买卖双方建筑相邻，建议使用中间位置的漂流柜')
        elif building_match_score >= 0.5:
            recommendations.append('建筑距离适中，可选择任意一方附近的漂流柜')
        else:
            recommendations.append('建筑距离较远，建议选择图书馆或食堂等公共区域')
        
        if best_locker:
            locker = best_locker.get('locker')
            if locker:
                recommendations.append(f'推荐使用漂流柜: {locker.name} ({locker.building})')
        
        if aggregation_potential.get('has_aggregation_potential'):
            pending = aggregation_potential.get('pending_orders_at_locker', 0)
            if pending >= 5:
                recommendations.append('该漂流柜已有较多待配送订单，建议立即聚合配送')
            elif pending >= 3:
                recommendations.append('该漂流柜已有一定订单量，建议监控等待聚合')
        
        return recommendations
    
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
            'is_available_for_delivery': pref.is_available_for_delivery
        }
    
    def create_aggregated_delivery_task(
        self,
        db: Session,
        locker_id: int,
        orders: List[Order]
    ) -> Dict[str, Any]:
        locker = db.query(DriftLocker).filter(DriftLocker.id == locker_id).first()
        
        if not locker:
            return {
                'success': False,
                'message': '漂流柜不存在'
            }
        
        if len(orders) < 2:
            return {
                'success': False,
                'message': '至少需要2个订单才能聚合配送'
            }
        
        task = {
            'locker_id': locker.id,
            'locker_name': locker.name,
            'locker_no': locker.locker_no,
            'building': locker.building,
            'orders_count': len(orders),
            'orders': [],
            'created_at': datetime.utcnow(),
            'estimated_completion': datetime.utcnow() + timedelta(hours=2)
        }
        
        for order in orders:
            buyer = db.query(User).filter(User.id == order.buyer_id).first()
            seller = db.query(User).filter(User.id == order.seller_id).first()
            
            task['orders'].append({
                'order_id': order.id,
                'order_no': order.order_no,
                'buyer_name': buyer.name if buyer else None,
                'seller_name': seller.name if seller else None,
                'price': order.price,
                'status': order.status.value if order.status else None
            })
        
        logger.info(f'创建聚合配送任务: 漂流柜{locker.id}, 订单数{len(orders)}')
        
        return {
            'success': True,
            'message': f'成功创建聚合配送任务，包含{len(orders)}个订单',
            'delivery_task': task
        }
    
    def get_building_distance(
        self,
        building1: str,
        building2: str
    ) -> int:
        if building1 == building2:
            return 0
        
        return self.building_distances[building1][building2]
    
    def list_all_buildings(self) -> List[str]:
        buildings = set()
        for building1, neighbors in self.building_distances.items():
            buildings.add(building1)
            for building2 in neighbors:
                buildings.add(building2)
        return sorted(list(buildings))


intelligent_delivery_service = IntelligentDeliveryService()
