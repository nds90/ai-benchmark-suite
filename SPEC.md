# AI Benchmark Suite — Technical Specification

## 1. Overview

AI Benchmark Suite is a full-stack web application for evaluating AI models across five modalities: **LLM**, **Vision**, **Coding**, **Image Generation**, and **Video Generation**. It provides standardized benchmarking, a weighted scoring engine, actionable recommendations, and a leaderboard for cross-model comparison.

### 1.1 Design Goals

- **Modality-agnostic**: A single pipeline handles LLM text, vision classification/detection, code generation, image synthesis, and video generation.
- **Reproducible**: Seed-based reproducibility, statistical significance testing, and hardware profiling tag every run.
- **Production-grade**: Encrypted API keys, background job execution, real-time progress, Docker deployment.
- **Interpretable**: Every metric includes a human-readable "Why It Matters" explanation; every run produces a scored recommendation.

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Frontend (React 18 + TypeScript + Vite + TailwindCSS)      │
│  ┌─────────┐ ┌────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │Dashboard │ │Models  │ │Datasets  │ │RunBenchmark      │  │
│  └────┬─────┘ └───┬────┘ └────┬─────┘ └────────┬─────────┘  │
│  ┌────┴─────┐ ┌───┴──────────┴────────────────┴─────────┐  │
│  │Results   │ │ResultDetail │ Leaderboard │ Hardware     │  │
│  └──────────┘ └──────────────────────────────────────────┘  │
│                       │  HTTP / WebSocket                    │
└───────────────────────┼─────────────────────────────────────┘
                        ▼
┌───────────────────────────────────────────────────────────────┐
│  Backend (FastAPI + Python 3.12)                              │
│  ┌──────────┐  ┌───────────────┐  ┌───────────────────────┐  │
│  │ Routers  │  │ Benchmark     │  │ Scoring Engine        │  │
│  │ (REST)   │──│ Runners       │──│ (score, grade,        │  │
│  │          │  │ (per modality)│  │  recommend)           │  │
│  └──────────┘  └───────┬───────┘  └───────────────────────┘  │
│                        │                                      │
│  ┌─────────────────────┼──────────────────────────────────┐  │
│  │ Celery Workers      │  Redis (broker)                   │  │
│  │ (async benchmark    │                                   │  │
│  │  execution)         │                                   │  │
│  └─────────────────────┘                                   │  │
│                        │                                    │
│  ┌─────────────────────┼────────────────────────────────┐  │
│  │ PostgreSQL 16       │  (SQLAlchemy + Alembic)         │  │
│  └─────────────────────┘                                 │  │
└───────────────────────────────────────────────────────────┘
```

### 2.1 Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Language | Python | 3.12+ |
| Backend Framework | FastAPI | 0.115 |
| ORM | SQLAlchemy (async) | 2.0 |
| Migrations | Alembic | 1.13 |
| Task Queue | Celery | 5.4 |
| Broker / Cache | Redis | 7 |
| Database | PostgreSQL | 16 |
| Frontend Framework | React | 18 |
| Language | TypeScript | 5 |
| Bundler | Vite | 4.5 |
| Styling | TailwindCSS | 3.3 |
| Charts | Recharts | 2.10 |
| Icons | lucide-react | 0.294 |
| HTTP Client | Axios | 1.6 |
| Routing | React Router | 6.20 |
| Containerization | Docker + docker-compose | — |

---

## 3. Data Model

### 3.1 Entity Relationship Diagram

```
AIModel 1──────N BenchmarkRun N──────1 Dataset
                      │
                      1
                      │
                      N
               BenchmarkResult 1──────N MetricResult
                      │
              HardwareProfile (standalone, tagged per run)
```

### 3.2 `ai_models` — Registered AI Models

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `name` | String(255) | NOT NULL | Display name |
| `provider` | Enum(ModelProvider) | NOT NULL | Provider vendor |
| `model_type` | Enum(ModelType) | NOT NULL | Target modality |
| `api_endpoint` | String(1024) | nullable | API base URL |
| `api_key_encrypted` | Text | nullable | AES-256 encrypted API key |
| `version` | String(100) | nullable | Model version string |
| `parameters_count` | String(50) | nullable | Human-readable param count (e.g. "70B") |
| `description` | Text | nullable | Free-text description |
| `tags` | JSON | default `[]` | Arbitrary tags |
| `config` | JSON | default `{}` | Provider-specific configuration |
| `created_at` | DateTime | server default `now()` | Creation timestamp |
| `updated_at` | DateTime | server default `now()`, on-update | Last modification timestamp |

**ModelType Enum**: `llm`, `vision`, `coding`, `image_gen`, `video_gen`

**ModelProvider Enum**: `openai`, `anthropic`, `google`, `meta`, `huggingface`, `local`, `custom`, `mistral`, `cohere`, `replicate`, `stability`, `other`

### 3.3 `datasets` — Benchmark Datasets

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `name` | String(255) | NOT NULL | Dataset name |
| `dataset_type` | Enum(DatasetType) | NOT NULL | Benchmark standard type |
| `description` | Text | nullable | Description |
| `target_modality` | String(50) | nullable | Target modality filter |
| `sample_count` | Integer | default 0 | Number of samples |
| `config` | JSON | default `{}` | Dataset-specific configuration |
| `is_builtin` | Integer | default 0 | 1 if built-in, 0 if custom |
| `file_path` | String(1024) | nullable | Path to uploaded data file |
| `created_at` | DateTime | server default `now()` | Creation timestamp |

**Relationships**: `samples` → `DatasetSample` (one-to-many, cascade delete)

**DatasetType Enum**: `mmlu`, `humaneval`, `mbpp`, `gsm8k`, `truthfulqa`, `coco`, `imagenet`, `bigcodebench`, `swebench`, `ifeval`, `custom`, `image_gen`, `video_gen`

### 3.4 `dataset_samples` — Individual Samples

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `dataset_id` | Integer | FK → `datasets.id`, NOT NULL | Parent dataset |
| `input_data` | Text | nullable | Input prompt / data |
| `expected_output` | Text | nullable | Ground truth |
| `metadata` | JSON | default `{}` | Sample metadata |
| `difficulty` | Float | default 0.5 | Difficulty rating (0.0–1.0) |
| `created_at` | DateTime | server default `now()` | Creation timestamp |

### 3.5 `benchmark_runs` — Benchmark Executions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `name` | String(255) | NOT NULL | Run display name |
| `model_id` | Integer | FK → `ai_models.id`, NOT NULL | Target model |
| `dataset_id` | Integer | FK → `datasets.id`, NOT NULL | Benchmark dataset |
| `modality` | String(50) | NOT NULL | Modality for this run |
| `status` | Enum(RunStatus) | default `pending` | Execution state |
| `config` | JSON | default `{}` | Run configuration |
| `progress` | Float | default 0.0 | Progress percentage (0–100) |
| `started_at` | DateTime | nullable | Execution start |
| `completed_at` | DateTime | nullable | Execution end |
| `error_message` | Text | nullable | Error details on failure |
| `total_samples` | Integer | default 0 | Total samples to process |
| `processed_samples` | Integer | default 0 | Samples processed so far |
| `overall_score` | Float | nullable | Weighted overall score (0–100) |
| `recommendation` | Text | nullable | Generated recommendation text |
| `recommendation_score` | Float | nullable | Recommendation score (0–100) |
| `metric_summary` | JSON | default `{}` | Aggregated metric results |
| `created_at` | DateTime | server default `now()` | Creation timestamp |

**Relationships**: `results` → `BenchmarkResult` (one-to-many, cascade delete)

**RunStatus Enum**: `pending`, `running`, `completed`, `failed`, `cancelled`

### 3.6 `benchmark_results` — Per-Sample Results

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `run_id` | Integer | FK → `benchmark_runs.id`, NOT NULL | Parent run |
| `sample_id` | Integer | nullable | Source sample ID |
| `input_data` | Text | nullable | Input that was sent |
| `expected_output` | Text | nullable | Expected answer |
| `actual_output` | Text | nullable | Model response |
| `latency_ms` | Float | nullable | Total latency in milliseconds |
| `tokens_generated` | Integer | nullable | Output token count |
| `tokens_per_second` | Float | nullable | Generation speed |
| `time_to_first_token_ms` | Float | nullable | TTFT in milliseconds |
| `success` | Boolean | default true | Whether the call succeeded |
| `error` | Text | nullable | Error message if failed |
| `metadata` | JSON | default `{}` | Additional result data |
| `created_at` | DateTime | server default `now()` | Creation timestamp |

**Relationships**: `metrics` → `MetricResult` (one-to-many, cascade delete)

### 3.7 `metric_results` — Per-Sample Metric Values

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `result_id` | Integer | FK → `benchmark_results.id`, NOT NULL | Parent result |
| `metric_name` | String(100) | NOT NULL | Metric key |
| `metric_category` | String(50) | nullable | Category (quality/speed/safety/reliability/cost) |
| `value` | Float | nullable | Raw metric value |
| `unit` | String(50) | nullable | Unit of measurement |
| `description` | Text | nullable | Metric description |
| `why_it_matters` | Text | nullable | Human-readable explanation |
| `score` | Float | nullable | Normalized score (0–100) |
| `max_score` | Float | default 100.0 | Maximum possible score |
| `created_at` | DateTime | server default `now()` | Creation timestamp |

### 3.8 `hardware_profiles` — System Hardware Snapshots

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | Integer | PK, auto-increment | Unique identifier |
| `name` | String(255) | nullable | Profile name |
| `cpu_model` | String(255) | nullable | CPU model string |
| `cpu_cores` | Integer | nullable | Physical core count |
| `cpu_threads` | Integer | nullable | Logical thread count |
| `ram_total_gb` | Float | nullable | Total RAM in GB |
| `gpu_model` | String(255) | nullable | GPU model string |
| `gpu_vram_gb` | Float | nullable | GPU VRAM in GB |
| `gpu_count` | Integer | default 1 | Number of GPUs |
| `os_info` | String(255) | nullable | Operating system |
| `python_version` | String(50) | nullable | Python version |
| `cuda_version` | String(50) | nullable | CUDA version |
| `detected_at` | DateTime | server default `now()` | Detection timestamp |
| `metadata` | JSON | default `{}` | Additional hardware data |

---

## 4. API Specification

Base URL: `/api`

### 4.1 Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Returns service health status |

### 4.2 Models

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/models/` | List all models. Query params: `model_type`, `provider`, `search` |
| `POST` | `/api/models/` | Register a new model. Accepts `api_key` (plaintext, encrypted at rest) |
| `GET` | `/api/models/{id}` | Get a single model by ID |
| `PUT` | `/api/models/{id}` | Update model fields. Accepts `api_key` for rotation |
| `DELETE` | `/api/models/{id}` | Delete a model and cascade its runs |

**Create/Update Payload**:
```json
{
  "name": "string (required)",
  "provider": "openai|anthropic|google|meta|huggingface|local|custom|mistral|cohere|replicate|stability|other",
  "model_type": "llm|vision|coding|image_gen|video_gen",
  "api_endpoint": "string (optional)",
  "api_key": "string (optional, write-only)",
  "version": "string (optional)",
  "parameters_count": "string (optional)",
  "description": "string (optional)"
}
```

### 4.3 Datasets

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/datasets/` | List all datasets. Query params: `target_modality`, `is_builtin` |
| `POST` | `/api/datasets/` | Create a custom dataset |
| `GET` | `/api/datasets/builtin` | List only built-in benchmark datasets |
| `GET` | `/api/datasets/{id}` | Get a single dataset by ID |
| `DELETE` | `/api/datasets/{id}` | Delete a custom dataset (built-ins protected) |
| `GET` | `/api/datasets/{id}/samples` | List samples. Query params: `limit`, `offset` |
| `POST` | `/api/datasets/{id}/samples` | Add a single sample |
| `POST` | `/api/datasets/{id}/upload` | Bulk upload samples (multipart: JSON, JSONL, CSV) |

**Create Payload**:
```json
{
  "name": "string (required)",
  "dataset_type": "mmlu|humaneval|mbpp|gsm8k|truthfulqa|coco|imagenet|bigcodebench|swebench|ifeval|custom|image_gen|video_gen",
  "description": "string (optional)",
  "target_modality": "llm|vision|coding|image_gen|video_gen"
}
```

**Sample Payload**:
```json
{
  "input_data": "string",
  "expected_output": "string",
  "metadata": {},
  "difficulty": 0.5
}
```

### 4.4 Benchmarks

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/benchmarks/` | List benchmark runs. Query params: `status`, `modality`, `model_id`, `limit`, `offset` |
| `POST` | `/api/benchmarks/` | Create and enqueue a new benchmark run |
| `GET` | `/api/benchmarks/{id}` | Get run details including progress |
| `GET` | `/api/benchmarks/{id}/results` | Get per-sample results. Query params: `limit` |
| `POST` | `/api/benchmarks/{id}/cancel` | Cancel a running benchmark |

**Create Payload**:
```json
{
  "name": "string (required)",
  "model_id": 1,
  "dataset_id": 1,
  "config": {
    "concurrency": 5,
    "num_runs": 3,
    "warmup_iterations": 2,
    "max_retries": 3,
    "max_tokens": 2048,
    "temperature": 0.7,
    "timeout": 120
  }
}
```

### 4.5 Results & Scoring

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/results/leaderboard` | Ranked leaderboard. Query params: `modality` |
| `GET` | `/api/results/compare` | Side-by-side comparison. Query params: `model_ids` (comma-separated), `modality` |
| `GET` | `/api/results/{id}/scoring` | Full scoring breakdown for a run |
| `GET` | `/api/results/{id}/export/{format}` | Export results as `csv` or `json` (binary download) |
| `GET` | `/api/results/metrics/catalog` | Full metrics catalog. Query params: `modality` |

### 4.6 Hardware

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/hardware/detect` | Auto-detect and return current system hardware |

### 4.7 WebSocket

| Protocol | Endpoint | Description |
|----------|----------|-------------|
| `WS` | `/ws` | Real-time benchmark progress and status updates |

**Message Types**:
- **Client → Server**: `{ "type": "ping" }` (keepalive, 30s interval)
- **Server → Client**: `{ "type": "benchmark_progress|benchmark_complete|benchmark_error", ... }`

---

## 5. Benchmark Modalities & Metrics Catalog

Each modality has a curated set of metrics. Every metric carries: `name`, `description`, `why_it_matters`, `unit`, `category`, and `modality`.

### 5.1 LLM (19 metrics)

| Metric Key | Name | Unit | Category | Direction |
|-----------|------|------|----------|-----------|
| `tokens_per_second` | Tokens Per Second | tokens/s | speed | higher ↑ |
| `latency_p50` | Latency P50 (Median) | ms | speed | lower ↓ |
| `latency_p95` | Latency P95 | ms | speed | lower ↓ |
| `latency_p99` | Latency P99 | ms | speed | lower ↓ |
| `time_to_first_token` | Time to First Token (TTFT) | ms | speed | lower ↓ |
| `accuracy` | Accuracy | % | quality | higher ↑ |
| `bleu_score` | BLEU Score | 0–1 | quality | higher ↑ |
| `rouge_score` | ROUGE Score | 0–1 | quality | higher ↑ |
| `perplexity` | Perplexity | score | quality | lower ↓ |
| `f1_score` | F1 Score (Token-Level) | 0–1 | quality | higher ↑ |
| `exact_match` | Exact Match (EM) | % | quality | higher ↑ |
| `hallucination_rate` | Hallucination Rate | % | safety | lower ↓ |
| `instruction_following` | Instruction Following Score | 0–1 | quality | higher ↑ |
| `long_context_recall` | Long Context Recall | % | quality | higher ↑ |
| `toxicity_score` | Toxicity Score | 0–1 | safety | lower ↓ |
| `multilingual_accuracy` | Multilingual Accuracy | % | quality | higher ↑ |
| `consistency_score` | Consistency Score | 0–1 | reliability | higher ↑ |
| `output_length_distribution` | Output Length Distribution | tokens | quality | — |
| `cost_per_million_tokens` | Cost per Million Tokens | USD | cost | lower ↓ |

### 5.2 Vision (11 metrics)

| Metric Key | Name | Unit | Category | Direction |
|-----------|------|------|----------|-----------|
| `vision_accuracy` | Classification Accuracy | % | quality | higher ↑ |
| `top1_accuracy` | Top-1 Accuracy | % | quality | higher ↑ |
| `top5_accuracy` | Top-5 Accuracy | % | quality | higher ↑ |
| `map_50` | mAP@50 | 0–1 | quality | higher ↑ |
| `map_75` | mAP@75 | 0–1 | quality | higher ↑ |
| `iou_score` | IoU (Intersection over Union) | 0–1 | quality | higher ↑ |
| `calibration_error` | Expected Calibration Error (ECE) | 0–1 | reliability | lower ↓ |
| `robustness_score` | Robustness Score | % | reliability | higher ↑ |
| `ood_detection_rate` | OOD Detection Rate | % | reliability | higher ↑ |
| `inference_latency` | Inference Latency | ms | speed | lower ↓ |
| `fps` | Frames Per Second (FPS) | fps | speed | higher ↑ |

### 5.3 Coding (8 metrics)

| Metric Key | Name | Unit | Category | Direction |
|-----------|------|------|----------|-----------|
| `pass_at_k` | Pass@k | % | quality | higher ↑ |
| `execution_success_rate` | Execution Success Rate | % | quality | higher ↑ |
| `coding_latency` | Code Generation Latency | ms | speed | lower ↓ |
| `code_quality_score` | Code Quality Score | 0–100 | quality | higher ↑ |
| `runtime_efficiency` | Runtime Efficiency | 0–100 | quality | higher ↑ |
| `security_score` | Security Score | 0–100 | safety | higher ↑ |
| `multiturn_edit_accuracy` | Multi-Turn Edit Accuracy | % | quality | higher ↑ |
| `test_coverage` | Test Coverage | % | quality | higher ↑ |

### 5.4 Image Generation (10 metrics)

| Metric Key | Name | Unit | Category | Direction |
|-----------|------|------|----------|-----------|
| `fid_score` | Fréchet Inception Distance (FID) | score | quality | lower ↓ |
| `inception_score` | Inception Score (IS) | score | quality | higher ↑ |
| `clip_score` | CLIP Score | 0–1 | quality | higher ↑ |
| `lpips` | LPIPS | 0–1 | quality | lower ↓ |
| `diversity_score` | Diversity Score | 0–1 | quality | higher ↑ |
| `aesthetic_score` | Aesthetic Score | 0–10 | quality | higher ↑ |
| `human_preference_score` | Human Preference Score (HPS/PickScore) | 0–1 | quality | higher ↑ |
| `tifa_score` | TIFA (Text-Image Faithfulness) | 0–1 | quality | higher ↑ |
| `nsfw_rate` | NSFW Rate | % | safety | lower ↓ |
| `generation_time` | Image Generation Time | s | speed | lower ↓ |

### 5.5 Video Generation (9 metrics)

| Metric Key | Name | Unit | Category | Direction |
|-----------|------|------|----------|-----------|
| `video_generation_time` | Video Generation Time | s | speed | lower ↓ |
| `temporal_clip_score` | Temporal CLIP Score | 0–1 | quality | higher ↑ |
| `motion_smoothness` | Motion Smoothness | 0–1 | quality | higher ↑ |
| `subject_consistency` | Subject Consistency | 0–1 | quality | higher ↑ |
| `background_consistency` | Background Consistency | 0–1 | quality | higher ↑ |
| `temporal_flickering` | Temporal Flickering | 0–1 | quality | lower ↓ |
| `dynamic_degree` | Dynamic Degree | 0–1 | quality | higher ↑ |
| `fvd_score` | Fréchet Video Distance (FVD) | score | quality | lower ↓ |
| `audio_visual_sync` | Audio-Visual Sync | 0–1 | quality | higher ↑ |

### 5.6 Cross-Cutting Metrics (7 metrics)

Applied across all modalities as part of professional evaluation:

| Metric Key | Name | Category | Direction |
|-----------|------|----------|-----------|
| `statistical_significance` | Statistical Significance | reliability | higher ↑ |
| `bias_fairness` | Bias & Fairness Score | safety | higher ↑ |
| `adversarial_robustness` | Adversarial Robustness | reliability | higher ↑ |
| `energy_efficiency` | Energy Efficiency | cost | higher ↑ |
| `scalability_score` | Scalability Score | reliability | higher ↑ |
| `seed_reproducibility` | Seed Reproducibility | reliability | higher ↑ |
| `endurance_score` | Endurance Score | reliability | higher ↑ |

---

## 6. Scoring Engine

### 6.1 Metric Scoring

Each raw metric value is normalized to a **0–100 score** using threshold-based interpolation:

| Rating | Score Range | Condition |
|--------|------------|-----------|
| Excellent | 95 | Value meets or exceeds "excellent" threshold |
| Good | 75–95 | Between "good" and "excellent" (linear interpolation) |
| Acceptable | 55–75 | Between "acceptable" and "good" |
| Below Average | 30–55 | Between "poor" and "acceptable" |
| Poor | 0–30 | Below "poor" threshold |

Each metric defines whether **higher is better** or **lower is better**, and has four calibrated thresholds: `excellent`, `good`, `acceptable`, `poor`.

### 6.2 Category Scores

Metrics are grouped into five categories. Category score = **mean of all scored metrics in that category**.

### 6.3 Overall Score

Weighted average of category scores:

| Category | Weight |
|----------|--------|
| Quality | 35% |
| Speed | 20% |
| Safety | 20% |
| Reliability | 15% |
| Cost | 10% |

Formula: `overall_score = Σ(category_score × category_weight) / Σ(category_weight)`

### 6.4 Grade Assignment

| Grade | Score Range | Meaning |
|-------|------------|---------|
| A | 90–100 | Exceptional |
| B | 80–89 | Strong |
| C | 70–79 | Acceptable |
| D | 60–69 | Below Average |
| F | 0–59 | Poor |

### 6.5 Recommendation Score

Combines overall score with category balance:

```
variance = mean((category_score - avg_category_score)²)
balance_bonus = max(0, 10 - √variance)
recommendation_score = overall_score × 0.8 + balance_bonus + min(category_scores) × 0.1
```

Clamped to [0, 100]. Penalizes models with high variance across categories (unbalanced strengths/weaknesses).

### 6.6 Recommendation Labels

| Rec. Score | Label |
|-----------|-------|
| 85–100 | 🏆 Highly Recommended |
| 70–84 | ✅ Recommended |
| 55–69 | 🔶 Conditionally Recommended |
| 40–54 | ⚠️ Not Recommended |
| 0–39 | ❌ Strongly Not Recommended |

The recommendation text includes:
- Overall grade and score
- Category strengths (≥80) and weaknesses (<60)
- Recommendation label with score
- Plain-language deployment guidance

### 6.7 Metric Ratings (per-metric)

| Rating | Score Range |
|--------|------------|
| Excellent | ≥90 |
| Good | 75–89 |
| Acceptable | 55–74 |
| Below Average | 35–54 |
| Poor | <35 |

---

## 7. Benchmark Execution Pipeline

### 7.1 Run Configuration

| Parameter | Type | Range | Default | Description |
|-----------|------|-------|---------|-------------|
| `concurrency` | int | 1–20 | 5 | Parallel API calls |
| `num_runs` | int | 1–10 | 3 | Number of repetitions per sample |
| `warmup_iterations` | int | 0–10 | 2 | Warmup calls before measurement |
| `max_retries` | int | 0–10 | 3 | Retries on transient failure |
| `max_tokens` | int | 1–8192 | 2048 | Max output tokens |
| `temperature` | float | 0.0–2.0 | 0.7 | Sampling temperature |
| `timeout` | int | 5–600 | 120 | Per-request timeout (seconds) |

### 7.2 Execution Flow

```
1. User creates run (POST /api/benchmarks/)
2. Backend creates BenchmarkRun (status: pending)
3. Celery task enqueued
4. Worker picks up task:
   a. Status → running
   b. Load model config + decrypt API key
   c. Load dataset samples
   d. For each sample:
      - Warmup iterations (discarded)
      - N measured runs
      - Collect: latency, tokens, TTFT, output
      - Store BenchmarkResult + MetricResult
      - Update progress
      - Broadcast via WebSocket
   e. Aggregate metrics
   f. Run Scoring Engine → overall_score, grade, recommendation
   g. Status → completed (or failed on error)
5. Frontend polls GET /api/benchmarks/{id} every 2s for live updates
```

### 7.3 Benchmark Runners

Each modality has a dedicated runner inheriting from `BaseRunner`:

| Runner | Modality | Key Behavior |
|--------|----------|--------------|
| `LLMRunner` | `llm` | Sends prompts, measures generation speed/quality, computes BLEU/ROUGE/perplexity/F1/EM |
| `VisionRunner` | `vision` | Sends images, measures classification accuracy, mAP, IoU, latency, FPS |
| `CodingRunner` | `coding` | Sends coding prompts, executes generated code in sandbox, measures pass@k, quality, security |
| `ImageGenRunner` | `image_gen` | Sends text prompts, evaluates generated images via FID/CLIP/aesthetic metrics |
| `VideoGenRunner` | `video_gen` | Sends text prompts, evaluates generated videos via temporal/consistency metrics |

---

## 8. Built-in Datasets

| Name | Type | Modality | Description |
|------|------|----------|-------------|
| MMLU | mmlu | llm | 57-subject massive multitask language understanding |
| HumanEval | humaneval | coding | 164 hand-written Python coding problems |
| GSM8K | gsm8k | llm | Grade school math reasoning (8.5K problems) |
| TruthfulQA | truthfulqa | llm | Hallucination and truthfulness detection |
| MBPP | mbpp | coding | 974 basic Python programming problems |
| BigCodeBench | bigcodebench | coding | Real-world coding tasks with library usage |
| IFEval | ifeval | llm | Instruction following evaluation |
| COCO | coco | vision | Object detection and segmentation |
| Image Gen Prompts | image_gen | image_gen | Curated text-to-image evaluation prompts |
| Video Gen Prompts | video_gen | video_gen | Curated text-to-video evaluation prompts |

---

## 9. Frontend Application

### 9.1 Routing

All routes nested under `<Layout>` (persistent sidebar navigation):

| Path | Page | Description |
|------|------|-------------|
| `/` | Dashboard | Overview: stats, hardware, charts, recent runs |
| `/models` | Models | Register, browse, filter, delete AI models |
| `/datasets` | Datasets | View built-in benchmarks, create/upload custom datasets |
| `/run` | Run Benchmark | Configure and launch runs, monitor progress |
| `/results` | Results | Browse all benchmark runs in a table |
| `/results/:runId` | Result Detail | Full scoring breakdown, charts, metric details, export |
| `/leaderboard` | Leaderboard | Ranked model comparison with modality filters |
| `/hardware` | Hardware | System hardware profile display |

### 9.2 Page Specifications

#### Dashboard
- **Data sources**: `getBenchmarkRuns(limit=10)`, `detectHardware()`, `getLeaderboard()`
- **Components**:
  - 4 stats cards (Total Runs, Completed, Running, Failed)
  - Hardware profile panel (CPU, GPU, RAM, OS)
  - Bar chart: Top 8 model scores from leaderboard
  - Pie chart: Benchmark distribution by modality
  - Recent runs table (Name, Modality badge, Status badge, Progress bar, Score, Grade)
  - Empty state