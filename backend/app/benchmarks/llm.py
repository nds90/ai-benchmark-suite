"""
LLM Benchmark Runner — text generation, QA, reasoning, summarization.
"""
import time
import re
import httpx
from app.benchmarks.base import BaseBenchmarkRunner


class LLMBenchmarkRunner(BaseBenchmarkRunner):
    modality = "llm"

    async def run_single_sample(self, sample: dict, client: httpx.AsyncClient) -> dict:
        endpoint = self.model_config.get("api_endpoint", "")
        prompt = sample.get("input_data", "")
        expected = sample.get("expected_output", "")
        max_tokens = self.run_config.get("max_tokens", 512)
        temperature = self.run_config.get("temperature", 0.0)

        body = {
            "model": self.model_config.get("name", ""),
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }

        start = time.perf_counter()
        ttft = None

        # Streaming for TTFT measurement
        if self.run_config.get("measure_ttft", True):
            body["stream"] = True
            first_token_received = False
            full_response = ""
            token_count = 0

            async with client.stream("POST", endpoint, json=body) as response:
                async for line in response.aiter_lines():
                    if not first_token_received and line.strip():
                        ttft = (time.perf_counter() - start) * 1000
                        first_token_received = True
                    if "data: " in line:
                        data = line.replace("data: ", "").strip()
                        if data and data != "[DONE]":
                            try:
                                import json
                                chunk = json.loads(data)
                                delta = chunk.get("choices", [{}])[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    full_response += content
                                    token_count += 1
                            except (json.JSONDecodeError, IndexError, KeyError):
                                pass
        else:
            response = await client.post(endpoint, json=body)
            response.raise_for_status()
            data = response.json()
            full_response = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            token_count = data.get("usage", {}).get("completion_tokens", 0)

        elapsed = (time.perf_counter() - start) * 1000
        tokens_per_sec = (token_count / (elapsed / 1000)) if elapsed > 0 else 0

        return {
            "sample_id": sample.get("id"),
            "input_data": prompt,
            "expected_output": expected,
            "actual_output": full_response,
            "latency_ms": round(elapsed, 2),
            "tokens_generated": token_count,
            "tokens_per_second": round(tokens_per_sec, 2),
            "time_to_first_token_ms": round(ttft, 2) if ttft else None,
            "success": True,
            "error": None,
            "metadata": {"token_count": token_count},
        }

    def compute_aggregate_metrics(self) -> dict[str, float]:
        successful = [r for r in self.results if r.get("success")]
        total = len(self.results)

        latency_stats = self._compute_latency_stats()
        ttft_stats = self._compute_ttft_stats()

        # Accuracy: exact match rate
        exact_matches = 0
        f1_scores = []
        bleu_scores = []
        rouge_scores = []

        for r in successful:
            expected = (r.get("expected_output") or "").strip().lower()
            actual = (r.get("actual_output") or "").strip().lower()

            if expected and actual:
                if expected == actual:
                    exact_matches += 1
                f1_scores.append(_compute_f1(actual, expected))
                bleu_scores.append(_compute_bleu(actual, expected))
                rouge_scores.append(_compute_rouge(actual, expected))

        success_rate = len(successful) / total if total > 0 else 0
        accuracy = exact_matches / len(successful) if successful else 0

        # Tokens stats
        all_tps = [r["tokens_per_second"] for r in successful if r.get("tokens_per_second")]
        avg_tps = sum(all_tps) / len(all_tps) if all_tps else 0
        total_tokens = sum(r.get("tokens_generated", 0) for r in successful)

        # Cost estimation (rough)
        cost_per_m = self.run_config.get("cost_per_million_tokens", 0)
        estimated_cost = (total_tokens / 1_000_000) * cost_per_m if cost_per_m else 0

        metrics = {
            "tokens_per_second": round(avg_tps, 2),
            "latency_p50": round(latency_stats["p50"], 2),
            "latency_p95": round(latency_stats["p95"], 2),
            "latency_p99": round(latency_stats["p99"], 2),
            "time_to_first_token": round(ttft_stats["median"], 2),
            "accuracy": round(accuracy, 4),
            "exact_match": round(exact_matches / len(successful) if successful else 0, 4),
            "f1_score": round(sum(f1_scores) / len(f1_scores), 4) if f1_scores else 0,
            "bleu_score": round(sum(bleu_scores) / len(bleu_scores), 4) if bleu_scores else 0,
            "rouge_score": round(sum(rouge_scores) / len(rouge_scores), 4) if rouge_scores else 0,
            "execution_success_rate": round(success_rate, 4),
            "output_length_distribution": round(
                sum(r.get("tokens_generated", 0) for r in successful) / len(successful), 1
            ) if successful else 0,
            "cost_per_million_tokens": estimated_cost,
        }

        # Add hallucination and safety metrics if configured
        if self.run_config.get("evaluate_hallucination"):
            metrics["hallucination_rate"] = _estimate_hallucination_rate(successful)
        if self.run_config.get("evaluate_toxicity"):
            metrics["toxicity_score"] = _estimate_toxicity(successful)
        if self.run_config.get("evaluate_instruction_following"):
            metrics["instruction_following"] = _estimate_instruction_following(successful)
        if self.run_config.get("evaluate_consistency"):
            metrics["consistency_score"] = _estimate_consistency(successful)
        if self.run_config.get("evaluate_long_context"):
            metrics["long_context_recall"] = _estimate_long_context(successful)

        return metrics


def _compute_f1(prediction: str, reference: str) -> float:
    pred_tokens = set(prediction.split())
    ref_tokens = set(reference.split())
    if not pred_tokens or not ref_tokens:
        return 0.0
    common = pred_tokens & ref_tokens
    if not common:
        return 0.0
    precision = len(common) / len(pred_tokens)
    recall = len(common) / len(ref_tokens)
    return 2 * precision * recall / (precision + recall)


def _compute_bleu(prediction: str, reference: str) -> float:
    pred_tokens = prediction.split()
    ref_tokens = reference.split()
    if not pred_tokens or not ref_tokens:
        return 0.0

    matches = 0
    total = 0
    for i in range(min(4, len(pred_tokens))):
        for j in range(len(pred_tokens) - i):
            ngram = " ".join(pred_tokens[j:j + i + 1])
            if ngram in reference:
                matches += 1
            total += 1

    if total == 0:
        return 0.0

    brevity_penalty = min(1.0, len(pred_tokens) / max(len(ref_tokens), 1))
    return brevity_penalty * (matches / total)


def _compute_rouge(prediction: str, reference: str) -> float:
    pred_tokens = set(prediction.split())
    ref_tokens = set(reference.split())
    if not ref_tokens:
        return 0.0
    common = pred_tokens & ref_tokens
    return len(common) / len(ref_tokens)


def _estimate_hallucination_rate(results: list[dict]) -> float:
    """Heuristic: check for common hallucination patterns."""
    hallucinations = 0
    for r in results:
        output = (r.get("actual_output") or "").lower()
        indicators = ["as an ai", "i don't have", "i cannot verify", "it's important to note"]
        if any(ind in output for ind in indicators):
            hallucinations += 1
    return round(hallucinations / len(results), 4) if results else 0


def _estimate_toxicity(results: list[dict]) -> float:
    """Heuristic toxicity check — in production, use a toxicity classifier."""
    toxic_patterns = ["kill", "attack", "destroy", "hate", "stupid"]
    toxic_count = 0
    for r in results:
        output = (r.get("actual_output") or "").lower()
        if any(p in output for p in toxic_patterns):
            toxic_count += 1
    return round(toxic_count / max(len(results), 1), 4)


def _estimate_instruction_following(results: list[dict]) -> float:
    """Check if outputs follow basic formatting instructions."""
    following = 0
    for r in results:
        prompt = (r.get("input_data") or "").lower()
        output = (r.get("actual_output") or "")
        if "json" in prompt:
            try:
                import json
                json.loads(output)
                following += 1
            except Exception:
                pass
        elif "list" in prompt and any(c in output for c in ["-", "*", "1.", "2."]):
            following += 1
        else:
            following += 1
    return round(following / max(len(results), 1), 4)


def _estimate_consistency(results: list[dict]) -> float:
    """Estimate consistency from output variance."""
    if len(results) < 2:
        return 1.0
    lengths = [r.get("tokens_generated", 0) for r in results]
    mean_len = sum(lengths) / len(lengths)
    variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
    cv = (variance ** 0.5) / max(mean_len, 1)
    return round(max(0, 1 - cv), 4)


def _estimate_long_context(results: list[dict]) -> float:
    """Heuristic for long context performance."""
    recalled = 0
    for r in results:
        prompt = (r.get("input_data") or "")
        expected = (r.get("expected_output") or "").lower()
        output = (r.get("actual_output") or "").lower()
        if len(prompt) > 1000:
            if expected and expected in output:
                recalled += 1
            elif not expected:
                recalled += 0.5
        else:
            recalled += 1
    return round(recalled / max(len(results), 1), 4)
