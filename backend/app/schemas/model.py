from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ModelCreate(BaseModel):
    name: str
    provider: str
    model_type: str
    api_endpoint: Optional[str] = None
    api_key: Optional[str] = None
    version: Optional[str] = None
    parameters_count: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[list[str]] = None
    config: Optional[dict] = None


class ModelUpdate(BaseModel):
    name: Optional[str] = None
    provider: Optional[str] = None
    model_type: Optional[str] = None
    api_endpoint: Optional[str] = None
    api_key: Optional[str] = None
    version: Optional[str] = None
    parameters_count: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[list[str]] = None
    config: Optional[dict] = None


class ModelResponse(BaseModel):
    id: int
    name: str
    provider: str
    model_type: str
    api_endpoint: Optional[str] = None
    version: Optional[str] = None
    parameters_count: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[list] = None
    config: Optional[dict] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
