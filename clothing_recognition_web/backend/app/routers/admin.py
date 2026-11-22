from fastapi import APIRouter, Depends

from ..deps import get_current_user
from ..models import User
from ..services.model_service import model_service

router = APIRouter(prefix="/api/admin", tags=["系统状态"])


@router.get("/model-status")
def model_status(current_user: User = Depends(get_current_user)):
    return model_service.status()
