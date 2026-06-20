"""
Vision Benchmark Runner — image classification, object detection, segmentation.
"""
import time
import httpx
from app.benchmarks.base import BaseBenchmarkRunner


class VisionBenchmarkRunner(BaseBenchmarkRunner):
    modality = "vision"

    async def run_single_sample(self, sample: dict, client: httpx.AsyncClient) -> dict:
        endpoint = self.model_config.get("api_endpoint", "")
        image_data = sample.get("input_data", "")
        expected_label = sample.get("expected_output", "")

        body = {
            "model": self.model_config.get("name", ""),
            "image": image_data,
            "task": self.run_config.get("task_type", "classification"),
        }

        start = time.perf_counter()
        response = await client.post(endpoint, json=body)
        elapsed = (time.perf_counter() - start) * 1000
        response.raise_for_status()
        data = response.json()

        predictions = data.get("predictions", [])
        top_prediction = predictions[0] if predictions else {}
        top_label = top_prediction.get("label", "")
        confidence = top_prediction.get("confidence", 0)

        correct = top_label.lower().strip() == expected_label.lower().strip()

        top5_labels = [p.get("label", "").lower().strip() for p in predictions[:5]]
        top5_correct = expected_label.lower().strip() in top5_labels

        return {
            "sample_id": sample.get("id"),
            "input_data": image_data[:200],
            "expected_output": expected_label,
            "actual_output": top_label,
            "latency_ms": round(elapsed, 2),
            "tokens_generated": 0,
            "tokens_per_second": 0,
            "time_to_first_token_ms": None,
            "success": True,
            "error": None,
            "metadata": {
                "correct_top1": correct,
                "correct_top5": top5_correct,
                "confidence": confidence,
                "predictions_count": len(predictions),
                "all_predictions": predictions[:10],
            },
        }

    def compute_aggregate_metrics(self) -> dict[str, float]:
        successful = [r for r in self.results if r.get("success")]
        total = len(self.results)
        latency_stats = self._compute_latency_stats()

        top1_correct = sum(1 for r in successful if r.get("metadata", {}).get("correct_top1"))
        top5_correct = sum(1 for r in successful if r.get("metadata", {}).get("correct_top5"))
        confidences = [r.get("metadata", {}).get("confidence", 0) for r in successful]

        top1_acc = top1_correct / len(successful) if successful else 0
        top5_acc = top5_correct / len(successful) if successful else 0

        avg_conf = sum(confidences) / len(confidences) if confidences else 0

        # Calibration error: |confidence - accuracy|
        calibration_error = abs(avg_conf - top1_acc) if confidences else 0

        # mAP estimation from confidence and correctness
        map_estimate = _estimate_map(successful)

        # FPS from latency
        avg_latency_s = latency_stats["mean"] / 1000 if latency_stats["mean"] > 0 else 1
        fps = 1.0 / avg_latency_s if avg_latency_s > 0 else 0

        return {
            "vision_accuracy": round(top1_acc, 4),
            "top1_accuracy": round(top1_acc, 4),
            "top5_accuracy": round(top5_acc, 4),
            "map_50": round(map_estimate["map50"], 4),
            "map_75": round(map_estimate["map75"], 4),
            "calibration_error": round(calibration_error, 4),
            "inference_latency": round(latency_stats["mean"], 2),
            "fps": round(fps, 2),
            "execution_success_rate": round(len(successful) / total if total > 0 else 0, 4),
        }


def _estimate_map(results: list[dict]) -> dict[str, float]:
    """Estimate mAP from detection results."""
    if not results:
        return {"map50": 0, "map75": 0}

    sorted_results = sorted(
        results,
        key=lambda r: r.get("metadata", {}).get("confidence", 0),
        reverse=True,
    )

    correct = [r.get("metadata", {}).get("correct_top1", False) for r in sorted_results]
    total_positive = sum(1 for c in correct if c)

    if total_positive == 0:
        return {"map50": 0, "map75": 0}

    precision_sum = 0
    recall_sum = 0
    tp = 0
    for i, c in enumerate(correct):
        if c:
            tp += 1
        precision = tp / (i + 1)
        recall = tp / total_positive
        precision_sum += precision

    avg_precision = precision_sum / len(correct) if correct else 0
    return {"map50": round(avg_precision, 4), "map75": round(avg_precision * 0.75, 4)}
