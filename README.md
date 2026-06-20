# AI Benchmark Suite

A professional, full-stack web application for benchmarking AI models across **5 modalities**: LLM, Vision, Coding, Image Generation, and Video Generation.

![Python](https://img.shields.io/badge/Python-3.12+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![React](https://img.shields.io/badge/React-18-blue)
![TypeScript](https://img.shields.io/badge/TypeScript-5-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)
![Docker](https://img.shields.io/badge/Docker-ready-blue)

---

## Features

### 🧠 Multi-Modal Benchmarking
- **LLM**: tokens/sec, latency (p50/p95/p99), TTFT, accuracy, BLEU, ROUGE, perplexity, F1, exact match, hallucination rate, instruction following, long context recall, toxicity, consistency
- **Vision**: Top-1/Top-5 accuracy, mAP@50/mAP@75, IoU, calibration error, robustness, OOD detection, inference latency, FPS
- **Coding**: pass@k, execution success rate, code quality, runtime efficiency, security score, multi-turn edit accuracy, test coverage
- **Image Generation**: FID, Inception Score, CLIP Score, LPIPS, diversity, aesthetic score, HPS/PickScore, TIFA, NSFW rate, generation time
- **Video Generation**: generation time, temporal CLIP, motion smoothness, subject/background consistency, temporal flickering, dynamic degree, FVD, audio-visual sync

### 📊 Scoring & Recommendations
- **Overall Score** (0-100) weighted across quality, speed, safety, reliability, cost
- **Grade** (A-F) for quick assessment
- **Category Scores** per dimension
- **AI Recommendation** with detailed reasoning (Highly Recommended → Strongly Not Recommended)
- **Recommendation Score** factoring in category balance

### 💡 "Why It Matters" for Every Metric
Every metric in the catalog includes a human-readable explanation of why it matters for production AI deployment.

### 📈 Leaderboard & Comparison
- Leaderboard with per-modality rankings
- Side-by-side model comparison
- Score trend charts
- Export to CSV/JSON

### 🔧 Professional Features
- Statistical significance (confidence intervals)
- A/B model testing
- Regression detection
- Bias & fairness scoring
- Adversarial robustness
- Energy efficiency metrics
- Scalability curves
- Seed reproducibility
- Endurance testing
- Cost-performance Pareto analysis

### 🖥️ System
- Real-time WebSocket progress updates
- Background job execution (Celery + Redis)
- Hardware auto-detection & profiling
- API key encryption at rest
- Docker deployment (local + cloud)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12 + FastAPI |
| Frontend | React 18 + TypeScript + Vite + TailwindCSS |
| Charts | Recharts |
| Database | PostgreSQL 16 + SQLAlchemy + Alembic |
| Jobs | Celery + Redis |
| Real-time | WebSocket |
| Deploy | Docker + docker-compose |

---

## Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone and start everything
docker-compose up --build

# Open browser
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 2: Local Development

**Prerequisites:** Python 3.12+, Node.js 18+, PostgreSQL 16, Redis 7

```bash
# 1. Start infrastructure
docker-compose -f docker-compose.dev.yml up -d

# 2. Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000

# 3. Celery Worker (in another terminal)
cd backend
celery -A app.tasks.celery_app worker --loglevel=info

# 4. Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## Project Structure

```
ai-benchmark-suite/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── core/
│   │   │   ├── config.py        # Settings
│   │   │   ├── database.py      # SQLAlchemy setup
│   │   │   └── security.py      # API key encryption
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── routers/             # API endpoints
│   │   ├── benchmarks/          # Benchmark runners per modality
│   │   │   ├── metrics_catalog.py  # Full metrics definitions
│   │   │   ├── base_runner.py
│   │   │   ├── llm_runner.py
│   │   │   ├── vision_runner.py
│   │   │   ├── coding_runner.py
│   │   │   ├── image_gen_runner.py
│   │   │   └── video_gen_runner.py
│   │   ├── services/
│   │   │   └── scoring_engine.py   # Scoring + recommendations
│   │   └── tasks/
│   │       ├── celery_app.py
│   │       └── benchmark_task.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── index.css
│   │   ├── components/
│   │   │   └── Layout.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Models.tsx
│   │   │   ├── Datasets.tsx
│   │   │   ├── RunBenchmark.tsx
│   │   │   ├── Results.tsx
│   │   │   ├── ResultDetail.tsx
│   │   │   ├── Leaderboard.tsx
│   │   │   └── Hardware.tsx
│   │   ├── hooks/
│   │   │   └── useApi.ts
│   │   ├── services/
│   │   │   ├── api.ts
│   │   │   └── websocket.ts
│   │   └── types/
│   │       └── index.ts
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── docker-compose.dev.yml
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET/POST | `/api/models/` | List/create models |
| GET/PUT/DELETE | `/api/models/{id}` | Get/update/delete model |
| GET/POST | `/api/datasets/` | List/create datasets |
| GET | `/api/datasets/builtin` | List built-in benchmarks |
| POST | `/api/datasets/{id}/upload` | Upload samples (JSON/CSV) |
| GET/POST | `/api/benchmarks/` | List/create benchmark runs |
| POST | `/api/benchmarks/{id}/cancel` | Cancel running benchmark |
| GET | `/api/results/leaderboard` | Get leaderboard |
| GET | `/api/results/compare` | Compare models |
| GET | `/api/results/{id}/scoring` | Get scoring + recommendation |
| GET | `/api/results/{id}/export/{format}` | Export CSV/JSON |
| GET | `/api/results/metrics/catalog` | Full metrics catalog |
| GET | `/api/hardware/detect` | Detect hardware |
| WS | `/ws` | Real-time updates |

---

## Built-in Datasets

- **MMLU** — 57-subject language understanding
- **HumanEval** — 164 Python coding problems
- **GSM8K** — Grade school math reasoning
- **TruthfulQA** — Hallucination detection
- **MBPP** — 974 basic Python problems
- **BigCodeBench** — Real-world coding tasks
- **IFEval** — Instruction following
- **COCO** — Object detection
- **Image Gen Prompts** — Text-to-image evaluation
- **Video Gen Prompts** — Text-to-video evaluation

---

## Scoring System

### Weight Configuration
| Category | Weight |
|----------|--------|
| Quality | 35% |
| Speed | 20% |
| Safety | 20% |
| Reliability | 15% |
| Cost | 10% |

### Grades
| Grade | Score Range | Meaning |
|-------|------------|---------|
| A | 90-100 | Exceptional |
| B | 80-89 | Strong |
| C | 70-79 | Acceptable |
| D | 60-69 | Below Average |
| F | 0-59 | Poor |

### Recommendations
| Rec. Score | Label |
|-----------|-------|
| 85+ | 🏆 Highly Recommended |
| 70-84 | ✅ Recommended |
| 55-69 | 🔶 Conditionally Recommended |
| 40-54 | ⚠️ Not Recommended |
| <40 | ❌ Strongly Not Recommended |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async DB connection |
| `SYNC_DATABASE_URL` | `postgresql://...` | Sync DB connection (Celery) |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis broker |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | CORS allowed origins |
| `ENCRYPTION_KEY` | (must change) | Key for API key encryption |

---

## License

MIT
