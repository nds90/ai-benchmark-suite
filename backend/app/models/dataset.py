from sqlalchemy import Column, String, Integer, DateTime, Enum, JSON, Text, ForeignKey, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


class DatasetType(str, enum.Enum):
    MMLU = "mmlu"
    HUMANEVAL = "humaneval"
    MBPP = "mbpp"
    GSM8K = "gsm8k"
    TRUTHFULQA = "truthfulqa"
    COCO = "coco"
    IMAGENET = "imagenet"
    BIGCODEBENCH = "bigcodebench"
    SWEBENCH = "swebench"
    IFEVAL = "ifeval"
    CUSTOM = "custom"
    IMAGE_GEN = "image_gen"
    VIDEO_GEN = "video_gen"


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    dataset_type = Column(Enum(DatasetType), nullable=False)
    description = Column(Text)
    target_modality = Column(String(50))
    sample_count = Column(Integer, default=0)
    config = Column(JSON, default=dict)
    is_builtin = Column(Integer, default=0)
    file_path = Column(String(1024))
    created_at = Column(DateTime, server_default=func.now())

    samples = relationship("DatasetSample", back_populates="dataset", cascade="all, delete-orphan")


class DatasetSample(Base):
    __tablename__ = "dataset_samples"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    input_data = Column(Text)
    expected_output = Column(Text)
    metadata = Column(JSON, default=dict)
    difficulty = Column(Float, default=0.5)
    created_at = Column(DateTime, server_default=func.now())

    dataset = relationship("Dataset", back_populates="samples")
