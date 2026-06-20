"""
Benchmark execution API routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime
from app.core.database import get_db
from app.models.benchmark_run import BenchmarkRun, RunStatus, BenchmarkResult, MetricResult
from app.models.model_registry import AIModel
from app.models.dataset import Dataset, DatasetSample
from app.schemas.benchmark import BenchmarkRunCreate, BenchmarkRunResponse, BenchmarkResultResponse
from app.tasks.benchmark_task import run_benchmark_task

router = APIRouter(prefix="/api/benchmarks", tags=["benchmarks"])


@router.get("/", response_model=list[BenchmarkRunResponse])
async def list_runs(
    status: str | None = None,
    modality: str | None = None,
    model_id: int | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(BenchmarkRun).order_by(BenchmarkRun.created_at.desc()).limit(limit)
    if status:
        query = query.where(BenchmarkRun.status == status)
    if modality:
        query = query.where(BenchmarkRun.modality == modality)
    if model_id:
        query = query.where(BenchmarkRun.model_id == model_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{run_id}", response_model=BenchmarkRunResponse)
async def get_run(run_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BenchmarkRun).where(BenchmarkRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Benchmark run not found")
    return run


@router.get("/{run_id}/results", response_model=list[BenchmarkResultResponse])
async def get_run_results(
    run_id: int,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(BenchmarkResult)
        .where(BenchmarkResult.run_id == run_id)
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/", response_model=BenchmarkRunResponse, status_code=201)
async def create_run(data: BenchmarkRunCreate, db: AsyncSession = Depends(get_db)):
    # Validate model exists
    model_result = await db.execute(select(AIModel).where(AIModel.id == data.model_id))
    model = model_result.scalar_one_or_none()
    if not model:
        raise HTTPException(404, "Model not found")

    # Validate dataset exists
    ds_result = await db.execute(select(Dataset).where(Dataset.id == data.dataset_id))
    dataset = ds_result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(404, "Dataset not found")

    modality = model.model_type.value if hasattr(model.model_type, 'value') else str(model.model_type)

    # Count samples
    sample_count_result = await db.execute(
        select(func.count()).select_from(DatasetSample).where(DatasetSample.dataset_id == data.dataset_id)
    )
    sample_count = sample_count_result.scalar() or 0

    run = BenchmarkRun(
        name=data.name,
        model_id=data.model_id,
        dataset_id=data.dataset_id,
        modality=modality,
        status=RunStatus.PENDING,
        config=data.config or {},
        total_samples=sample_count,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Launch Celery task
    run_benchmark_task.delay(run.id)

    return run


@router.post("/{run_id}/cancel", response_model=BenchmarkRunResponse)
async def cancel_run(run_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BenchmarkRun).where(BenchmarkRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Benchmark run not found")

    if run.status in (RunStatus.COMPLETED, RunStatus.CANCELLED):
        raise HTTPException(400, f"Cannot cancel run with status {run.status.value}")

    run.status = RunStatus.CANCELLED
    run.completed_at = datetime.utcnow()
    await db.commit()
    await db.refresh(run)
    return run


@router.delete("/{run_id}", status_code=204)
async def delete_run(run_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BenchmarkRun).where(BenchmarkRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(404, "Benchmark run not found")
    await db.delete(run)
    await db.commit()
