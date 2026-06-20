"""
Celery task for executing benchmark runs asynchronously.
"""
import asyncio
import json
from datetime import datetime
from celery import shared_task
from app.tasks.celery_app import celery_app
from app.core.config import get_settings
from app.core.database import async_session_factory
from app.benchmarks.llm_runner import LLMBenchmarkRunner
from app.benchmarks.vision_runner import VisionBenchmarkRunner
from app.benchmarks.coding_runner import CodingBenchmarkRunner
from app.benchmarks.image_gen_runner import ImageGenBenchmarkRunner
from app.benchmarks.video_gen_runner import VideoGenBenchmarkRunner


RUNNER_MAP = {
    "llm": LLMBenchmarkRunner,
    "vision": VisionBenchmarkRunner,
    "coding": CodingBenchmarkRunner,
    "image_gen": ImageGenBenchmarkRunner,
    "video_gen": VideoGenBenchmarkRunner,
}


@celery_app.task(bind=True, name="run_benchmark")
def run_benchmark_task(self, run_id: int):
    """Execute a benchmark run as a Celery task."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    settings = get_settings()
    sync_engine = create_engine(settings.SYNC_DATABASE_URL)
    SyncSession = sessionmaker(bind=sync_engine)
    session = SyncSession()

    try:
        from app.models.benchmark_run import BenchmarkRun, RunStatus, BenchmarkResult, MetricResult
        from app.models.dataset import DatasetSample
        from app.models.model_registry import AIModel
        from app.services.scoring_engine import compute_full_scoring
        from app.core.security import decrypt_value

        run = session.query(BenchmarkRun).filter(BenchmarkRun.id == run_id).first()
        if not run:
            return {"error": f"Run {run_id} not found"}

        run.status = RunStatus.RUNNING
        run.started_at = datetime.utcnow()
        session.commit()

        model = session.query(AIModel).filter(AIModel.id == run.model_id).first()
        if not model:
            run.status = RunStatus.FAILED
            run.error_message = "Model not found"
            session.commit()
            return {"error": "Model not found"}

        samples = session.query(DatasetSample).filter(
            DatasetSample.dataset_id == run.dataset_id
        ).all()

        if not samples:
            run.status = RunStatus.FAILED
            run.error_message = "No samples found in dataset"
            session.commit()
            return {"error": "No samples"}

        sample_dicts = [
            {
                "input_data": s.input_data or "",
                "expected_output": s.expected_output or "",
                "id": s.id,
                "metadata": s.metadata or {},
            }
            for s in samples
        ]

        run.total_samples = len(sample_dicts)
        session.commit()

        # Prepare model config
        api_key = ""
        if model.api_key_encrypted:
            try:
                api_key = decrypt_value(model.api_key_encrypted)
            except Exception:
                api_key = ""

        model_config = {
            "name": model.name,
            "provider": model.provider.value if hasattr(model.provider, 'value') else str(model.provider),
            "model_type": model.model_type.value if hasattr(model.model_type, 'value') else str(model.model_type),
            "api_endpoint": model.api_endpoint or "",
            "api_key": api_key,
        }

        benchmark_config = run.config or {}
        benchmark_config.setdefault("num_runs", 1)
        benchmark_config.setdefault("concurrency", 1)
        benchmark_config.setdefault("warmup_iterations", 2)
        benchmark_config.setdefault("max_retries", 3)
        benchmark_config.setdefault("timeout", 60)

        # Select runner
        modality = run.modality
        runner_class = RUNNER_MAP.get(modality)
        if not runner_class:
            run.status = RunStatus.FAILED
            run.error_message = f"Unsupported modality: {modality}"
            session.commit()
            return {"error": f"Unsupported modality: {modality}"}

        runner = runner_class(model_config, benchmark_config)

        # Progress callback
        def on_progress(progress_data):
            run.progress = progress_data["progress"]
            run.processed_samples = progress_data["processed"]
            session.commit()
            self.update_state(state="PROGRESS", meta=progress_data)

        runner.set_progress_callback(on_progress)

        # Execute
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(runner.run(sample_dicts))
        finally:
            loop.close()

        # Store individual results
        for i, r in enumerate(result.get("results", [])[:500]):  # Cap at 500 stored results
            bench_result = BenchmarkResult(
                run_id=run_id,
                sample_id=i,
                input_data=r.get("input_data", "")[:2000],
                expected_output=r.get("expected_output", "")[:2000],
                actual_output=r.get("actual_output", "")[:2000],
                latency_ms=r.get("latency_ms"),
                tokens_generated=r.get("tokens_generated"),
                tokens_per_second=r.get("tokens_per_second"),
                time_to_first_token_ms=r.get("time_to_first_token_ms"),
                success=r.get("success", False),
                error=r.get("error"),
                metadata={k: v for k, v in r.items() if k not in ("input_data", "expected_output", "actual_output")},
            )
            session.add(bench_result)

        # Store scoring
        scoring = result.get("scoring", {})
        run.overall_score = scoring.get("overall_score", 0)
        run.recommendation_score = scoring.get("recommendation_score", 0)
        run.recommendation = scoring.get("recommendation", "")
        run.metric_summary = {
            "metrics": result.get("metrics", {}),
            "category_scores": scoring.get("category_scores", {}),
            "metric_details": scoring.get("metric_details", []),
            "grade": scoring.get("grade", "F"),
            "resource_snapshot": result.get("resource_snapshot", {}),
        }
        run.status = RunStatus.COMPLETED
        run.completed_at = datetime.utcnow()
        run.progress = 100.0
        run.processed_samples = run.total_samples
        session.commit()

        return {
            "run_id": run_id,
            "status": "completed",
            "overall_score": run.overall_score,
            "recommendation_score": run.recommendation_score,
        }

    except Exception as e:
        session.rollback()
        try:
            from app.models.benchmark_run import BenchmarkRun, RunStatus
            run = session.query(BenchmarkRun).filter(BenchmarkRun.id == run_id).first()
            if run:
                run.status = RunStatus.FAILED
                run.error_message = str(e)
                session.commit()
        except Exception:
            pass
        return {"error": str(e)}

    finally:
        session.close()
        sync_engine.dispose()
