import os
from datetime import datetime, timedelta
from jose import JWTError, jwt
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.getenv("RANDOM_SECRET", "default-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 1

security = HTTPBearer()

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    #Создание JWT токен
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_user_token(user):
    #Создание токена для пользователя
    token_data = {
        "sub": str(user.id),
        "role": user.role
    }
    
    access_token = create_access_token(token_data)
    
    return {
        "accessToken": access_token,
        "expiresIn": ACCESS_TOKEN_EXPIRE_HOURS * 3600,
        "user": {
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
    }

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    #Получение текущего пользователя из JWT токена
    token = credentials.credentials
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Невалидный токен"
            )
        
        return {"user_id": user_id, "role": role}
        
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный токен"
        )

def get_current_active_user(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    #Находим пользователя в базе по ID из токена
    from app import crud
    user = crud.get_user_by_id(db, uuid.UUID(current_user["user_id"]))
    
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
    
    return current_user

def check_user_permissions(
    current_user: dict,
    target_user_id: str,
    allow_admin: bool = True
):
    current_user_id = current_user["user_id"]
    current_user_role = current_user["role"]
    
    # ADMIN имеет доступ ко всему
    if allow_admin and current_user_role == "ADMIN":
        return True
    
    # USER может работать только со своим профилем
    if current_user_id == target_user_id:
        return True
    
    return False

def get_current_admin(
    current_user: dict = Depends(get_current_active_user)
):
    if current_user["role"] != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав. Требуется роль ADMIN."
        )
    return current_user
