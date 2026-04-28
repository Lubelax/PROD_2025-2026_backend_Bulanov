from sqlalchemy.orm import Session
from app import models, schemas
from app.utils import hash_password
import uuid

def create_user(db: Session, user: schemas.UserCreate, role: str = "USER") -> models.User:
    hashed_password = hash_password(user.password)
    db_user = models.User(
        email=user.email,
        password_hash=hashed_password,
        full_name=user.full_name,
        age=user.age,
        region=user.region,
        gender=user.gender,
        marital_status=user.marital_status,
        role=role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user

def get_user_by_email(db: Session, email: str) -> models.User | None:
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_id(db: Session, user_id: uuid.UUID) -> models.User | None:
    return db.query(models.User).filter(models.User.id == user_id).first()

def authenticate_user(db: Session, email: str, password: str) -> models.User | None:
    user = get_user_by_email(db, email)
    if not user:
        return None
    from app.utils import verify_password
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None  
    return user

def update_user(db: Session, user: models.User, update_data: dict) -> models.User:
    for key, value in update_data.items():
        if value is not None or key in ["age", "region", "gender", "marital_status"]:
            setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user
