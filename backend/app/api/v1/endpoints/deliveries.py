from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, DriftLocker, DriftLockerType, DeliveryCluster, UserDeliveryPreference, Order
from app.schemas.delivery import (
    DriftLockerCreate, DriftLockerUpdate, DriftLockerResponse,
    DeliveryClusterCreate, DeliveryClusterUpdate, DeliveryClusterResponse,
    UserDeliveryPreferenceCreate, UserDeliveryPreferenceUpdate, UserDeliveryPreferenceResponse,
    LockerAssignmentResult
)
from app.services.delivery_service import delivery_service
from app.api.deps import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/delivery", tags=["配送/漂流柜"])


@router.post("/lockers", response_model=DriftLockerResponse)
def create_drift_locker(
    locker_create: DriftLockerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        locker = delivery_service.create_drift_locker(
            db=db,
            locker_no=locker_create.locker_no,
            name=locker_create.name,
            locker_type=locker_create.locker_type,
            building=locker_create.building,
            floor=locker_create.floor,
            location_detail=locker_create.location_detail,
            total_boxes=locker_create.total_boxes,
            business_hours=locker_create.business_hours,
            contact_phone=locker_create.contact_phone
        )
        
        return locker
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f'创建漂流柜失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/lockers", response_model=List[DriftLockerResponse])
def get_lockers(
    locker_type: Optional[DriftLockerType] = None,
    building: Optional[str] = None,
    only_active: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        lockers = delivery_service.get_lockers_by_type(
            db=db,
            locker_type=locker_type,
            building=building,
            only_active=only_active
        )
        
        return lockers
    except Exception as e:
        logger.error(f'获取漂流柜列表失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/lockers/{locker_id}", response_model=DriftLockerResponse)
def get_locker_detail(
    locker_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        locker = db.query(DriftLocker).filter(
            DriftLocker.id == locker_id
        ).first()
        
        if not locker:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="漂流柜不存在"
            )
        
        return locker
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取漂流柜详情失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/clusters", response_model=DeliveryClusterResponse)
def create_delivery_cluster(
    cluster_create: DeliveryClusterCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        cluster = delivery_service.create_delivery_cluster(
            db=db,
            cluster_name=cluster_create.cluster_name,
            cluster_type=cluster_create.cluster_type,
            building=cluster_create.building,
            preferred_locker_id=cluster_create.preferred_locker_id,
            radius_meters=cluster_create.radius_meters
        )
        
        preferred_locker = None
        if cluster.preferred_locker_id:
            preferred_locker = db.query(DriftLocker).filter(
                DriftLocker.id == cluster.preferred_locker_id
            ).first()
        
        return {
            'id': cluster.id,
            'cluster_name': cluster.cluster_name,
            'cluster_type': cluster.cluster_type,
            'building': cluster.building,
            'preferred_locker_id': cluster.preferred_locker_id,
            'preferred_locker_name': preferred_locker.name if preferred_locker else None,
            'radius_meters': cluster.radius_meters,
            'is_active': cluster.is_active,
            'created_at': cluster.created_at
        }
    except Exception as e:
        logger.error(f'创建配送聚类失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/clusters")
def get_delivery_clusters(
    cluster_type: Optional[DriftLockerType] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        return delivery_service.get_delivery_clusters_with_stats(
            db=db,
            cluster_type=cluster_type
        )
    except Exception as e:
        logger.error(f'获取配送聚类列表失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/preferences", response_model=UserDeliveryPreferenceResponse)
def set_delivery_preference(
    pref_create: UserDeliveryPreferenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        pref = delivery_service.set_user_delivery_preference(
            db=db,
            user=current_user,
            cluster_id=pref_create.cluster_id,
            preferred_locker_id=pref_create.preferred_locker_id,
            preferred_building=pref_create.preferred_building,
            preferred_floor=pref_create.preferred_floor,
            contact_phone=pref_create.contact_phone
        )
        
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
            'preferred_building': pref.preferred_building,
            'preferred_floor': pref.preferred_floor,
            'contact_phone': pref.contact_phone,
            'is_available_for_delivery': pref.is_available_for_delivery,
            'created_at': pref.created_at,
            'updated_at': pref.updated_at
        }
    except Exception as e:
        logger.error(f'设置配送偏好失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/preferences/me", response_model=UserDeliveryPreferenceResponse)
def get_my_delivery_preference(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        pref = delivery_service.get_user_delivery_preference(
            db=db,
            user=current_user
        )
        
        if not pref:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="配送偏好未设置"
            )
        
        return pref
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取配送偏好失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/assign-locker/{order_id}", response_model=LockerAssignmentResult)
def assign_locker_for_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).first()
        
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="订单不存在"
            )
        
        buyer = db.query(User).filter(User.id == order.buyer_id).first()
        seller = db.query(User).filter(User.id == order.seller_id).first()
        
        if not buyer or not seller:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="订单用户信息不完整"
            )
        
        result = delivery_service.find_best_locker_for_order(
            db=db,
            order=order,
            buyer=buyer,
            seller=seller
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'分配储物柜失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/clusters/{cluster_id}/orders")
def get_cluster_orders(
    cluster_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    try:
        cluster = db.query(DeliveryCluster).filter(
            DeliveryCluster.id == cluster_id
        ).first()
        
        if not cluster:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="配送聚类不存在"
            )
        
        if cluster.preferred_locker_id:
            orders = db.query(Order).filter(
                Order.locker_id == cluster.preferred_locker_id,
                Order.status != '已取消'
            ).all()
        else:
            orders = []
        
        order_infos = []
        for order in orders:
            buyer = db.query(User).filter(User.id == order.buyer_id).first()
            seller = db.query(User).filter(User.id == order.seller_id).first()
            
            order_infos.append({
                'order_id': order.id,
                'order_no': order.order_no,
                'status': order.status.value if order.status else None,
                'buyer_name': buyer.name if buyer else None,
                'seller_name': seller.name if seller else None,
                'price': order.price,
                'pickup_code': order.pickup_code,
                'created_at': order.created_at
            })
        
        return {
            'cluster_id': cluster.id,
            'cluster_name': cluster.cluster_name,
            'locker_id': cluster.preferred_locker_id,
            'orders': order_infos,
            'orders_count': len(order_infos)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取聚类订单失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/types")
def get_delivery_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    return [
        {'type': 'LIBRARY', 'name': '图书馆', 'description': '图书馆内的漂流柜'},
        {'type': 'CANTEEN', 'name': '食堂', 'description': '食堂内的漂流柜'},
        {'type': 'DORMITORY', 'name': '宿舍楼', 'description': '宿舍楼内的漂流柜'},
        {'type': 'TEACHING_BUILDING', 'name': '教学楼', 'description': '教学楼内的漂流柜'}
    ]
