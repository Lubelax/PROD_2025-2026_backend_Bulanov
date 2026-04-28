from fastapi import FastAPI, Depends
from contextlib import asynccontextmanager
from sqlalchemy.orm import Session
import os
from app.database import engine, Base, get_db
from app.api import health, auth, users, fraud_rules, dsl_validate, transactions
from app import models, schemas, crud, utils

def create_admin_if_not_exists(db: Session):
    admin_email = os.getenv("ADMIN_EMAIL")
    admin = crud.get_user_by_email(db, admin_email)
    if admin:
        print(f"Администратор {admin_email} уже существует")
        return
    admin_data = schemas.UserCreate(
        email=admin_email,
        password=os.getenv("ADMIN_PASSWORD"),
        full_name=os.getenv("ADMIN_FULLNAME", "Admin User"),
        age=None,
        region=None,
        gender=None,
        marital_status=None
    )
    
    try:
        admin_user = crud.create_user(db, admin_data, role="ADMIN")
        print(f"Администратор создан: {admin_user.email}")
    except Exception as e:
        print(f"Ошибка при создании администратора: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Создание таблиц в БД")
    Base.metadata.create_all(bind=engine)
    print("Таблицы созданы")
    
    print("Проверка администратора")
    db = next(get_db())
    try:
        create_admin_if_not_exists(db)
    finally:
        db.close()
    yield
    print("Приложение останавливается")

app = FastAPI(
    title="Сервис антифрода",
    description="Сервис антифрода",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(auth.router, prefix="/api/v1", tags=["Authentication"])
app.include_router(users.router, prefix="/api/v1", tags=["Users"])
app.include_router(fraud_rules.router, prefix="/api/v1", tags=["Fraud Rules"])
app.include_router(dsl_validate.router, prefix="/api/v1", tags=["DSL Validation"])
app.include_router(transactions.router, prefix="/api/v1", tags=["Transactions"])

@app.get("/")
async def root():
    return {"message": "Anti-Fraud Service API", "docs": "/docs"}

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8080)
