"""
Base benchmark runner with shared infrastructure for all modalities.
"""
import time
import statistics
import asyncio
import httpx
from abc import ABC, abstractmethod
from typing import Any, Callable, Optional
from app.core.security import decrypt_value
from app.services.scoring_engine import compute_full_scoring


class BaseBenchmarkRunner(ABC):
    """Base class for all benchmark runners."""

    modality: str = ""

    def __init__(self, model_config: dict, dataset_samples: list[dict], run_config: dict):
        self.model_config = model_config
        self.dataset_samples = dataset_samples
        self.run_config = run_config
        self.results: list[dict] = []
        self.raw_metrics: dict[str, float] = {}
        self.progress_callback: Optional[Callable] = None

    def set_progress_callback(self, callback: Callable):
        self.progress_callback = callback

    async def _report_progress(self, processed: int, total: int):
        if self.progress_callback:
            await self.progress_callback(processed, total)

    @abstractmethod
    async def run_single_sample(self, sample: dict, client: httpx.AsyncClient) -> dict:
        """Run benchmark on a single sample. Return result dict."""
        pass

    @abstractmethod
    def compute_aggregate_metrics(self) -> dict[str, float]:
        """Compute aggregate metrics from individual results."""
        pass

    async def run(self) -> dict:
        """Execute the full benchmark run."""
        concurrency = self.run_config.get("concurrency", 1)
        warmup_runs = self.run_config.get("warmup_runs", 0)
        max_retries = self.run_config.get("max_retries", 3)
        timeout = self.run_config.get("timeout", 300)

        api_key = self.model_config.get("api_key_encrypted")
        if api_key:
            api_key = decrypt_value(api_key)

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        total = len(self.dataset_samples)
        semaphore = asyncio.Semaphore(concurrency)

        async with httpx.AsyncClient(headers=headers, timeout=timeout) as client:
            # Warm-up phase
            if warmup_runs > 0:
                warmup_samples = self.dataset_samples[:min(warmup_runs, total)]
                for sample in warmup_samples:
                    try:
                        await self.run_single_sample(sample, client)
                    except Exception:
                        pass

            # Main benchmark phase
            processed = 0
            tasks = []
            for sample in self.dataset_samples:
                task = self._run_with_semaphore(semaphore, sample, client, max_retries)
                tasks.append(task)

            for coro in asyncio.as_completed(tasks):
                result = await coro
                self.results.append(result)
                processed += 1
                await self._report_progress(processed, total)

        # Compute aggregate metrics
        self.raw_metrics = self.compute_aggregate_metrics()

        # Compute scores
        scoring = compute_full_scoring(
            self.raw_metrics,
            self.modality,
            self.model_config.get("name", "Unknown"),
        )

        return {
            "results": self.results,
            "raw_metrics": self.raw_metrics,
            "scoring": scoring,
        }

    async def _run_with_semaphore(
        self,
        semaphore: asyncio.Semaphore,
        sample: dict,
        client: httpx.AsyncClient,
        max_retries: int,
    ) -> dict:
        async with semaphore:
            for attempt in range(max_retries):
                try:
                    return await self.run_single_sample(sample, client)
                except httpx.TimeoutException:
                    if attempt == max_retries - 1:
                        return {
                            "sample_id": sample.get("id"),
                            "input_data": sample.get("input_data", ""),
                            "expected_output": sample.get("expected_output", ""),
                            "actual_output": None,
                            "latency_ms": None,
                            "tokens_generated": 0,
                            "tokens_per_second": 0,
                            "time_to_first_token_ms": None,
                            "success": False,
                            "error": f"Timeout after {max_retries} attempts",
                            "metadata": {},
                        }
                    await asyncio.sleep(2 ** attempt)
                except Exception as e:
                    if attempt == max_retries - 1:
                        return {
                            "sample_id": sample.get("id"),
                            "input_data": sample.get("input_data", ""),
                            "expected_output": sample.get("expected_output", ""),
                            "actual_output": None,
                            "latency_ms": None,
                            "tokens_generated": 0,
                            "tokens_per_second": 0,
                            "time_to_first_token_ms": None,
                            "success": False,
                            "error": str(e),
                            "metadata": {},
                        }
                    await asyncio.sleep(2 ** attempt)

    def _compute_latency_stats(self) -> dict:
        latencies = [r["latency_ms"] for r in self.results if r.get("latency_ms") is not None]
        if not latencies:
            return {"p50": 0, "p95": 0, "p99": 0, "mean": 0, "std": 0}

        return {
            "p50": statistics.median(latencies),
            "p95": statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies),
            "p99": statistics.quantiles(latencies, n=100)[98] if len(latencies) >= 100 else max(latencies),
            "mean": statistics.mean(latencies),
            "std": statistics.stdev(latencies) if len(latencies) > 1 else 0,
        }

    def _compute_ttft_stats(self) -> dict:
        ttfts = [r["time_to_first_token_ms"] for r in self.results if r.get("time_to_first_token_ms") is not None]
        if not ttfts:
            return {"mean": 0, "median": 0, "p95": 0}

        return {
            "mean": statistics.mean(ttfts),
            "median": statistics.median(ttfts),
            "p95": statistics.quantiles(ttfts, n=20)[18] if len(ttfts) >= 20 else max(ttfts),
        }
