from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    display_name: str
    role: str


class ProbabilityItem(BaseModel):
    category: str
    confidence: float


class RecordResponse(BaseModel):
    id: int
    image_url: str
    category: str
    category_en: str
    confidence: float
    message: str
    mode: str
    probabilities: list[ProbabilityItem]
    created_at: datetime


class PredictResponse(BaseModel):
    record_id: int
    image_url: str
    category: str
    category_en: str
    confidence: float
    message: str
    introduce: str
    mode: str
    probabilities: list[ProbabilityItem]
