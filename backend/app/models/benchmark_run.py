from sqlalchemy import Column, String, Integer, Float, DateTime, Enum, JSON, Text, ForeignKey, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class RunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    model_id = Column(Integer, ForeignKey("ai_models.id"), nullable=False)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    modality = Column(String(50), nullable=False)
    status = Column(Enum(RunStatus), default=RunStatus.PENDING)
    config = Column(JSON, default=dict)
    progress = Column(Float, default=0.0)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    error_message = Column(Text)
    total_samples = Column(Integer, default=0)
    processed_samples = Column(Integer, default=0)
    overall_score = Column(Float)
    recommendation = Column(Text)
    recommendation_score = Column(Float)
    metric_summary = Column(JSON, default=dict)
    created_at = Column(DateTime, server_default=func.now())

    results = relationship("BenchmarkResult", back_populates="run", cascade="all, delete-orphan")


class BenchmarkResult(Base):
    __tablename__ = "benchmark_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey("benchmark_runs.id"), nullable=False)
    sample_id = Column(Integer)
    input_data = Column(Text)
    expected_output = Column(Text)
    actual_output = Column(Text)
    latency_ms = Column(Float)
    tokens_generated = Column(Integer)
    tokens_per_second = Column(Float)
    time_to_first_token_ms = Column(Float)
    success = Column(Boolean, default=True)
    error = Column(Text)
    metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, server_default=func.now())

    run = relationship("BenchmarkRun", back_populates="results")
    metrics = relationship("MetricResult", back_populates="result", cascade="all, delete-orphan")


class MetricResult(Base):
    __tablename__ = "metric_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    result_id = Column(Integer, ForeignKey("benchmark_results.id"), nullable=False)
    metric_name = Column(String(100), nullable=False)
    metric_category = Column(String(50))
    value = Column(Float)
    unit = Column(String(50))
    description = Column(Text)
    why_it_matters = Column(Text)
    score = Column(Float)
    max_score = Column(Float, default=100.0)
    created_at = Column(DateTime, server_default=func.now())

    result = relationship("BenchmarkResult", back_populates="metrics")
