from datetime import datetime
import uuid
from sqlalchemy.dialects.postgresql import UUID
from .database import Base
from sqlalchemy import Column, String, Boolean, DateTime, Integer, Numeric, JSON, Index

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(254), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(200), nullable=False)
    age = Column(Integer, nullable=True)
    region = Column(String(32), nullable=True)
    gender = Column(String(10), nullable=True)
    marital_status = Column(String(10), nullable=True)
    role = Column(String(10), nullable=False, default="USER")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

class FraudRule(Base):
    __tablename__ = "fraud_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(120), nullable=False, unique=True, index=True)
    description = Column(String(500), nullable=True)
    dsl_expression = Column(String(2000), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    priority = Column(Integer, nullable=False, default=100)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    amount = Column(Numeric(10, 2), nullable=False)  # 0.01 - 999999999.99
    currency = Column(String(3), nullable=False)
    status = Column(String(10), nullable=False)  # APPROVED, DECLINED
    merchant_id = Column(String(64), nullable=True)
    merchant_category_code = Column(String(4), nullable=True)  # MCC код
    timestamp = Column(DateTime, nullable=False)
    ip_address = Column(String(64), nullable=True)
    device_id = Column(String(128), nullable=True)
    channel = Column(String(10), nullable=True)  # WEB, MOBILE, POS, OTHER
    country = Column(String(2), nullable=True)
    city = Column(String(128), nullable=True)
    latitude = Column(Numeric(9, 6), nullable=True)
    longitude = Column(Numeric(9, 6), nullable=True)
    is_fraud = Column(Boolean, nullable=False, default=False)
    transaction_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_transactions_user_timestamp', user_id, timestamp.desc()),
        Index('idx_transactions_status', status),
        Index('idx_transactions_is_fraud', is_fraud),
    )

class TransactionRuleResult(Base):
    __tablename__ = "transaction_rule_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    rule_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    rule_name = Column(String(120), nullable=False)
    priority = Column(Integer, nullable=False)
    enabled = Column(Boolean, nullable=False)
    matched = Column(Boolean, nullable=False)
    description = Column(String(500), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_transaction_rule_results_transaction', transaction_id),
    )
