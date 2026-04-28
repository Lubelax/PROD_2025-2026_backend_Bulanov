from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app import schemas, models, crud, auth_utils
import uuid

router = APIRouter()

@router.get(
    "/users",
    response_model=schemas.UserListResponse,
    summary="Список всех пользователей"
)
async def get_users_list(
    page: int = Query(0, ge=0, description="Номер страницы (0-based)"),
    size: int = Query(20, ge=1, le=100, description="Размер страницы (1-100)"),
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    skip = page * size
    users = db.query(models.User).order_by(models.User.created_at.asc()).offset(skip).limit(size).all()
    total = db.query(models.User).count()
    items = []
    for user in users:
        items.append({
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "age": user.age,
            "region": user.region,
            "gender": user.gender,
            "marital_status": user.marital_status,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at,
            "updated_at": user.updated_at
        })
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size
    }


@router.put(
    "/users/me",
    response_model=schemas.UserResponse,
    summary="Обновить свой профиль"
)
async def update_current_user_profile(
    update_data: schemas.UserUpdate,
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    user_id = uuid.UUID(current_user["user_id"])
    user = crud.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Пользователь деактивирован"
        )
    updated_user = crud.update_user(db, user, update_data.dict())
    return {
        "id": updated_user.id,
        "email": updated_user.email,
        "full_name": updated_user.full_name,
        "age": updated_user.age,
        "region": updated_user.region,
        "gender": updated_user.gender,
        "marital_status": updated_user.marital_status,
        "role": updated_user.role,
        "is_active": updated_user.is_active,
        "created_at": updated_user.created_at,
        "updated_at": updated_user.updated_at
    }

@router.get(
    "/users/{user_id}",
    response_model=schemas.UserResponse,
    summary="Получить профиль пользователя по ID"
)
async def get_user_by_id(
    user_id: uuid.UUID,
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    if not auth_utils.check_user_permissions(current_user, str(user_id)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )
    user = crud.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "age": user.age,
        "region": user.region,
        "gender": user.gender,
        "marital_status": user.marital_status,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }

@router.put(
    "/users/{user_id}",
    response_model=schemas.UserResponse,
    summary="Обновить профиль пользователя по ID"
)
async def update_user_by_id(
    user_id: uuid.UUID,
    update_data: schemas.UserUpdate,
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    if not auth_utils.check_user_permissions(current_user, str(user_id)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )
    user = crud.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    if current_user["role"] == "USER":
        update_dict = update_data.dict()
        if "role" in update_dict:
            del update_dict["role"]
        if "is_active" in update_dict:
            del update_dict["is_active"]
    else:
        update_dict = update_data.dict()
    updated_user = crud.update_user(db, user, update_dict)
    return {
        "id": updated_user.id,
        "email": updated_user.email,
        "full_name": updated_user.full_name,
        "age": updated_user.age,
        "region": updated_user.region,
        "gender": updated_user.gender,
        "marital_status": updated_user.marital_status,
        "role": updated_user.role,
        "is_active": updated_user.is_active,
        "created_at": updated_user.created_at,
        "updated_at": updated_user.updated_at
    }

@router.get(
    "/users",
    response_model=schemas.UserListResponse,
    summary="Список всех пользователей"
)
async def get_users_list(
    page: int = Query(0, ge=0, description="Номер страницы (0-based)"),
    size: int = Query(20, ge=1, le=100, description="Размер страницы (1-100)"),
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    skip = page * size
    users = db.query(models.User).order_by(models.User.created_at.desc()).offset(skip).limit(size).all()
    total = db.query(models.User).count()
    items = []
    for user in users:
        items.append({
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "age": user.age,
            "region": user.region,
            "gender": user.gender,
            "marital_status": user.marital_status,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at,
            "updated_at": user.updated_at
        })
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size
    }

@router.post(
    "/users",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать пользователя"
)
async def create_user_by_admin(
    user_data: schemas.UserCreateAdmin,
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    existing_user = crud.get_user_by_email(db, user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже существует"
        )
    user = crud.create_user(db, user_data, role=user_data.role)
    
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "age": user.age,
        "region": user.region,
        "gender": user.gender,
        "marital_status": user.marital_status,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }

@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Деактивировать пользователя"
)
async def deactivate_user(
    user_id: uuid.UUID,
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    user = crud.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    user.is_active = False
    db.commit()
    
    return None
