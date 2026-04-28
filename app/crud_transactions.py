from sqlalchemy.orm import Session
from app import models
import uuid
from datetime import datetime

def create_transaction(db: Session, transaction_data: dict) -> models.Transaction:
    db_transaction = models.Transaction(**transaction_data)
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

def get_transaction(db: Session, transaction_id: uuid.UUID) -> models.Transaction | None:
    return db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()

def get_user_transactions(
    db: Session, 
    user_id: uuid.UUID, 
    skip: int = 0, 
    limit: int = 100
):
    return db.query(models.Transaction)\
        .filter(models.Transaction.user_id == user_id)\
        .order_by(models.Transaction.timestamp.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()

def get_all_transactions(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Transaction)\
        .order_by(models.Transaction.timestamp.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()
