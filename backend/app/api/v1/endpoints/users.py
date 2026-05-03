from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User
from app.schemas.user import UserCreate, UserUpdate, UserResponse, Token
from app.core.security import create_access_token, get_password_hash
from app.api.deps import get_current_user

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.post("/login", response_model=Token)
def login(
    code: str,
    db: Session = Depends(get_db)
) -> Any:
    mock_openid = f"wx_{code[:10]}"
    
    user = db.query(User).filter(User.openid == mock_openid).first()
    
    if not user:
        user = User(
            openid=mock_openid,
            name=f"微信用户_{mock_openid[-6:]}"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    
    access_token = create_access_token(subject=str(user.id))
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.from_orm(user)
    )


@router.get("/me", response_model=UserResponse)
def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Any:
    return current_user


@router.put("/me", response_model=UserResponse)
def update_current_user(
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    update_data = user_update.dict(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(current_user, key, value)
    
    db.commit()
    db.refresh(current_user)
    
    return current_user


@router.get("/{user_id}", response_model=UserResponse)
def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    return user
