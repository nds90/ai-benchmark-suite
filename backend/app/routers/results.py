"""
Results, leaderboard, and analytics API routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from app.core.database import get_db
from app.models.benchmark_run import BenchmarkRun, RunStatus
from app.models.model_registry import AIModel
from app.schemas.benchmark import LeaderboardEntry
from app.benchmarks.metrics_catalog import get_metrics_for_modality, METRICS_CATALOG
import json
import csv
import io

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("/leaderboard")
async def get_leaderboard(
    modality: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Get leaderboard with best scores per model per modality."""
    query = (
        select(BenchmarkRun, AIModel)
        .join(AIModel, BenchmarkRun.model_id == AIModel.id)
        .where(BenchmarkRun.status == RunStatus.COMPLETED)
    )
    if modality:
        query = query.where(BenchmarkRun.modality == modality)
    query = query.order_by(desc(BenchmarkRun.overall_score))

    result = await db.execute(query)
    rows = result.all()

    leaderboard = []
    seen = set()
    for run, model in rows:
        key = (model.id, run.modality)
        if key in seen:
            continue
        seen.add(key)

        metric_summary = run.metric_summary or {}
        leaderboard.append({
            "model_id": model.id,
            "model_name": model.name,
            "provider": model.provider.value if hasattr(model.provider, 'value') else str(model.provider),
            "modality": run.modality,
            "overall_score": run.overall_score or 0,
            "recommendation_score": run.recommendation_score or 0,
            "grade": metric_summary.get("grade", "F"),
            "category_scores": metric_summary.get("category_scores", {}),
            "recommendation": run.recommendation or "",
            "run_id": run.id,
            "completed_at": str(run.completed_at) if run.completed_at else None,
        })

    return leaderboard


@router.get("/compare")
async def compare_models(
    model_ids: str,
    modality: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Compare multiple models side by side."""
    ids = [int(x) for x in model_ids.split(",") if x.strip().isdigit()]
    if len(ids) < 2:
        raise HTTPException(400, "Provide at least 2 model IDs")

    comparison = []
    for model_id in ids:
        query = (
            select(BenchmarkRun, AIModel)
            .join(AIModel, BenchmarkRun.model_id == AIModel.id)
            .where(BenchmarkRun.model_id == model_id)
            .where(BenchmarkRun.status == RunStatus.COMPLETED)
        )
        if modality:
            query = query.where(BenchmarkRun.modality == modality)
        query = query.order_by(desc(BenchmarkRun.overall_score)).limit(1)

        result = await db.execute(query)
        row = result.first()

        if row:
            run, model = row
            metric_summary = run.metric_summary or {}
            comparison.append({
                "model_id": model.id,
                "model_name": model.name,
                "provider": model.provider.value if hasattr(model.provider, 'value') else str(model.provider),
                "modality": run.modality,
                "overall_score": run.overall_score or 0,
                "recommendation_score": run.recommendation_score or 0,
                "grade": metric_summary.get("grade", "F"),
                "category_scores": metric_summary.get("category_scores", {}),
                "metrics": metric_summary.get("metrics", {}),
                "metric_details": metric_summary.get("metric_details", []),
                "recommendation": run.recommendation or "",
                "resource_snapshot": metric_summary.get("resource_snapshot", {}),
            })

    return comparison


@router.get("/{run_id}/scoring")
async def get_run_scoring(run_id: int, db: AsyncSession = Depends(get_db)):
    """Get detailed scoring and recommendation for a run."""
    result = await db.execute(
        select(BenchmarkRun, AIModel)
        .join(AIModel, BenchmarkRun.model_id == AIModel.id)
        .where(BenchmarkRun.id == run_id)
    )
    row = result.first()
    if not row:
        raise HTTPException(404, "Run not found")

    run, model = row
    metric_summary = run.metric_summary or {}

    return {
        "run_id": run.id,
        "model_name": model.name,
        "modality": run.modality,
        "overall_score": run.overall_score or 0,
        "recommendation_score": run.recommendation_score or 0,
        "recommendation": run.recommendation or "",
        "grade": metric_summary.get("grade", "F"),
        "category_scores": metric_summary.get("category_scores", {}),
        "metrics": metric_summary.get("metrics", {}),
        "metric_details": metric_summary.get("metric_details", []),
        "resource_snapshot": metric_summary.get("resource_snapshot", {}),
    }


@router.get("/{run_id}/export/{format}")
async def export_results(run_id: int, format: str, db: AsyncSession = Depends(get_db)):
    """Export benchmark results as CSV or JSON."""
    result = await db.execute(
        select(BenchmarkRun, AIModel)
        .join(AIModel, BenchmarkRun.model_id == AIModel.id)
        .where(BenchmarkRun.id == run_id)
    )
    row = result.first()
    if not row:
        raise HTTPException(404, "Run not found")

    run, model = row
    metric_summary = run.metric_summary or {}

    if format == "json":
        data = {
            "run_id": run.id,
            "model_name": model.name,
            "modality": run.modality,
            "overall_score": run.overall_score,
            "recommendation_score": run.recommendation_score,
            "recommendation": run.recommendation,
            "grade": metric_summary.get("grade", "F"),
            "category_scores": metric_summary.get("category_scores", {}),
            "metrics": metric_summary.get("metrics", {}),
            "metric_details": metric_summary.get("metric_details", []),
        }
        return StreamingResponse(
            io.BytesIO(json.dumps(data, indent=2, default=str).encode()),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=benchmark_{run_id}.json"},
        )

    elif format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Metric", "Value", "Score", "Category", "Rating", "Why It Matters"])
        for detail in metric_summary.get("metric_details", []):
            writer.writerow([
                detail.get("metric_name", ""),
                detail.get("value", ""),
                detail.get("score", ""),
                detail.get("category", ""),
                detail.get("rating", ""),
                detail.get("why_it_matters", ""),
            ])
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode()),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=benchmark_{run_id}.csv"},
        )

    raise HTTPException(400, f"Unsupported format: {format}. Use json or csv.")


@router.get("/metrics/catalog")
async def get_metrics_catalog(modality: str | None = None):
    """Return the full metrics catalog with descriptions and why-it-matters info."""
    if modality:
        metrics = get_metrics_for_modality(modality)
    else:
        metrics = METRICS_CATALOG

    result = []
    for key, info in metrics.items():
        result.append({
            "key": key,
            **info,
        })
    return result
