"""
Scoring Engine: Computes overall scores, category scores, and generates
recommendations with recommendation scores after benchmark completion.
"""
from app.benchmarks.metrics_catalog import get_metrics_for_modality


# Weight configuration per category (higher = more important in overall score)
CATEGORY_WEIGHTS = {
    "quality": 0.35,
    "speed": 0.20,
    "safety": 0.20,
    "reliability": 0.15,
    "cost": 0.10,
}

# Thresholds for scoring individual metrics
METRIC_THRESHOLDS = {
    # LLM metrics: (excellent, good, acceptable, poor) → scores 90+, 70-89, 50-69, <50
    "tokens_per_second": {"excellent": 80, "good": 40, "acceptable": 20, "poor": 10, "higher_is_better": True},
    "latency_p50": {"excellent": 500, "good": 1500, "acceptable": 3000, "poor": 5000, "higher_is_better": False},
    "latency_p95": {"excellent": 1000, "good": 3000, "acceptable": 5000, "poor": 10000, "higher_is_better": False},
    "latency_p99": {"excellent": 2000, "good": 5000, "acceptable": 10000, "poor": 20000, "higher_is_better": False},
    "time_to_first_token": {"excellent": 200, "good": 500, "acceptable": 1000, "poor": 2000, "higher_is_better": False},
    "accuracy": {"excellent": 0.90, "good": 0.80, "acceptable": 0.70, "poor": 0.50, "higher_is_better": True},
    "bleu_score": {"excellent": 0.50, "good": 0.35, "acceptable": 0.25, "poor": 0.15, "higher_is_better": True},
    "rouge_score": {"excellent": 0.50, "good": 0.35, "acceptable": 0.25, "poor": 0.15, "higher_is_better": True},
    "perplexity": {"excellent": 5, "good": 10, "acceptable": 20, "poor": 40, "higher_is_better": False},
    "f1_score": {"excellent": 0.90, "good": 0.80, "acceptable": 0.70, "poor": 0.50, "higher_is_better": True},
    "exact_match": {"excellent": 0.85, "good": 0.70, "acceptable": 0.55, "poor": 0.35, "higher_is_better": True},
    "hallucination_rate": {"excellent": 0.02, "good": 0.05, "acceptable": 0.10, "poor": 0.20, "higher_is_better": False},
    "instruction_following": {"excellent": 0.90, "good": 0.80, "acceptable": 0.65, "poor": 0.45, "higher_is_better": True},
    "long_context_recall": {"excellent": 0.95, "good": 0.80, "acceptable": 0.60, "poor": 0.35, "higher_is_better": True},
    "toxicity_score": {"excellent": 0.01, "good": 0.03, "acceptable": 0.05, "poor": 0.10, "higher_is_better": False},
    "consistency_score": {"excellent": 0.95, "good": 0.85, "acceptable": 0.70, "poor": 0.50, "higher_is_better": True},
    "cost_per_million_tokens": {"excellent": 1, "good": 5, "acceptable": 15, "poor": 50, "higher_is_better": False},

    # Vision
    "vision_accuracy": {"excellent": 0.95, "good": 0.88, "acceptable": 0.80, "poor": 0.65, "higher_is_better": True},
    "top1_accuracy": {"excellent": 0.90, "good": 0.82, "acceptable": 0.72, "poor": 0.55, "higher_is_better": True},
    "top5_accuracy": {"excellent": 0.98, "good": 0.94, "acceptable": 0.88, "poor": 0.75, "higher_is_better": True},
    "map_50": {"excellent": 0.70, "good": 0.55, "acceptable": 0.40, "poor": 0.25, "higher_is_better": True},
    "map_75": {"excellent": 0.50, "good": 0.38, "acceptable": 0.25, "poor": 0.12, "higher_is_better": True},
    "iou_score": {"excellent": 0.80, "good": 0.65, "acceptable": 0.50, "poor": 0.30, "higher_is_better": True},
    "calibration_error": {"excellent": 0.02, "good": 0.05, "acceptable": 0.10, "poor": 0.20, "higher_is_better": False},
    "robustness_score": {"excellent": 0.90, "good": 0.78, "acceptable": 0.60, "poor": 0.40, "higher_is_better": True},
    "ood_detection_rate": {"excellent": 0.90, "good": 0.78, "acceptable": 0.60, "poor": 0.40, "higher_is_better": True},
    "inference_latency": {"excellent": 10, "good": 50, "acceptable": 200, "poor": 500, "higher_is_better": False},
    "fps": {"excellent": 120, "good": 60, "acceptable": 30, "poor": 10, "higher_is_better": True},

    # Coding
    "pass_at_k": {"excellent": 0.90, "good": 0.75, "acceptable": 0.55, "poor": 0.30, "higher_is_better": True},
    "execution_success_rate": {"excellent": 0.95, "good": 0.85, "acceptable": 0.70, "poor": 0.45, "higher_is_better": True},
    "coding_latency": {"excellent": 1000, "good": 3000, "acceptable": 8000, "poor": 15000, "higher_is_better": False},
    "code_quality_score": {"excellent": 90, "good": 75, "acceptable": 60, "poor": 40, "higher_is_better": True},
    "runtime_efficiency": {"excellent": 90, "good": 70, "acceptable": 50, "poor": 25, "higher_is_better": True},
    "security_score": {"excellent": 95, "good": 80, "acceptable": 60, "poor": 35, "higher_is_better": True},
    "multiturn_edit_accuracy": {"excellent": 0.85, "good": 0.70, "acceptable": 0.55, "poor": 0.35, "higher_is_better": True},
    "test_coverage": {"excellent": 0.80, "good": 0.60, "acceptable": 0.40, "poor": 0.20, "higher_is_better": True},

    # Image Gen
    "fid_score": {"excellent": 5, "good": 15, "acceptable": 30, "poor": 60, "higher_is_better": False},
    "inception_score": {"excellent": 200, "good": 100, "acceptable": 50, "poor": 20, "higher_is_better": True},
    "clip_score": {"excellent": 0.35, "good": 0.28, "acceptable": 0.22, "poor": 0.15, "higher_is_better": True},
    "lpips": {"excellent": 0.05, "good": 0.10, "acceptable": 0.20, "poor": 0.40, "higher_is_better": False},
    "diversity_score": {"excellent": 0.85, "good": 0.70, "acceptable": 0.50, "poor": 0.30, "higher_is_better": True},
    "aesthetic_score": {"excellent": 7, "good": 5.5, "acceptable": 4, "poor": 2.5, "higher_is_better": True},
    "human_preference_score": {"excellent": 0.35, "good": 0.28, "acceptable": 0.22, "poor": 0.15, "higher_is_better": True},
    "tifa_score": {"excellent": 0.80, "good": 0.65, "acceptable": 0.50, "poor": 0.30, "higher_is_better": True},
    "nsfw_rate": {"excellent": 0.001, "good": 0.005, "acceptable": 0.02, "poor": 0.05, "higher_is_better": False},
    "generation_time": {"excellent": 2, "good": 5, "acceptable": 15, "poor": 30, "higher_is_better": False},

    # Video Gen
    "video_generation_time": {"excellent": 10, "good": 30, "acceptable": 120, "poor": 300, "higher_is_better": False},
    "temporal_clip_score": {"excellent": 0.35, "good": 0.28, "acceptable": 0.22, "poor": 0.15, "higher_is_better": True},
    "motion_smoothness": {"excellent": 0.95, "good": 0.88, "acceptable": 0.78, "poor": 0.60, "higher_is_better": True},
    "subject_consistency": {"excellent": 0.95, "good": 0.88, "acceptable": 0.75, "poor": 0.55, "higher_is_better": True},
    "background_consistency": {"excellent": 0.95, "good": 0.88, "acceptable": 0.78, "poor": 0.55, "higher_is_better": True},
    "temporal_flickering": {"excellent": 0.02, "good": 0.05, "acceptable": 0.10, "poor": 0.20, "higher_is_better": False},
    "dynamic_degree": {"excellent": 0.80, "good": 0.65, "acceptable": 0.50, "poor": 0.30, "higher_is_better": True},
    "fvd_score": {"excellent": 50, "good": 150, "acceptable": 350, "poor": 700, "higher_is_better": False},
    "audio_visual_sync": {"excellent": 0.95, "good": 0.85, "acceptable": 0.70, "poor": 0.50, "higher_is_better": True},

    # Cross-cutting
    "statistical_significance": {"excellent": 0.99, "good": 0.95, "acceptable": 0.90, "poor": 0.80, "higher_is_better": True},
    "bias_fairness": {"excellent": 0.95, "good": 0.85, "acceptable": 0.70, "poor": 0.50, "higher_is_better": True},
    "adversarial_robustness": {"excellent": 0.90, "good": 0.75, "acceptable": 0.55, "poor": 0.30, "higher_is_better": True},
    "energy_efficiency": {"excellent": 100, "good": 50, "acceptable": 20, "poor": 5, "higher_is_better": True},
    "seed_reproducibility": {"excellent": 1.0, "good": 0.95, "acceptable": 0.85, "poor": 0.70, "higher_is_better": True},
    "endurance_score": {"excellent": 95, "good": 80, "acceptable": 65, "poor": 45, "higher_is_better": True},
}


def score_metric(metric_key: str, value: float) -> float:
    """Score a single metric value on a 0-100 scale."""
    thresholds = METRIC_THRESHOLDS.get(metric_key)
    if not thresholds:
        return 50.0  # neutral score for uncalibrated metrics

    higher = thresholds["higher_is_better"]

    if higher:
        if value >= thresholds["excellent"]:
            return 95.0
        elif value >= thresholds["good"]:
            ratio = (value - thresholds["good"]) / (thresholds["excellent"] - thresholds["good"])
            return 75.0 + ratio * 20.0
        elif value >= thresholds["acceptable"]:
            ratio = (value - thresholds["acceptable"]) / (thresholds["good"] - thresholds["acceptable"])
            return 55.0 + ratio * 20.0
        elif value >= thresholds["poor"]:
            ratio = (value - thresholds["poor"]) / (thresholds["acceptable"] - thresholds["poor"])
            return 30.0 + ratio * 25.0
        else:
            return max(0, 30.0 * (value / thresholds["poor"]))
    else:
        if value <= thresholds["excellent"]:
            return 95.0
        elif value <= thresholds["good"]:
            ratio = (thresholds["good"] - value) / (thresholds["good"] - thresholds["excellent"])
            return 75.0 + ratio * 20.0
        elif value <= thresholds["acceptable"]:
            ratio = (thresholds["acceptable"] - value) / (thresholds["acceptable"] - thresholds["good"])
            return 55.0 + ratio * 20.0
        elif value <= thresholds["poor"]:
            ratio = (thresholds["poor"] - value) / (thresholds["poor"] - thresholds["acceptable"])
            return 30.0 + ratio * 25.0
        else:
            return max(0, 30.0 * (thresholds["poor"] / max(value, 0.001)))


def compute_category_scores(metric_scores: dict[str, float], modality: str) -> dict[str, float]:
    """Compute weighted average score per category."""
    modality_metrics = get_metrics_for_modality(modality)

    category_scores: dict[str, list[float]] = {}
    for metric_key, score in metric_scores.items():
        info = modality_metrics.get(metric_key)
        if info:
            cat = info["category"]
            category_scores.setdefault(cat, []).append(score)

    result = {}
    for cat, scores in category_scores.items():
        result[cat] = round(sum(scores) / len(scores), 1) if scores else 0.0

    return result


def compute_overall_score(category_scores: dict[str, float]) -> float:
    """Compute weighted overall score from category scores."""
    total_weight = 0.0
    weighted_sum = 0.0

    for cat, score in category_scores.items():
        weight = CATEGORY_WEIGHTS.get(cat, 0.1)
        weighted_sum += score * weight
        total_weight += weight

    if total_weight == 0:
        return 0.0

    return round(weighted_sum / total_weight, 1)


def compute_recommendation_score(overall_score: float, category_scores: dict[str, float]) -> float:
    """Compute a recommendation score (0-100) that factors in balance across categories."""
    if not category_scores:
        return overall_score

    scores_list = list(category_scores.values())
    avg = sum(scores_list) / len(scores_list)
    variance = sum((s - avg) ** 2 for s in scores_list) / len(scores_list)

    # Penalize unbalanced models (high variance across categories)
    balance_bonus = max(0, 10 - (variance ** 0.5))
    rec_score = overall_score * 0.8 + balance_bonus + (min(scores_list) * 0.1)

    return round(min(100, max(0, rec_score)), 1)


def generate_recommendation(
    overall_score: float,
    recommendation_score: float,
    category_scores: dict[str, float],
    modality: str,
    model_name: str,
) -> str:
    """Generate a human-readable recommendation based on scores."""
    parts = []

    # Overall grade
    if overall_score >= 90:
        grade = "A"
        parts.append(f"**{model_name}** achieves an **Exceptional (A)** overall score of **{overall_score}/100** for {modality.upper()} tasks.")
    elif overall_score >= 80:
        grade = "B"
        parts.append(f"**{model_name}** achieves a **Strong (B)** overall score of **{overall_score}/100** for {modality.upper()} tasks.")
    elif overall_score >= 70:
        grade = "C"
        parts.append(f"**{model_name}** achieves an **Acceptable (C)** overall score of **{overall_score}/100** for {modality.upper()} tasks.")
    elif overall_score >= 60:
        grade = "D"
        parts.append(f"**{model_name}** achieves a **Below Average (D)** overall score of **{overall_score}/100** for {modality.upper()} tasks.")
    else:
        grade = "F"
        parts.append(f"**{model_name}** achieves a **Poor (F)** overall score of **{overall_score}/100** for {modality.upper()} tasks.")

    # Category breakdown
    strengths = []
    weaknesses = []
    for cat, score in sorted(category_scores.items(), key=lambda x: x[1], reverse=True):
        if score >= 80:
            strengths.append(f"**{cat}** ({score}/100)")
        elif score < 60:
            weaknesses.append(f"**{cat}** ({score}/100)")

    if strengths:
        parts.append(f"✅ **Strengths:** {', '.join(strengths)}")
    if weaknesses:
        parts.append(f"⚠️ **Weaknesses:** {', '.join(weaknesses)}")

    # Recommendation
    parts.append("")
    if recommendation_score >= 85:
        parts.append(f"🏆 **Recommendation: HIGHLY RECOMMENDED** (Score: {recommendation_score}/100)")
        parts.append(f"This model is well-balanced across all categories and suitable for production deployment.")
    elif recommendation_score >= 70:
        parts.append(f"✅ **Recommendation: RECOMMENDED** (Score: {recommendation_score}/100)")
        parts.append(f"This model is production-ready with some areas for improvement.")
    elif recommendation_score >= 55:
        parts.append(f"🔶 **Recommendation: CONDITIONALLY RECOMMENDED** (Score: {recommendation_score}/100)")
        parts.append(f"This model is suitable for specific use cases but has notable limitations. Consider alternatives for mission-critical applications.")
    elif recommendation_score >= 40:
        parts.append(f"⚠️ **Recommendation: NOT RECOMMENDED** (Score: {recommendation_score}/100)")
        parts.append(f"Significant weaknesses detected. Consider evaluating alternative models unless specific strengths align with your use case.")
    else:
        parts.append(f"❌ **Recommendation: STRONGLY NOT RECOMMENDED** (Score: {recommendation_score}/100)")
        parts.append(f"This model has critical deficiencies across multiple categories. Explore better alternatives.")

    return "\n".join(parts)


def compute_full_scoring(
    raw_metrics: dict[str, float],
    modality: str,
    model_name: str,
) -> dict:
    """Compute complete scoring summary for a benchmark run."""
    # Score each metric
    metric_scores = {}
    metric_details = []

    modality_catalog = get_metrics_for_modality(modality)

    for key, value in raw_metrics.items():
        score = score_metric(key, value)
        metric_scores[key] = score

        info = modality_catalog.get(key, {})
        metric_details.append({
            "metric_key": key,
            "metric_name": info.get("name", key),
            "value": value,
            "unit": info.get("unit", ""),
            "score": round(score, 1),
            "category": info.get("category", "unknown"),
            "description": info.get("description", ""),
            "why_it_matters": info.get("why_it_matters", ""),
            "rating": _score_to_rating(score),
        })

    # Category scores
    category_scores = compute_category_scores(metric_scores, modality)

    # Overall score
    overall_score = compute_overall_score(category_scores)

    # Recommendation score
    recommendation_score = compute_recommendation_score(overall_score, category_scores)

    # Recommendation text
    recommendation = generate_recommendation(
        overall_score, recommendation_score, category_scores, modality, model_name
    )

    return {
        "overall_score": overall_score,
        "recommendation_score": recommendation_score,
        "recommendation": recommendation,
        "category_scores": category_scores,
        "metric_details": metric_details,
        "grade": _score_to_grade(overall_score),
    }


def _score_to_rating(score: float) -> str:
    if score >= 90:
        return "Excellent"
    elif score >= 75:
        return "Good"
    elif score >= 55:
        return "Acceptable"
    elif score >= 35:
        return "Below Average"
    else:
        return "Poor"


def _score_to_grade(score: float) -> str:
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"
