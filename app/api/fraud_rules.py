from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app import schemas, auth_utils
import app.crud_fraud_rules as crud
import uuid

router = APIRouter()

@router.post(
    "/fraud-rules",
    response_model=schemas.FraudRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать правило антифрода"
)
async def create_fraud_rule(
    rule_data: schemas.FraudRuleCreate,
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):

    existing_rule = crud.get_fraud_rule_by_name(db, rule_data.name)
    if existing_rule:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Правило с таким именем уже существует"
        )
    rule = crud.create_fraud_rule(db, rule_data.dict())
    
    return {
        "id": rule.id,
        "name": rule.name,
        "description": rule.description,
        "dsl_expression": rule.dsl_expression,
        "enabled": rule.enabled,
        "priority": rule.priority,
        "created_at": rule.created_at,
        "updated_at": rule.updated_at
    }

@router.get(
    "/fraud-rules",
    response_model=list[schemas.FraudRuleResponse],
    summary="Список всех правил"
)
async def get_fraud_rules(
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    rules = crud.get_all_fraud_rules(db)
    return [
        {
            "id": rule.id,
            "name": rule.name,
            "description": rule.description,
            "dsl_expression": rule.dsl_expression,
            "enabled": rule.enabled,
            "priority": rule.priority,
            "created_at": rule.created_at,
            "updated_at": rule.updated_at
        }
        for rule in rules
    ]

@router.get(
    "/fraud-rules/{rule_id}",
    response_model=schemas.FraudRuleResponse,
    summary="Получить правило по ID"
)
async def get_fraud_rule(
    rule_id: uuid.UUID,
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    rule = crud.get_fraud_rule(db, rule_id)
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Правило не найдено"
        )
    return {
        "id": rule.id,
        "name": rule.name,
        "description": rule.description,
        "dsl_expression": rule.dsl_expression,
        "enabled": rule.enabled,
        "priority": rule.priority,
        "created_at": rule.created_at,
        "updated_at": rule.updated_at
    }
@router.put(
    "/fraud-rules/{rule_id}",
    response_model=schemas.FraudRuleResponse,
    summary="Обновить правило"
)
async def update_fraud_rule(
    rule_id: uuid.UUID,
    rule_data: schemas.FraudRuleCreate,
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    rule = crud.get_fraud_rule(db, rule_id)
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Правило не найдено"
        )
    existing_rule = crud.get_fraud_rule_by_name(db, rule_data.name)
    if existing_rule and existing_rule.id != rule_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Правило с таким именем уже существует"
        )
    updated_rule = crud.update_fraud_rule(db, rule, rule_data.dict())
    
    return {
        "id": updated_rule.id,
        "name": updated_rule.name,
        "description": updated_rule.description,
        "dsl_expression": updated_rule.dsl_expression,
        "enabled": updated_rule.enabled,
        "priority": updated_rule.priority,
        "created_at": updated_rule.created_at,
        "updated_at": updated_rule.updated_at
    }

@router.delete(
    "/fraud-rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Деактивировать правило"
)
async def delete_fraud_rule(
    rule_id: uuid.UUID,
    current_user: dict = Depends(auth_utils.get_current_admin),
    db: Session = Depends(get_db)
):
    success = crud.delete_fraud_rule(db, rule_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Правило не найдено"
        )
    
    return None
