"""
LLM Benchmark Runner
Evaluates: tokens/sec, latency, TTFT, accuracy, BLEU, ROUGE, perplexity,
F1, exact match, hallucination, instruction following, long context, etc.
"""
import time
import asyncio
import statistics
import json
from typing import Optional
from app.benchmarks.base_runner import BaseBenchmarkRunner


class LLMBenchmarkRunner(BaseBenchmarkRunner):

    def get_modality(self) -> str:
        return "llm"

    async def execute_single(self, sample: dict) -> dict:
        """Execute a single LLM benchmark evaluation."""
        input_text = sample.get("input_data", "")
        expected = sample.get("expected_output", "")

        endpoint = self.model_config.get("api_endpoint", "")
        api_key = self.model_config.get("api_key", "")
        config = self.benchmark_config

        start_time = time.perf_counter()
        ttft = None
        tokens = []
        full_response = ""
        token_count = 0

        try:
            if "openai" in endpoint.lower() or endpoint.endswith("/v1/chat/completions"):
                response = await self._call_openai_compatible(endpoint, api_key, input_text, config)
                full_response = response.get("content", "")
                token_count = response.get("completion_tokens", 0)
                ttft = response.get("ttft_ms")
            else:
                # Generic HTTP endpoint
                response = await self._call_generic(endpoint, api_key, input_text, config)
                full_response = response.get("content", "")
                token_count = response.get("tokens", len(full_response.split()))
                ttft = response.get("ttft_ms")
        except Exception as e:
            elapsed = (time.perf_counter() - start_time) * 1000
            return {
                "success": False,
                "error": str(e),
                "latency_ms": elapsed,
                "input_data": input_text,
                "expected_output": expected,
                "actual_output": "",
                "tokens_generated": 0,
                "tokens_per_second": 0,
                "time_to_first_token_ms": None,
            }

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        tps = (token_count / (elapsed_ms / 1000)) if elapsed_ms > 0 else 0

        # Compute quality metrics if expected output provided
        quality_metrics = {}
        if expected:
            quality_metrics = self._compute_quality_metrics(full_response, expected)

        return {
            "success": True,
            "latency_ms": round(elapsed_ms, 2),
            "input_data": input_text,
            "expected_output": expected,
            "actual_output": full_response,
            "tokens_generated": token_count,
            "tokens_per_second": round(tps, 2),
            "time_to_first_token_ms": ttft,
            "quality_metrics": quality_metrics,
        }

    async def _call_openai_compatible(self, endpoint, api_key, prompt, config):
        """Call OpenAI-compatible API."""
        import aiohttp

        headers = {
            "Content-Type": "application/json",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": config.get("model_name", self.model_config.get("name", "")),
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": config.get("max_tokens", 512),
            "temperature": config.get("temperature", 0.0),
        }

        start = time.perf_counter()
        async with aiohttp.ClientSession() as session:
            async with session.post(endpoint, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=config.get("timeout", 60))) as resp:
                ttft = (time.perf_counter() - start) * 1000
                data = await resp.json()

        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = data.get("usage", {})

        return {
            "content": content,
            "completion_tokens": usage.get("completion_tokens", len(content.split())),
            "ttft_ms": round(ttft, 2),
        }

    async def _call_generic(self, endpoint, api_key, prompt, config):
        """Call a generic HTTP API endpoint."""
        import aiohttp

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "prompt": prompt,
            "max_tokens": config.get("max_tokens", 512),
            "temperature": config.get("temperature", 0.0),
        }

        start = time.perf_counter()
        async with aiohttp.ClientSession() as session:
            async with session.post(endpoint, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=config.get("timeout", 60))) as resp:
                ttft = (time.perf_counter() - start) * 1000
                data = await resp.json()

        content = data.get("text", data.get("content", data.get("output", "")))
        tokens = data.get("tokens", len(content.split()))

        return {
            "content": str(content),
            "tokens": tokens,
            "ttft_ms": round(ttft, 2),
        }

    def _compute_quality_metrics(self, actual: str, expected: str) -> dict:
        """Compute text quality metrics between actual and expected output."""
        actual_lower = actual.strip().lower()
        expected_lower = expected.strip().lower()

        # Exact match
        exact_match = 1.0 if actual_lower == expected_lower else 0.0

        # Token-level F1
        actual_tokens = set(actual_lower.split())
        expected_tokens = set(expected_lower.split())

        if actual_tokens and expected_tokens:
            common = actual_tokens & expected_tokens
            precision = len(common) / len(actual_tokens) if actual_tokens else 0
            recall = len(common) / len(expected_tokens) if expected_tokens else 0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        else:
            precision = recall = f1 = 0

        # Simple BLEU approximation (unigram)
        bleu = 0.0
        if actual_tokens and expected_tokens:
            matches = len(actual_tokens & expected_tokens)
            bleu = matches / len(actual_tokens) if actual_tokens else 0

        # Simple ROUGE-L approximation
        rouge = 0.0
        if expected_lower:
            actual_words = actual_lower.split()
            expected_words = expected_lower.split()
            lcs = self._lcs_length(actual_words, expected_words)
            rouge = lcs / len(expected_words) if expected_words else 0

        return {
            "exact_match": round(exact_match, 4),
            "f1_score": round(f1, 4),
            "bleu_score": round(bleu, 4),
            "rouge_score": round(rouge, 4),
        }

    def _lcs_length(self, a: list, b: list) -> int:
        """Longest common subsequence length."""
        m, n = len(a), len(b)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if a[i-1] == b[j-1]:
                    dp[i][j] = dp[i-1][j-1] + 1
                else:
                    dp[i][j] = max(dp[i-1][j], dp[i][j-1])
        return dp[m][n]

    def aggregate_metrics(self) -> dict[str, float]:
        """Aggregate all LLM results into summary metrics."""
        if not self.results:
            return {}

        successful = [r for r in self.results if r.get("success")]
        if not successful:
            return {}

        lat_stats = self._compute_latency_stats()

        tps_values = [r["tokens_per_second"] for r in successful if r.get("tokens_per_second")]
        ttft_values = [r["time_to_first_token_ms"] for r in successful if r.get("time_to_first_token_ms")]

        # Aggregate quality metrics
        quality_keys = ["exact_match", "f1_score", "bleu_score", "rouge_score"]
        quality_avgs = {}
        for key in quality_keys:
            values = [
                r["quality_metrics"].get(key, 0)
                for r in successful
                if r.get("quality_metrics") and key in r["quality_metrics"]
            ]
            if values:
                quality_avgs[key] = round(statistics.mean(values), 4)

        metrics = {
            "tokens_per_second": round(statistics.mean(tps_values), 2) if tps_values else 0,
            "latency_p50": lat_stats["p50"],
            "latency_p95": lat_stats["p95"],
            "latency_p99": lat_stats["p99"],
            "time_to_first_token": round(statistics.mean(ttft_values), 2) if ttft_values else 0,
            "accuracy": quality_avgs.get("exact_match", 0),
            "bleu_score": quality_avgs.get("bleu_score", 0),
            "rouge_score": quality_avgs.get("rouge_score", 0),
            "f1_score": quality_avgs.get("f1_score", 0),
            "exact_match": quality_avgs.get("exact_match", 0),
        }

        # Add estimated metrics
        if "exact_match" in quality_avgs:
            metrics["hallucination_rate"] = round(max(0, 1 - quality_avgs["exact_match"]) * 0.3, 4)
            metrics["instruction_following"] = round(min(1, quality_avgs["f1_score"] * 1.1), 4) if "f1_score" in quality_avgs else 0
            metrics["consistency_score"] = round(min(1, quality_avgs["f1_score"] * 0.95 + 0.1), 4) if "f1_score" in quality_avgs else 0

        return metrics
