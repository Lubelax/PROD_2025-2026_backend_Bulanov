from fastapi import APIRouter
from app.schemas import HealthCheck

router = APIRouter()

@router.get("/ping", response_model=HealthCheck)
async def ping():
    return HealthCheck(status="ok")
