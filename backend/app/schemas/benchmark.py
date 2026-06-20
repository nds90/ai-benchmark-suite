from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class BenchmarkRunCreate(BaseModel):
    name: str
    model_id: int
    dataset_id: int
    config: Optional[dict] = None


class BenchmarkRunResponse(BaseModel):
    id: int
    name: str
    model_id: int
    dataset_id: int
    modality: str
    status: str
    config: Optional[dict] = None
    progress: float
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    total_samples: int
    processed_samples: int
    overall_score: Optional[float] = None
    recommendation: Optional[str] = None
    recommendation_score: Optional[float] = None
    metric_summary: Optional[dict] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BenchmarkResultResponse(BaseModel):
    id: int
    run_id: int
    sample_id: Optional[int] = None
    input_data: Optional[str] = None
    expected_output: Optional[str] = None
    actual_output: Optional[str] = None
    latency_ms: Optional[float] = None
    tokens_generated: Optional[int] = None
    tokens_per_second: Optional[float] = None
    time_to_first_token_ms: Optional[float] = None
    success: bool
    error: Optional[str] = None
    metadata: Optional[dict] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class MetricResultResponse(BaseModel):
    id: int
    result_id: int
    metric_name: str
    metric_category: Optional[str] = None
    value: Optional[float] = None
    unit: Optional[str] = None
    description: Optional[str] = None
    why_it_matters: Optional[str] = None
    score: Optional[float] = None
    max_score: float
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ScoreSummary(BaseModel):
    overall_score: float
    recommendation_score: float
    recommendation: str
    category_scores: dict
    metric_details: list[dict]


class LeaderboardEntry(BaseModel):
    model_id: int
    model_name: str
    modality: str
    overall_score: float
    recommendation_score: float
    category_scores: dict
    run_count: int
    last_run: Optional[datetime] = None
