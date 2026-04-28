from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import schemas, models, auth_utils
import app.crud_fraud_rules as crud_fraud
import app.crud_transactions as crud_transactions
from app.dsl_parser import DSLEvaluator
import uuid
from typing import Optional
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

router = APIRouter()

async def process_single_transaction(
    tx_data: schemas.TransactionCreate,
    current_user: dict,
    db: Session
) -> dict:
    if current_user["role"] == "ADMIN":
        if tx_data.user_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Для ADMIN user_id обязателен"
            )
        user_id = tx_data.user_id
    else:
        user_id = uuid.UUID(current_user["user_id"])
    
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    
    active_rules = crud_fraud.get_active_fraud_rules(db)
    
    rule_results = []
    any_matched = False
    evaluator = DSLEvaluator()
    
    for rule in active_rules:
        context = {
            "transaction": {
                "amount": tx_data.amount,
                "currency": tx_data.currency,
                "merchantId": tx_data.merchant_id,
                "ipAddress": tx_data.ip_address,
                "deviceId": tx_data.device_id,
            },
            "user": {
                "age": user.age,
                "region": user.region
            }
        }
        
        try:
            matched = evaluator.evaluate(rule.dsl_expression, context)
        except Exception:
            matched = False
        
        rule_results.append({
            "rule_id": rule.id,
            "rule_name": rule.name,
            "priority": rule.priority,
            "matched": matched,
            "description": f"Правило '{rule.name}': {rule.dsl_expression}"
        })
        
        if matched:
            any_matched = True
    
    status_value = "DECLINED" if any_matched else "APPROVED"
    is_fraud = any_matched
    
    transaction_dict = tx_data.dict(exclude={"user_id", "location"})
    
    if tx_data.location:
        transaction_dict.update({
            "country": tx_data.location.country,
            "city": tx_data.location.city,
            "latitude": tx_data.location.latitude,
            "longitude": tx_data.location.longitude,
        })
    
    transaction_dict.update({
        "user_id": user_id,
        "status": status_value,
        "is_fraud": is_fraud,
        "timestamp": tx_data.timestamp,
    })
    
    transaction = crud_transactions.create_transaction(db, transaction_dict)
    
    amount_decimal = Decimal(str(transaction.amount)).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    
    response_data = {
        "id": transaction.id,
        "user_id": transaction.user_id,
        "amount": float(amount_decimal),
        "currency": transaction.currency,
        "status": transaction.status,
        "merchant_id": transaction.merchant_id,
        "merchant_category_code": transaction.merchant_category_code,
        "timestamp": transaction.timestamp,
        "ip_address": transaction.ip_address,
        "device_id": transaction.device_id,
        "channel": transaction.channel,
        "is_fraud": transaction.is_fraud,
        "created_at": transaction.created_at,
    }
    
    if transaction.country or transaction.city:
        response_data["location"] = {
            "country": transaction.country,
            "city": transaction.city,
            "latitude": float(transaction.latitude) if transaction.latitude else None,
            "longitude": float(transaction.longitude) if transaction.longitude else None,
        }
    
    if transaction.transaction_metadata:
        response_data["metadata"] = transaction.transaction_metadata
    
    return {
        "transaction": response_data,
        "ruleResults": rule_results
    }

@router.post(
    "/transactions",
    response_model=schemas.TransactionDecision,
    status_code=status.HTTP_201_CREATED,
    summary="Создать транзакцию"
)
async def create_transaction(
    transaction_data: schemas.TransactionCreate,
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    if current_user["role"] == "ADMIN":
        if transaction_data.user_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Для ADMIN user_id обязателен"
            )
        user_id = transaction_data.user_id
    else:
        user_id = uuid.UUID(current_user["user_id"])
    
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    
    active_rules = crud_fraud.get_active_fraud_rules(db)
    
    rule_results = []
    any_matched = False
    evaluator = DSLEvaluator()
    
    for rule in active_rules:
        context = {
            "transaction": {
                "amount": transaction_data.amount,
                "currency": transaction_data.currency,
                "merchantId": transaction_data.merchant_id,
                "ipAddress": transaction_data.ip_address,
                "deviceId": transaction_data.device_id,
            },
            "user": {
                "age": user.age,
                "region": user.region
            }
        }
        
        try:
            matched = evaluator.evaluate(rule.dsl_expression, context)
        except Exception:
            matched = False
        
        rule_results.append({
            "rule_id": rule.id,
            "rule_name": rule.name,
            "priority": rule.priority,
            "matched": matched,
            "description": f"Правило '{rule.name}': {rule.dsl_expression}"
        })
        
        if matched:
            any_matched = True
    
    status_value = "DECLINED" if any_matched else "APPROVED"
    is_fraud = any_matched
    
    transaction_dict = transaction_data.dict(exclude={"user_id", "location"})
    
    if transaction_data.location:
        transaction_dict.update({
            "country": transaction_data.location.country,
            "city": transaction_data.location.city,
            "latitude": transaction_data.location.latitude,
            "longitude": transaction_data.location.longitude,
        })
    
    transaction_dict.update({
        "user_id": user_id,
        "status": status_value,
        "is_fraud": is_fraud,
        "timestamp": transaction_data.timestamp,
    })
    
    transaction = crud_transactions.create_transaction(db, transaction_dict)
    
    amount_decimal = Decimal(str(transaction.amount)).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    
    response_data = {
        "id": transaction.id,
        "user_id": transaction.user_id,
        "amount": float(amount_decimal),
        "currency": transaction.currency,
        "status": transaction.status,
        "merchant_id": transaction.merchant_id,
        "merchant_category_code": transaction.merchant_category_code,
        "timestamp": transaction.timestamp,
        "ip_address": transaction.ip_address,
        "device_id": transaction.device_id,
        "channel": transaction.channel,
        "is_fraud": transaction.is_fraud,
        "created_at": transaction.created_at,
    }
    
    if transaction.country or transaction.city:
        response_data["location"] = {
            "country": transaction.country,
            "city": transaction.city,
            "latitude": float(transaction.latitude) if transaction.latitude else None,
            "longitude": float(transaction.longitude) if transaction.longitude else None,
        }
    
    if transaction.transaction_metadata:
        response_data["metadata"] = transaction.transaction_metadata
    
    return {
        "transaction": response_data,
        "ruleResults": rule_results
    }

@router.get(
    "/transactions/{transaction_id}",
    response_model=schemas.TransactionDecision,
    summary="Получить транзакцию по ID"
)
async def get_transaction(
    transaction_id: uuid.UUID,
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    transaction = crud_transactions.get_transaction(db, transaction_id)
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Транзакция не найдена"
        )
    
    user_id = uuid.UUID(current_user["user_id"])
    if current_user["role"] != "ADMIN" and transaction.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав"
        )
    
    rule_results = []
    
    amount_decimal = Decimal(str(transaction.amount)).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )
    
    response_data = {
        "id": transaction.id,
        "user_id": transaction.user_id,
        "amount": float(amount_decimal),
        "currency": transaction.currency,
        "status": transaction.status,
        "merchant_id": transaction.merchant_id,
        "merchant_category_code": transaction.merchant_category_code,
        "timestamp": transaction.timestamp,
        "ip_address": transaction.ip_address,
        "device_id": transaction.device_id,
        "channel": transaction.channel,
        "is_fraud": transaction.is_fraud,
        "created_at": transaction.created_at,
    }
    
    if transaction.country or transaction.city:
        response_data["location"] = {
            "country": transaction.country,
            "city": transaction.city,
            "latitude": float(transaction.latitude) if transaction.latitude else None,
            "longitude": float(transaction.longitude) if transaction.longitude else None,
        }
    
    if transaction.transaction_metadata:
        response_data["metadata"] = transaction.transaction_metadata
    
    return {
        "transaction": response_data,
        "ruleResults": rule_results
    }

@router.get(
    "/transactions",
    response_model=schemas.TransactionListResponse,
    summary="Список транзакций"
)
async def get_transactions_list(
    user_id: Optional[uuid.UUID] = Query(None, description="Фильтр по пользователю (только ADMIN)"),
    status: Optional[str] = Query(None, pattern="^(APPROVED|DECLINED)$", description="Фильтр по статусу"),
    is_fraud: Optional[bool] = Query(None, description="Фильтр по флагу фрода"),
    from_time: Optional[datetime] = Query(datetime.min, description="Начало периода (ISO 8601)"),
    to_time: Optional[datetime] = Query(None, description="Конец периода (ISO 8601)"),
    page: int = Query(0, ge=0, description="Номер страницы (0-based)"),
    size: int = Query(20, ge=1, le=100, description="Размер страницы (1-100)"),
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Transaction)
    
    if current_user["role"] != "ADMIN":
        user_id_from_token = uuid.UUID(current_user["user_id"])
        query = query.filter(models.Transaction.user_id == user_id_from_token)
    elif user_id is not None:
        query = query.filter(models.Transaction.user_id == user_id)
    
    if status:
        query = query.filter(models.Transaction.status == status)
    
    if is_fraud is not None:
        query = query.filter(models.Transaction.is_fraud == is_fraud)
    
    if from_time:
        query = query.filter(models.Transaction.timestamp >= from_time)
    
    if to_time:
        query = query.filter(models.Transaction.timestamp <= to_time)
    
    total = query.count()
    
    skip = page * size
    transactions = query.order_by(models.Transaction.timestamp.desc()).offset(skip).limit(size).all()
    
    items = []
    for transaction in transactions:
        amount_decimal = Decimal(str(transaction.amount)).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        
        item = {
            "id": transaction.id,
            "user_id": transaction.user_id,
            "amount": float(amount_decimal),
            "currency": transaction.currency,
            "status": transaction.status,
            "merchant_id": transaction.merchant_id,
            "merchant_category_code": transaction.merchant_category_code,
            "timestamp": transaction.timestamp,
            "ip_address": transaction.ip_address,
            "device_id": transaction.device_id,
            "channel": transaction.channel,
            "is_fraud": transaction.is_fraud,
            "created_at": transaction.created_at,
        }
        
        if transaction.country or transaction.city:
            item["location"] = {
                "country": transaction.country,
                "city": transaction.city,
                "latitude": float(transaction.latitude) if transaction.latitude else None,
                "longitude": float(transaction.longitude) if transaction.longitude else None,
            }
        
        if transaction.transaction_metadata:
            item["metadata"] = transaction.transaction_metadata
        
        items.append(item)
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size
    }

@router.post(
    "/transactions/batch",
    response_model=schemas.TransactionBatchResponse,
    summary="Создать несколько транзакций",
    responses={
        201: {"description": "Все транзакции успешно созданы"},
        207: {"description": "Частичный успех (некоторые с ошибками)"},
        422: {"description": "Ошибка валидации"}
    }
)
async def create_transactions_batch(
    batch_data: schemas.TransactionBatchCreate,
    current_user: dict = Depends(auth_utils.get_current_active_user),
    db: Session = Depends(get_db)
):
    if len(batch_data.items) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Батч должен содержать хотя бы одну транзакцию"
        )
    
    if len(batch_data.items) > 500:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Максимум 500 транзакций в одном батче"
        )
    
    results = []
    has_errors = False
    
    for index, tx_data in enumerate(batch_data.items):
        try:
            from app.database import SessionLocal
            db_session = SessionLocal()
            
            try:
                decision = await process_single_transaction(tx_data, current_user, db_session)
                
                db_session.commit()
                
                results.append({
                    "index": index,
                    "decision": decision
                })
                
            except HTTPException as http_exc:
                has_errors = True
                db_session.rollback()
                
                results.append({
                    "index": index,
                    "error": {
                        "code": f"HTTP_{http_exc.status_code}",
                        "message": http_exc.detail
                    }
                })
                
            except Exception as exc:
                has_errors = True
                db_session.rollback()
                
                results.append({
                    "index": index,
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": str(exc)
                    }
                })
                
            finally:
                db_session.close()
                
        except Exception as exc:
            has_errors = True
            
            results.append({
                "index": index,
                "error": {
                    "code": "PROCESSING_ERROR",
                    "message": f"Не удалось обработать транзакцию: {str(exc)}"
                }
            })
    
    if has_errors:
        return JSONResponse(
            status_code=207,
            content={"items": results}
        )
    else:
        return JSONResponse(
            status_code=201,
            content={"items": results}
        )
