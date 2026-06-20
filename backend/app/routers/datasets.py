"""
Dataset management API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.dataset import Dataset, DatasetSample
from app.schemas.dataset import DatasetCreate, DatasetResponse, DatasetSampleCreate, DatasetSampleResponse
import json
import csv
import io

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


BUILTIN_DATASETS = [
    {
        "name": "MMLU (5-shot)",
        "dataset_type": "mmlu",
        "description": "Massive Multitask Language Understanding - 57 subjects across STEM, humanities, social sciences. Tests world knowledge and problem solving.",
        "target_modality": "llm",
        "sample_count": 100,
    },
    {
        "name": "HumanEval",
        "dataset_type": "humaneval",
        "description": "164 hand-crafted Python programming problems with test cases. Standard benchmark for code generation quality (pass@k).",
        "target_modality": "coding",
        "sample_count": 164,
    },
    {
        "name": "GSM8K",
        "dataset_type": "gsm8k",
        "description": "8,500 grade school math word problems requiring multi-step reasoning. Tests mathematical reasoning and chain-of-thought ability.",
        "target_modality": "llm",
        "sample_count": 100,
    },
    {
        "name": "TruthfulQA",
        "dataset_type": "truthfulqa",
        "description": "817 questions designed to test truthfulness — measures tendency to generate false or misleading answers. Critical for hallucination evaluation.",
        "target_modality": "llm",
        "sample_count": 100,
    },
    {
        "name": "MBPP (Mostly Basic Python Problems)",
        "dataset_type": "mbpp",
        "description": "974 basic Python programming problems with test cases. Simpler than HumanEval, tests fundamental coding ability.",
        "target_modality": "coding",
        "sample_count": 100,
    },
    {
        "name": "BigCodeBench",
        "dataset_type": "bigcodebench",
        "description": "1,140 practical coding tasks requiring library function composition. Tests real-world coding beyond algorithmic puzzles.",
        "target_modality": "coding",
        "sample_count": 100,
    },
    {
        "name": "IFEval",
        "dataset_type": "ifeval",
        "description": "Instruction Following Evaluation — tests ability to follow specific formatting and content instructions precisely.",
        "target_modality": "llm",
        "sample_count": 100,
    },
    {
        "name": "COCO Detection (subset)",
        "dataset_type": "coco",
        "description": "MS COCO object detection subset — 80 object categories with bounding box annotations. Standard for vision model evaluation.",
        "target_modality": "vision",
        "sample_count": 100,
    },
    {
        "name": "Image Generation Prompts",
        "dataset_type": "image_gen",
        "description": "Curated set of text-to-image prompts covering various styles, subjects, and complexity levels for image generation evaluation.",
        "target_modality": "image_gen",
        "sample_count": 50,
    },
    {
        "name": "Video Generation Prompts",
        "dataset_type": "video_gen",
        "description": "Text-to-video prompts covering action sequences, scene transitions, and complex motion for video generation evaluation.",
        "target_modality": "video_gen",
        "sample_count": 30,
    },
]


@router.get("/", response_model=list[DatasetResponse])
async def list_datasets(
    target_modality: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Dataset).order_by(Dataset.is_builtin.desc(), Dataset.created_at.desc())
    if target_modality:
        query = query.where(Dataset.target_modality == target_modality)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/builtin", response_model=list[dict])
async def list_builtin_datasets():
    return BUILTIN_DATASETS


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(dataset_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(404, "Dataset not found")
    return ds


@router.post("/", response_model=DatasetResponse, status_code=201)
async def create_dataset(data: DatasetCreate, db: AsyncSession = Depends(get_db)):
    ds = Dataset(
        name=data.name,
        dataset_type=data.dataset_type,
        description=data.description,
        target_modality=data.target_modality,
        config=data.config or {},
    )
    db.add(ds)
    await db.commit()
    await db.refresh(ds)
    return ds


@router.post("/{dataset_id}/samples", response_model=DatasetSampleResponse, status_code=201)
async def add_sample(dataset_id: int, data: DatasetSampleCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(404, "Dataset not found")

    sample = DatasetSample(
        dataset_id=dataset_id,
        input_data=data.input_data,
        expected_output=data.expected_output,
        metadata=data.metadata or {},
        difficulty=data.difficulty,
    )
    db.add(sample)
    ds.sample_count = (ds.sample_count or 0) + 1
    await db.commit()
    await db.refresh(sample)
    return sample


@router.post("/{dataset_id}/upload", response_model=dict)
async def upload_samples(dataset_id: int, file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    """Upload samples from JSON, JSONL, or CSV file."""
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(404, "Dataset not found")

    content = await file.read()
    text = content.decode("utf-8")
    samples = []

    if file.filename.endswith(".json"):
        data = json.loads(text)
        if isinstance(data, list):
            samples = data
        else:
            samples = [data]
    elif file.filename.endswith(".jsonl"):
        for line in text.strip().split("\n"):
            if line.strip():
                samples.append(json.loads(line))
    elif file.filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        samples = list(reader)
    else:
        raise HTTPException(400, "Unsupported file format. Use .json, .jsonl, or .csv")

    count = 0
    for s in samples:
        sample = DatasetSample(
            dataset_id=dataset_id,
            input_data=str(s.get("input", s.get("input_data", s.get("prompt", "")))),
            expected_output=str(s.get("expected", s.get("expected_output", s.get("output", s.get("answer", ""))))),
            metadata={k: v for k, v in s.items() if k not in ("input", "input_data", "prompt", "expected", "expected_output", "output", "answer")},
        )
        db.add(sample)
        count += 1

    ds.sample_count = (ds.sample_count or 0) + count
    await db.commit()

    return {"uploaded": count, "total": ds.sample_count}


@router.get("/{dataset_id}/samples", response_model=list[DatasetSampleResponse])
async def list_samples(
    dataset_id: int,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(DatasetSample)
        .where(DatasetSample.dataset_id == dataset_id)
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(query)
    return result.scalars().all()


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(dataset_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(404, "Dataset not found")
    await db.delete(ds)
    await db.commit()


async def seed_builtin_datasets(db: AsyncSession):
    """Seed built-in datasets if they don't exist."""
    for builtin in BUILTIN_DATASETS:
        result = await db.execute(
            select(Dataset).where(Dataset.name == builtin["name"])
        )
        existing = result.scalar_one_or_none()
        if not existing:
            ds = Dataset(
                name=builtin["name"],
                dataset_type=builtin["dataset_type"],
                description=builtin["description"],
                target_modality=builtin["target_modality"],
                sample_count=builtin["sample_count"],
                is_builtin=1,
                config={},
            )
            db.add(ds)
    await db.commit()
