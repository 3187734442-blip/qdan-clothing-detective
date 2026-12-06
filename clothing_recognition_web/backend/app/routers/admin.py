from fastapi import APIRouter, Depends, HTTPException, status

from ..deps import get_current_user, require_admin
from ..models import User
from ..services.model_service import MODEL_SPECS, model_service

router = APIRouter(prefix="/api/admin", tags=["系统状态"])


@router.get("/model-status")
def model_status(current_user: User = Depends(get_current_user)):
    """识别页使用：展示全部 4 个基础模型的加载状态。"""
    return model_service.status()


@router.get("/models")
def list_models(current_user: User = Depends(require_admin)):
    """模型管理页使用：管理员专属的模型明细。"""
    return {"models": model_service.management_models()}


@router.get("/models/{model_key}/history")
def model_history(model_key: str, current_user: User = Depends(require_admin)):
    """模型管理页使用：管理员专属的训练历史指标。"""
    if model_key not in MODEL_SPECS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未知的模型标识",
        )
    history = model_service.history(model_key)
    if history is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="暂无该模型的训练历史，请先完成训练",
        )
    return {
        "key": model_key,
        "model_name": MODEL_SPECS[model_key]["model_name"],
        "history": history,
    }
