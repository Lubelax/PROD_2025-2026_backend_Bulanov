from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
import uuid

class HealthCheck(BaseModel):
    status: str = "ok"
class UserBase(BaseModel):
    email: str = Field(..., pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    full_name: str = Field(..., min_length=2, max_length=200)
class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=72)
    age: Optional[int] = Field(None, ge=18, le=120)
    region: Optional[str] = Field(None, max_length=32)
    gender: Optional[str] = Field(None, pattern="^(MALE|FEMALE)$")
    marital_status: Optional[str] = Field(None, pattern="^(SINGLE|MARRIED|DIVORCED|WIDOWED)$")
    @validator('password')
    def validate_password(cls, v):
        if not any(c.isalpha() for c in v):
            raise ValueError('Пароль должен содержать хотя бы одну букву')
        if not any(c.isdigit() for c in v):
            raise ValueError('Пароль должен содержать хотя бы одну цифру')
        return v
class UserResponse(UserBase):
    id: uuid.UUID
    age: Optional[int]
    region: Optional[str]
    gender: Optional[str]
    marital_status: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True
class LoginRequest(BaseModel):
    email: str = Field(..., pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    password: str = Field(..., min_length=8, max_length=72)
class TokenResponse(BaseModel):
    accessToken: str
    expiresIn: int = 3600
    user: UserResponse
class UserUpdate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=200)
    age: Optional[int] = Field(None, ge=18, le=120)
    region: Optional[str] = Field(None, max_length=32)
    gender: Optional[str] = Field(None, pattern="^(MALE|FEMALE)$")
    marital_status: Optional[str] = Field(None, pattern="^(SINGLE|MARRIED|DIVORCED|WIDOWED)$")
    role: Optional[str] = Field(None, pattern="^(USER|ADMIN)$")
    is_active: Optional[bool] = None
class FraudRuleBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    description: Optional[str] = Field(None, max_length=500)
    dsl_expression: str = Field(..., min_length=3, max_length=2000)
    enabled: bool = True
    priority: int = Field(100, ge=1)
class FraudRuleCreate(FraudRuleBase):
    pass
class FraudRuleResponse(FraudRuleBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True
class DSLValidateRequest(BaseModel):
    dsl_expression: str = Field(..., min_length=3, max_length=2000)
class DSLValidateResponse(BaseModel):
    isValid: bool
    normalizedExpression: Optional[str] = None
    errors: list = []
class DSLError(BaseModel):
    code: str
    message: str
    position: Optional[int] = None
    near: Optional[str] = None
class Location(BaseModel):
    country: Optional[str] = Field(None, pattern="^[A-Z]{2}$")
    city: Optional[str] = Field(None, max_length=128)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    @validator('latitude')
    def validate_latitude(cls, v, values):
        if v is not None and values.get('longitude') is None:
            raise ValueError('latitude требует longitude')
        return v
    @validator('longitude')
    def validate_longitude(cls, v, values):
        if v is not None and values.get('latitude') is None:
            raise ValueError('longitude требует latitude')
        return v
class TransactionBase(BaseModel):
    amount: float = Field(..., gt=0, le=999999999.99)
    currency: str = Field(..., pattern="^[A-Z]{3}$")
    timestamp: datetime
    merchant_id: Optional[str] = Field(None, max_length=64)
    merchant_category_code: Optional[str] = Field(None, pattern="^\d{4}$")
    ip_address: Optional[str] = Field(None, max_length=64)
    device_id: Optional[str] = Field(None, max_length=128)
    channel: Optional[str] = Field(None, pattern="^(WEB|MOBILE|POS|OTHER)$")
    location: Optional[Location] = None
    transaction_metadata: Optional[dict] = None
class TransactionCreate(TransactionBase):
    user_id: Optional[uuid.UUID] = None 
class RuleResult(BaseModel):
    rule_id: uuid.UUID
    rule_name: str
    priority: int
    matched: bool
    description: str
class TransactionResponse(TransactionBase):
    id: uuid.UUID
    user_id: uuid.UUID
    status: str 
    is_fraud: bool
    created_at: datetime
    ruleResults: list[RuleResult] = []
class TransactionDecision(BaseModel):
    transaction: TransactionResponse
    ruleResults: list[RuleResult]
class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    size: int
class UserCreateAdmin(UserCreate):
    role: str = Field(..., pattern="^(USER|ADMIN)$")
class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    page: int
    size: int
class TransactionBatchCreate(BaseModel):
    items: list[TransactionCreate] = Field(..., min_items=1, max_items=500)
class BatchItemResult(BaseModel):
    index: int
    decision: Optional[TransactionDecision] = None
    error: Optional[dict] = None
class TransactionBatchResponse(BaseModel):
    items: list[BatchItemResult]
