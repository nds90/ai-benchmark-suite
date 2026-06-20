from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class DatasetCreate(BaseModel):
    name: str
    dataset_type: str
    description: Optional[str] = None
    target_modality: Optional[str] = None
    config: Optional[dict] = None


class DatasetResponse(BaseModel):
    id: int
    name: str
    dataset_type: str
    description: Optional[str] = None
    target_modality: Optional[str] = None
    sample_count: int
    is_builtin: int
    config: Optional[dict] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DatasetSampleCreate(BaseModel):
    input_data: str
    expected_output: Optional[str] = None
    metadata: Optional[dict] = None
    difficulty: Optional[float] = 0.5


class DatasetSampleResponse(BaseModel):
    id: int
    dataset_id: int
    input_data: Optional[str] = None
    expected_output: Optional[str] = None
    metadata: Optional[dict] = None
    difficulty: Optional[float] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
