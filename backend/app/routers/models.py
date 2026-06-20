"""
Model registry API routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.model_registry import AIModel
from app.models.model_registry import ModelType, ModelProvider
from app.schemas.model import ModelCreate, ModelUpdate, ModelResponse
from app.core.security import encrypt_value

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/", response_model=list[ModelResponse])
async def list_models(
    model_type: str | None = None,
    provider: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(AIModel)
    if model_type:
        query = query.where(AIModel.model_type == model_type)
    if provider:
        query = query.where(AIModel.provider == provider)
    query = query.order_by(AIModel.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{model_id}", response_model=ModelResponse)
async def get_model(model_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AIModel).where(AIModel.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(404, "Model not found")
    return model


@router.post("/", response_model=ModelResponse, status_code=201)
async def create_model(data: ModelCreate, db: AsyncSession = Depends(get_db)):
    model = AIModel(
        name=data.name,
        provider=data.provider,
        model_type=data.model_type,
        api_endpoint=data.api_endpoint,
        version=data.version,
        parameters_count=data.parameters_count,
        description=data.description,
        tags=data.tags or [],
        config=data.config or {},
    )
    if data.api_key:
        model.api_key_encrypted = encrypt_value(data.api_key)

    db.add(model)
    await db.commit()
    await db.refresh(model)
    return model


@router.put("/{model_id}", response_model=ModelResponse)
async def update_model(model_id: int, data: ModelUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AIModel).where(AIModel.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(404, "Model not found")

    update_data = data.model_dump(exclude_unset=True)
    api_key = update_data.pop("api_key", None)

    for key, value in update_data.items():
        setattr(model, key, value)

    if api_key:
        model.api_key_encrypted = encrypt_value(api_key)

    await db.commit()
    await db.refresh(model)
    return model


@router.delete("/{model_id}", status_code=204)
async def delete_model(model_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AIModel).where(AIModel.id == model_id))
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(404, "Model not found")
    await db.delete(model)
    await db.commit()
