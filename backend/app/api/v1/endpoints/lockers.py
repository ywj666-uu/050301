from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User, Locker
from app.schemas.locker import (
    LockerCreate, LockerUpdate, LockerResponse,
    LockerStatusResponse
)
from app.services.locker_service import locker_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/lockers", tags=["快递柜管理"])


@router.post("/", response_model=LockerResponse)
def create_locker(
    locker_create: LockerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    existing_locker = db.query(Locker).filter(
        Locker.locker_no == locker_create.locker_no
    ).first()
    
    if existing_locker:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="快递柜编号已存在"
        )
    
    locker = Locker(
        locker_no=locker_create.locker_no,
        location=locker_create.location,
        building=locker_create.building,
        total_boxes=locker_create.total_boxes,
        available_boxes=locker_create.available_boxes
    )
    
    db.add(locker)
    db.commit()
    db.refresh(locker)
    
    return locker


@router.get("/", response_model=List[LockerResponse])
async def list_lockers(
    available_only: bool = False,
    building: Optional[str] = None,
    db: Session = Depends(get_db)
) -> Any:
    if available_only:
        lockers = await locker_service.get_available_lockers(db)
        return lockers
    
    query = db.query(Locker).filter(Locker.is_active == True)
    
    if building:
        query = query.filter(Locker.building == building)
    
    lockers = query.all()
    
    return lockers


@router.get("/{locker_id}", response_model=LockerStatusResponse)
async def get_locker_status(
    locker_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    status_info = await locker_service.get_locker_status(db, locker_id)
    
    if not status_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="快递柜不存在"
        )
    
    return status_info


@router.put("/{locker_id}", response_model=LockerResponse)
def update_locker(
    locker_id: int,
    locker_update: LockerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    locker = db.query(Locker).filter(Locker.id == locker_id).first()
    
    if not locker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="快递柜不存在"
        )
    
    update_data = locker_update.dict(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(locker, key, value)
    
    db.commit()
    db.refresh(locker)
    
    return locker


@router.delete("/{locker_id}")
def delete_locker(
    locker_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    locker = db.query(Locker).filter(Locker.id == locker_id).first()
    
    if not locker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="快递柜不存在"
        )
    
    locker.is_active = False
    db.commit()
    
    return {"message": "快递柜已停用"}


@router.get("/buildings/list")
def list_locker_buildings(
    db: Session = Depends(get_db)
) -> Any:
    buildings = db.query(Locker.building).filter(
        Locker.is_active == True,
        Locker.building.isnot(None)
    ).distinct().all()
    
    return {
        "buildings": [b[0] for b in buildings if b[0]]
    }
