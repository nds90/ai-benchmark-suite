"""
Base benchmark runner with shared functionality.
"""
import time
import asyncio
import statistics
import psutil
from abc import ABC, abstractmethod
from typing import Any, Callable, Optional
from app.services.scoring_engine import compute_full_scoring


class BaseBenchmarkRunner(ABC):
    """Base class for all benchmark runners."""

    def __init__(self, model_config: dict, benchmark_config: dict):
        self.model_config = model_config
        self.benchmark_config = benchmark_config
        self.results: list[dict] = []
        self.latencies: list[float] = []
        self.success_count = 0
        self.total_count = 0
        self.progress_callback: Optional[Callable] = None

    def set_progress_callback(self, callback: Callable):
        self.progress_callback = callback

    def _report_progress(self, processed: int, total: int, status: str = ""):
        if self.progress_callback:
            progress = (processed / total * 100) if total > 0 else 0
            self.progress_callback({
                "progress": round(progress, 1),
                "processed": processed,
                "total": total,
                "status": status,
            })

    def _get_resource_snapshot(self) -> dict:
        """Capture current system resource usage."""
        mem = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=0.1)
        return {
            "cpu_percent": cpu_percent,
            "ram_used_gb": round(mem.used / (1024**3), 2),
            "ram_total_gb": round(mem.total / (1024**3), 2),
            "ram_percent": mem.percent,
        }

    @abstractmethod
    async def execute_single(self, sample: dict) -> dict:
        """Execute a single benchmark sample. Returns result dict."""
        pass

    @abstractmethod
    def get_modality(self) -> str:
        """Return the modality string."""
        pass

    @abstractmethod
    def aggregate_metrics(self) -> dict[str, float]:
        """Aggregate results into summary metrics."""
        pass

    async def run(self, samples: list[dict]) -> dict:
        """Execute the full benchmark run."""
        total = len(samples)
        config = self.benchmark_config
        warmup = config.get("warmup_iterations", 2)
        num_runs = config.get("num_runs", 1)
        concurrency = config.get("concurrency", 1)
        max_retries = config.get("max_retries", 3)

        all_run_metrics = []

        for run_idx in range(num_runs):
            self.results = []
            self.latencies = []
            self.success_count = 0
            self.total_count = 0

            # Warmup
            for i in range(min(warmup, total)):
                try:
                    await self.execute_single(samples[i % total])
                except Exception:
                    pass

            self._report_progress(0, total, f"Run {run_idx + 1}/{num_runs} - Benchmarking...")

            # Execute
            if concurrency > 1:
                semaphore = asyncio.Semaphore(concurrency)

                async def run_with_semaphore(sample):
                    async with semaphore:
                        return await self._execute_with_retry(sample, max_retries)

                tasks = [run_with_semaphore(s) for s in samples]
                for i, coro in enumerate(asyncio.as_completed(tasks)):
                    result = await coro
                    self.results.append(result)
                    self.total_count += 1
                    if result.get("success"):
                        self.success_count += 1
                        if result.get("latency_ms"):
                            self.latencies.append(result["latency_ms"])
                    self._report_progress(i + 1, total, f"Run {run_idx + 1}/{num_runs}")
            else:
                for i, sample in enumerate(samples):
                    result = await self._execute_with_retry(sample, max_retries)
                    self.results.append(result)
                    self.total_count += 1
                    if result.get("success"):
                        self.success_count += 1
                        if result.get("latency_ms"):
                            self.latencies.append(result["latency_ms"])
                    self._report_progress(i + 1, total, f"Run {run_idx + 1}/{num_runs}")

            metrics = self.aggregate_metrics()
            all_run_metrics.append(metrics)

        # Average across runs if multiple
        if len(all_run_metrics) > 1:
            avg_metrics = {}
            for key in all_run_metrics[0]:
                values = [m[key] for m in all_run_metrics if key in m]
                avg_metrics[key] = statistics.mean(values)
            final_metrics = avg_metrics
        else:
            final_metrics = all_run_metrics[0] if all_run_metrics else {}

        # Resource snapshot at end
        resource_snapshot = self._get_resource_snapshot()

        # Compute scoring
        model_name = self.model_config.get("name", "Unknown Model")
        scoring = compute_full_scoring(final_metrics, self.get_modality(), model_name)

        return {
            "metrics": final_metrics,
            "all_run_metrics": all_run_metrics,
            "scoring": scoring,
            "results": self.results,
            "resource_snapshot": resource_snapshot,
            "config": self.benchmark_config,
        }

    async def _execute_with_retry(self, sample: dict, max_retries: int) -> dict:
        """Execute with exponential backoff retry."""
        last_error = None
        for attempt in range(max_retries):
            try:
                return await self.execute_single(sample)
            except Exception as e:
                last_error = str(e)
                if attempt < max_retries - 1:
                    wait = 2 ** attempt
                    await asyncio.sleep(wait)

        return {
            "success": False,
            "error": last_error,
            "latency_ms": None,
            "input_data": sample.get("input_data", ""),
            "expected_output": sample.get("expected_output", ""),
            "actual_output": None,
        }

    def _compute_latency_stats(self) -> dict:
        """Compute latency percentile statistics."""
        if not self.latencies:
            return {"p50": 0, "p95": 0, "p99": 0, "mean": 0, "min": 0, "max": 0}

        sorted_lat = sorted(self.latencies)
        n = len(sorted_lat)
        return {
            "p50": sorted_lat[int(n * 0.50)] if n > 0 else 0,
            "p95": sorted_lat[min(int(n * 0.95), n - 1)] if n > 0 else 0,
            "p99": sorted_lat[min(int(n * 0.99), n - 1)] if n > 0 else 0,
            "mean": round(statistics.mean(sorted_lat), 2),
            "min": sorted_lat[0],
            "max": sorted_lat[-1],
        }
