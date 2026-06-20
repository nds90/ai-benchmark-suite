from sqlalchemy import Column, String, Integer, Float, DateTime, Enum, JSON, Text
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class ModelType(str, enum.Enum):
    LLM = "llm"
    VISION = "vision"
    CODING = "coding"
    IMAGE_GEN = "image_gen"
    VIDEO_GEN = "video_gen"


class ModelProvider(str, enum.Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    META = "meta"
    HUGGINGFACE = "huggingface"
    LOCAL = "local"
    CUSTOM = "custom"
    MISTRAL = "mistral"
    COHERE = "cohere"
    REPLICATE = "replicate"
    STABILITY = "stability"
    OTHER = "other"


class AIModel(Base):
    __tablename__ = "ai_models"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    provider = Column(Enum(ModelProvider), nullable=False)
    model_type = Column(Enum(ModelType), nullable=False)
    api_endpoint = Column(String(1024))
    api_key_encrypted = Column(Text)
    version = Column(String(100))
    parameters_count = Column(String(50))
    description = Column(Text)
    tags = Column(JSON, default=list)
    config = Column(JSON, default=dict)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
