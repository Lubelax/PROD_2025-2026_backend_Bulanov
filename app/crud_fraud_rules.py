from sqlalchemy.orm import Session
from app import models
import uuid

def create_fraud_rule(db: Session, rule_data: dict) -> models.FraudRule:
    db_rule = models.FraudRule(**rule_data)
    db.add(db_rule)
    db.commit()
    db.refresh(db_rule)
    return db_rule

def get_fraud_rule(db: Session, rule_id: uuid.UUID) -> models.FraudRule | None:
    return db.query(models.FraudRule).filter(models.FraudRule.id == rule_id).first()

def get_fraud_rule_by_name(db: Session, name: str) -> models.FraudRule | None:
    return db.query(models.FraudRule).filter(models.FraudRule.name == name).first()

def get_all_fraud_rules(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.FraudRule)\
        .order_by(models.FraudRule.priority.asc(), models.FraudRule.id)\
        .offset(skip).limit(limit).all()

def get_active_fraud_rules(db: Session):
    return db.query(models.FraudRule)\
        .filter(models.FraudRule.enabled == True)\
        .order_by(models.FraudRule.priority, models.FraudRule.id)\
        .all()

def update_fraud_rule(db: Session, rule: models.FraudRule, update_data: dict) -> models.FraudRule:
    for key, value in update_data.items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule

def delete_fraud_rule(db: Session, rule_id: uuid.UUID) -> bool:
    rule = get_fraud_rule(db, rule_id)
    if not rule:
        return False
    rule.enabled = False
    db.commit()
    return True
